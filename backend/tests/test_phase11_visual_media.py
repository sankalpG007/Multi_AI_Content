"""Phase 11 Stage A tests: Gemini Native Image Generation, Brand Assets, and Media Serving."""

import io
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

from PIL import Image
from google.genai import errors as genai_errors
import pytest

from app.agents.instagram_content_agent import _GeminiReelOutput
from app.agents.orchestrator import _GeminiImagePromptSpec
from app.config import Settings
from app.main import get_settings
from app.schemas.content import InstagramReelScene
from app.services.exceptions import ExternalServiceError
from app.services.gemini_service import GeminiService


def _make_png_bytes(width: int = 32, height: int = 48, color: tuple[int, int, int] = (20, 40, 80)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=color).save(buf, format="PNG")
    return buf.getvalue()


def _make_jpeg_bytes(width: int = 40, height: int = 40) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(180, 120, 40)).save(buf, format="JPEG")
    return buf.getvalue()


def _fake_image_response(image_bytes: bytes, mime_type: str = "image/png") -> SimpleNamespace:
    part = SimpleNamespace(inline_data=SimpleNamespace(data=image_bytes, mime_type=mime_type))
    candidate = SimpleNamespace(content=SimpleNamespace(parts=[part]))
    return SimpleNamespace(candidates=[candidate])


class _FakeMultiModalGeminiModels:
    def __init__(self, payloads: List[Any], error: Exception | None = None) -> None:
        self._payloads = list(payloads)
        self.error = error
        self.calls: List[Dict[str, Any]] = []

    def generate_content(self, *, model: str, contents: str, config: Any) -> Any:
        self.calls.append({"model": model, "contents": contents, "config": config})
        if self.error is not None:
            raise self.error
        item = self._payloads.pop(0)
        if isinstance(item, Exception):
            raise item
        if hasattr(item, "candidates"):
            return item
        if isinstance(item, str):
            return SimpleNamespace(parsed=None, text=item)
        return SimpleNamespace(parsed=item, text=None)


class _FakeMultiModalGeminiClient:
    def __init__(self, payloads: List[Any], error: Exception | None = None) -> None:
        self.models = _FakeMultiModalGeminiModels(payloads=payloads, error=error)


def _isolated_media_settings(base_settings: Settings, tmp_path: Path) -> Settings:
    return Settings(
        database_url=base_settings.database_url,
        gemini_api_key="test-gemini-placeholder-avoid",
        gemini_model=base_settings.gemini_model,
        gemini_image_model="gemini-2.5-flash-image",
        tavily_api_key="test-tavily-placeholder-avoid",
        log_level="WARNING",
        data_dir=tmp_path,
        brand_assets_dir=tmp_path / "brand_assets",
        generated_media_dir=tmp_path / "generated_media",
    )


def test_gemini_service_generate_image_validation_and_errors(tmp_path: Path) -> None:
    unconfigured = Settings(
        database_url=f"sqlite:///{(tmp_path / 'u.db').as_posix()}",
        gemini_api_key=None,
    )
    with pytest.raises(ExternalServiceError) as exc_unconf:
        GeminiService(settings=unconfigured).generate_image("A minimal real estate graphic")
    assert exc_unconf.value.status_code == 503
    assert exc_unconf.value.error_code == "gemini_not_configured"

    cfg = Settings(
        database_url=f"sqlite:///{(tmp_path / 't.db').as_posix()}",
        gemini_api_key="test-key",
    )

    # Timeout -> 504
    timeout_client = _FakeMultiModalGeminiClient([], error=TimeoutError("Timed out"))
    with pytest.raises(ExternalServiceError) as exc_to:
        GeminiService(settings=cfg, client=timeout_client).generate_image("Prompt")
    assert exc_to.value.status_code == 504
    assert exc_to.value.error_code == "gemini_timeout"

    # Empty candidates -> 502 gemini_empty_image
    empty_client = _FakeMultiModalGeminiClient([SimpleNamespace(candidates=[])])
    with pytest.raises(ExternalServiceError) as exc_empty:
        GeminiService(settings=cfg, client=empty_client).generate_image("Prompt")
    assert exc_empty.value.status_code == 502
    assert exc_empty.value.error_code == "gemini_empty_image"

    # Valid PNG bytes -> returns bytes and image/png
    png_bytes = _make_png_bytes(64, 64)
    ok_client = _FakeMultiModalGeminiClient([_fake_image_response(png_bytes, "image/png")])
    out_bytes, out_mime = GeminiService(settings=cfg, client=ok_client).generate_image(
        "Minimalist modern interior",
        aspect_ratio="9:16",
    )
    assert out_bytes == png_bytes
    assert out_mime == "image/png"
    assert ok_client.models.calls[0]["model"] == "gemini-2.5-flash-image"
    cfg_sent = ok_client.models.calls[0]["config"]
    assert list(cfg_sent.response_modalities or []) == ["IMAGE"]
    assert cfg_sent.image_config.aspect_ratio == "9:16"


def test_generate_visual_for_content_and_serve_media_file(
    make_test_client,
    test_settings: Settings,
    tmp_path: Path,
) -> None:
    reel_payload = _GeminiReelOutput(
        hook="Check RERA registration before paying a token",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Open your official state RERA portal to check project filings.",
                on_screen_text="Verify RERA First",
                visual_direction="Clean architectural walkthrough frame",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Inspect carpet area and payment schedule carefully.",
                on_screen_text="Review Carpet Area",
                visual_direction="Minimalist slate floorplan infographic",
            ),
        ],
        caption="Buyer education checklist for Real Game Changer by Dr. Amol Mourya.",
        cta="Save this reel for your next visit.",
        hashtags=["#RealEstateIndia", "#RERA"],
        visual_prompts=["Modern warm architectural apartment facade at dusk with clean space for text"],
        thumbnail_concept="Minimal slate cover showing architectural glass facade",
        claims_requiring_verification=["Confirm site-specific details with team."],
    )
    generated_png = _make_png_bytes(90, 160)
    thumb_png = _make_png_bytes(108, 108, color=(120, 60, 20))

    fake_client = _FakeMultiModalGeminiClient(
        [
            reel_payload,
            _fake_image_response(generated_png, "image/png"),
            _fake_image_response(thumb_png, "image/png"),
        ]
    )
    media_settings = _isolated_media_settings(test_settings, tmp_path)
    gemini_service = GeminiService(settings=media_settings, client=fake_client)
    client = make_test_client(gemini_service=gemini_service)
    client.app.dependency_overrides[get_settings] = lambda: media_settings

    gen_res = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Pune homebuyer RERA verification checklist",
        },
    )
    assert gen_res.status_code == 201
    content_id = gen_res.json()["id"]

    # 1. Default visual generation for Reels -> aspect_ratio 9:16
    vis_res = client.post(
        f"/content/{content_id}/generate-visual",
        json={"visual_type": "generated_visual"},
    )
    assert vis_res.status_code == 201
    asset = vis_res.json()
    assert asset["business_id"] == "real_estate"
    assert asset["content_id"] == content_id
    assert asset["asset_kind"] == "generated_visual"
    assert asset["aspect_ratio"] == "9:16"
    assert asset["width"] == 90
    assert asset["height"] == 160
    assert asset["mime_type"] == "image/png"
    assert asset["file_url"] == f"/media/{asset['id']}/file"
    assert (tmp_path / asset["relative_path"]).is_file()
    assert "Do NOT invent or render unverified property prices" in asset["prompt_used"]

    # 2. Generate explicit thumbnail with 1:1 override
    thumb_res = client.post(
        f"/content/{content_id}/generate-visual",
        json={
            "visual_type": "thumbnail",
            "prompt_override": "Editorial cover card with clean Pune skyline silhouette",
            "aspect_ratio": "1:1",
        },
    )
    assert thumb_res.status_code == 201
    assert thumb_res.json()["asset_kind"] == "thumbnail"
    assert thumb_res.json()["aspect_ratio"] == "1:1"

    # 3. GET /content/{id}/assets returns both assets
    list_res = client.get(f"/content/{content_id}/assets")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 2

    # 4. Serve file via GET /media/{asset_id}/file and verify valid PNG with Pillow
    file_res = client.get(asset["file_url"])
    assert file_res.status_code == 200
    assert file_res.headers["content-type"] == "image/png"
    with Image.open(io.BytesIO(file_res.content)) as served_img:
        assert served_img.size == (90, 160)

    # Missing package / asset returns 404
    assert client.post("/content/nonexistent/generate-visual", json={}).status_code == 404
    assert client.get("/media/nonexistent/file").status_code == 404


def test_brand_asset_upload_isolation_validation_and_delete(
    make_test_client,
    test_settings: Settings,
    tmp_path: Path,
) -> None:
    media_settings = _isolated_media_settings(test_settings, tmp_path)
    client = make_test_client()
    client.app.dependency_overrides[get_settings] = lambda: media_settings

    # Unknown business -> 404
    assert (
        client.post(
            "/businesses/unknown_biz/assets",
            files={"file": ("logo.png", _make_png_bytes(), "image/png")},
            data={"asset_kind": "brand_logo"},
        ).status_code
        == 404
    )
    assert client.get("/businesses/unknown_biz/assets").status_code == 404

    # Non-image file upload -> 400
    bad_txt = client.post(
        "/businesses/real_estate/assets",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
        data={"asset_kind": "brand_logo", "title": "Bad File"},
    )
    assert bad_txt.status_code == 400
    assert bad_txt.json()["error_code"] == "invalid_media_file"

    # Corrupted bytes with .png extension -> 400
    bad_png = client.post(
        "/businesses/real_estate/assets",
        files={"file": ("corrupt.png", b"not actually png bytes", "image/png")},
        data={"asset_kind": "brand_logo"},
    )
    assert bad_png.status_code == 400

    # Unsupported asset_kind -> 400
    bad_kind = client.post(
        "/businesses/real_estate/assets",
        files={"file": ("logo.png", _make_png_bytes(), "image/png")},
        data={"asset_kind": "generated_visual"},
    )
    assert bad_kind.status_code == 400
    assert bad_kind.json()["error_code"] == "invalid_asset_kind"

    # Valid PNG upload for real_estate + JPEG upload for numerology
    re_up = client.post(
        "/businesses/real_estate/assets",
        files={"file": ("rgc_logo.png", _make_png_bytes(100, 50), "image/png")},
        data={"asset_kind": "brand_logo", "title": "RGC Official Logo"},
    )
    assert re_up.status_code == 201
    re_asset = re_up.json()
    assert re_asset["business_id"] == "real_estate"
    assert re_asset["asset_kind"] == "brand_logo"
    assert re_asset["title"] == "RGC Official Logo"
    assert re_asset["width"] == 100 and re_asset["height"] == 50

    num_up = client.post(
        "/businesses/numerology/assets",
        files={"file": ("megha_portrait.jpg", _make_jpeg_bytes(40, 40), "image/jpeg")},
        data={"asset_kind": "speaker_photo", "title": "Megha Maurya Portrait"},
    )
    assert num_up.status_code == 201
    num_asset = num_up.json()
    assert num_asset["business_id"] == "numerology"
    assert num_asset["mime_type"] == "image/jpeg"

    # Business isolation on GET /businesses/{id}/assets
    re_list = client.get("/businesses/real_estate/assets").json()
    assert re_list["total"] == 1 and re_list["assets"][0]["id"] == re_asset["id"]

    num_list = client.get("/businesses/numerology/assets").json()
    assert num_list["total"] == 1 and num_list["assets"][0]["id"] == num_asset["id"]

    # Cross-business DELETE must return 404 and leave file + DB record intact
    cross_del = client.delete(f"/media/{num_asset['id']}?business_id=real_estate")
    assert cross_del.status_code == 404
    assert client.get(num_asset["file_url"]).status_code == 200

    # Valid owner DELETE removes DB record and file from disk
    re_disk_path = tmp_path / re_asset["relative_path"]
    assert re_disk_path.is_file()
    ok_del = client.delete(f"/media/{re_asset['id']}?business_id=real_estate")
    assert ok_del.status_code == 200
    assert ok_del.json()["deleted"] is True
    assert not re_disk_path.exists()
    assert client.get(re_asset["file_url"]).status_code == 404


def test_gemini_image_model_fallbacks_aspect_retry_and_error_mapping(tmp_path: Path) -> None:
    cfg = Settings(
        database_url=f"sqlite:///{(tmp_path / 'fb.db').as_posix()}",
        gemini_api_key="  secret-key-xyz  ",
        gemini_image_model="gemini-2.5-flash-image",
    )
    assert cfg.get_gemini_api_key() == "secret-key-xyz"

    png_bytes = _make_png_bytes(48, 48)

    # 1. 404 on 2.5 -> 503 on 3.1-flash -> 200 on 3.1-flash-lite
    err_404 = genai_errors.APIError(404, {"error": {"message": "Model gemini-2.5-flash-image not found"}}, None)
    err_503 = genai_errors.APIError(503, {"error": {"message": "Service temporarily unavailable"}}, None)
    fallback_client = _FakeMultiModalGeminiClient([err_404, err_503, _fake_image_response(png_bytes)])
    out_bytes, out_mime = GeminiService(settings=cfg, client=fallback_client).generate_image(
        "Modern Pune apartment exterior",
        aspect_ratio="16:9",
    )
    assert out_bytes == png_bytes
    assert out_mime == "image/png"
    called_models = [c["model"] for c in fallback_client.models.calls]
    assert called_models == [
        "gemini-2.5-flash-image",
        "gemini-3.1-flash-image",
        "gemini-3.1-flash-lite-image",
    ]
    assert "gemini-2.0-flash-exp-image-generation" not in called_models

    # 2. 400 mentioning image_config/aspect_ratio retries same model without image_config
    err_400_ratio = genai_errors.APIError(
        400,
        {"error": {"message": "Invalid argument: image_config.aspect_ratio is unsupported"}},
        None,
    )
    retry_client = _FakeMultiModalGeminiClient([err_400_ratio, _fake_image_response(png_bytes)])
    out2, _ = GeminiService(settings=cfg, client=retry_client).generate_image(
        "Minimalist slate poster",
        aspect_ratio="9:16",
    )
    assert out2 == png_bytes
    assert len(retry_client.models.calls) == 2
    assert retry_client.models.calls[0]["model"] == "gemini-2.5-flash-image"
    assert retry_client.models.calls[1]["model"] == "gemini-2.5-flash-image"
    assert retry_client.models.calls[1]["config"].image_config is None
    assert "(Aspect ratio: 9:16)" in retry_client.models.calls[1]["contents"]

    # 3. All candidates fail with 404/503 -> 502 with concise reason and redacted secret
    err_all_fail = genai_errors.APIError(
        503,
        {"error": {"message": "Overloaded for key secret-key-xyz please retry"}},
        None,
    )
    all_fail_client = _FakeMultiModalGeminiClient([err_404, err_503, err_all_fail])
    with pytest.raises(ExternalServiceError) as exc_fail:
        GeminiService(settings=cfg, client=all_fail_client).generate_image("Prompt")
    assert exc_fail.value.status_code == 502
    assert "HTTP 503" in exc_fail.value.message
    assert "secret-key-xyz" not in exc_fail.value.message

    # 4. 429 quota error maps to HTTP 429 cleanly
    err_429 = genai_errors.APIError(429, {"error": {"message": "Quota exceeded for image generation"}}, None)
    quota_client = _FakeMultiModalGeminiClient([err_429])
    with pytest.raises(ExternalServiceError) as exc_quota:
        GeminiService(settings=cfg, client=quota_client).generate_image("Prompt")
    assert exc_quota.value.status_code == 429
    assert exc_quota.value.error_code == "gemini_quota_exceeded"
    assert "HTTP 429" in exc_quota.value.message


def test_attach_uploaded_image_to_content_package_and_cross_business_guard(
    make_test_client,
    test_settings: Settings,
    tmp_path: Path,
) -> None:
    reel_payload = _GeminiReelOutput(
        hook="Check RERA registration before booking",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Open your state RERA portal.",
                on_screen_text="Verify RERA",
                visual_direction="Checklist frame",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Inspect carpet area before signing.",
                on_screen_text="Carpet Area",
                visual_direction="Floor plan diagram",
            ),
        ],
        caption="RERA educational checklist for Pune homebuyers.",
        cta="Save this reel.",
        hashtags=["#RealEstateIndia", "#RERA"],
        visual_prompts=["Modern apartment courtyard"],
        thumbnail_concept="Minimal cover card",
        claims_requiring_verification=["Confirm details"],
    )
    fake_client = _FakeMultiModalGeminiClient([reel_payload])
    media_settings = _isolated_media_settings(test_settings, tmp_path)
    client = make_test_client(gemini_service=GeminiService(settings=media_settings, client=fake_client))
    client.app.dependency_overrides[get_settings] = lambda: media_settings

    pkg = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Pune homebuyer RERA verification checklist",
        },
    ).json()
    re_content_id = pkg["id"]

    # Missing content_id -> 404
    missing_res = client.post(
        "/businesses/real_estate/assets",
        files={"file": ("canva.png", _make_png_bytes(60, 80), "image/png")},
        data={"asset_kind": "generated_visual", "content_id": "missing-id"},
    )
    assert missing_res.status_code == 404

    # Cross-business mismatch (numerology upload targeting real_estate package) -> 400
    cross_res = client.post(
        "/businesses/numerology/assets",
        files={"file": ("canva.png", _make_png_bytes(60, 80), "image/png")},
        data={"asset_kind": "generated_visual", "content_id": re_content_id},
    )
    assert cross_res.status_code == 400
    assert cross_res.json()["error_code"] == "business_content_mismatch"

    # Valid upload attached directly to real_estate content package -> 201 under generated_media/real_estate/
    up_res = client.post(
        "/businesses/real_estate/assets",
        files={"file": ("canva_cover.png", _make_png_bytes(120, 160), "image/png")},
        data={
            "asset_kind": "generated_visual",
            "title": "Canva Cover Graphic",
            "content_id": re_content_id,
        },
    )
    assert up_res.status_code == 201
    asset = up_res.json()
    assert asset["content_id"] == re_content_id
    assert asset["business_id"] == "real_estate"
    assert asset["relative_path"].startswith("generated_media/real_estate/")
    assert (tmp_path / asset["relative_path"]).is_file()

    # Listed under GET /content/{id}/assets and servable via GET /media/{asset_id}/file
    content_assets = client.get(f"/content/{re_content_id}/assets").json()
    assert content_assets["total"] == 1
    assert content_assets["assets"][0]["id"] == asset["id"]
    assert client.get(asset["file_url"]).status_code == 200


def test_generate_image_prompt_persists_on_package_and_enforces_guardrails(
    make_test_client,
    test_settings: Settings,
    tmp_path: Path,
) -> None:
    reel_payload = _GeminiReelOutput(
        hook="Check RERA registration before booking",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Open your state RERA portal.",
                on_screen_text="Verify RERA",
                visual_direction="Checklist frame",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Inspect carpet area before signing.",
                on_screen_text="Carpet Area",
                visual_direction="Floor plan diagram",
            ),
        ],
        caption="RERA educational checklist for Pune homebuyers.",
        cta="Save this reel.",
        hashtags=["#RealEstateIndia", "#RERA"],
        visual_prompts=["Original visual cue"],
        thumbnail_concept="Original thumbnail cue",
        claims_requiring_verification=["Confirm details"],
    )
    prompt_spec_social = _GeminiImagePromptSpec(
        image_prompt="Editorial dusk photo of modern residential balcony in Pune, clean negative space at top, natural warm lighting, 9:16 vertical composition",
        text_overlay_suggestion="Check RERA Before Booking",
        composition_notes="Deep slate upper gradient with warm amber highlights along architecture; keep top 30% uncluttered for headline text.",
        avoid_elements="Do not add price tags, rupee figures, RERA registration numbers, or guaranteed ROI badges.",
    )
    prompt_spec_thumb = _GeminiImagePromptSpec(
        image_prompt="Wide architectural shot of modern Indian apartment complex with bright sunlit courtyard and bold editorial framing, 16:9 widescreen",
        text_overlay_suggestion="Smart Flat Buyer Guide",
        composition_notes="Slate navy left third for large crisp white typography; bright courtyard on right.",
        avoid_elements="No invented price claims, discounts, or watermarks.",
    )
    fake_client = _FakeMultiModalGeminiClient([reel_payload, prompt_spec_social, prompt_spec_thumb])
    media_settings = _isolated_media_settings(test_settings, tmp_path)
    client = make_test_client(gemini_service=GeminiService(settings=media_settings, client=fake_client))
    client.app.dependency_overrides[get_settings] = lambda: media_settings

    # Unknown content_id -> 404
    assert client.post("/content/missing-pkg/generate-image-prompt", json={}).status_code == 404

    pkg = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Pune homebuyer RERA verification checklist",
        },
    ).json()
    content_id = pkg["id"]

    # 1. Social graphic prompt -> defaults to 9:16 for Reels and saves into visual_prompts
    res1 = client.post(
        f"/content/{content_id}/generate-image-prompt",
        json={"visual_type": "generated_visual"},
    )
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["content_id"] == content_id
    assert body1["business_id"] == "real_estate"
    assert body1["visual_type"] == "generated_visual"
    assert body1["aspect_ratio"] == "9:16"
    assert "Editorial dusk photo" in body1["image_prompt"]
    assert body1["text_overlay_suggestion"] == "Check RERA Before Booking"

    # System instruction enforces brand safety rules
    sys_inst = str(fake_client.models.calls[1]["config"].system_instruction)
    assert "NEVER include fabricated property prices" in sys_inst

    # Persisted into visual_prompts[0] without bumping version
    pkg_after_1 = client.get(f"/content/{content_id}").json()
    assert pkg_after_1["visual_prompts"][0] == body1["image_prompt"]
    assert pkg_after_1["version"] == 1

    # 2. Thumbnail prompt with explicit aspect ratio & custom_note -> persists into thumbnail_concept
    res2 = client.post(
        f"/content/{content_id}/generate-image-prompt",
        json={
            "visual_type": "thumbnail",
            "aspect_ratio": "16:9",
            "custom_note": "Sunlit courtyard hero view",
        },
    )
    assert res2.status_code == 200
    body2 = res2.json()
    assert body2["aspect_ratio"] == "16:9"
    assert "Sunlit courtyard hero view" in fake_client.models.calls[2]["contents"]

    pkg_after_2 = client.get(f"/content/{content_id}").json()
    assert pkg_after_2["thumbnail_concept"] == body2["image_prompt"]


def test_gemini_structured_model_fallbacks_and_redacted_error_reporting(tmp_path: Path) -> None:
    cfg = Settings(
        database_url=f"sqlite:///{(tmp_path / 'text_fb.db').as_posix()}",
        gemini_api_key="  secret-text-key-xyz  ",
        gemini_model="gemini-2.5-flash",
    )
    assert cfg.get_gemini_api_key() == "secret-text-key-xyz"

    spec = _GeminiImagePromptSpec(
        image_prompt="Clean editorial architecture photography at sunset",
        text_overlay_suggestion="Verify RERA First",
        composition_notes="Negative space at top for bold sans-serif title.",
        avoid_elements="No prices or guaranteed return claims.",
    )

    # 1. 404 -> 429 -> 503 -> success on 2.5-flash-lite (never calling TTS-only gemini-3.8-flash-lite)
    err_404 = genai_errors.APIError(404, {"error": {"message": "Model not found"}}, None)
    err_429 = genai_errors.APIError(429, {"error": {"message": "Rate limit exceeded"}}, None)
    err_503 = genai_errors.APIError(503, {"error": {"message": "Temporarily unavailable"}}, None)
    fb_client = _FakeMultiModalGeminiClient([err_404, err_429, err_503, spec])

    result = GeminiService(settings=cfg, client=fb_client).generate_structured(
        "Create a prompt",
        response_model=_GeminiImagePromptSpec,
        system_instruction="Follow brand rules",
    )
    assert result.image_prompt == spec.image_prompt
    called_models = [c["model"] for c in fb_client.models.calls]
    assert called_models == [
        "gemini-2.5-flash",
        "gemini-3.8-flash",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite",
    ]
    assert "gemini-3.8-flash-lite" not in called_models
    first_cfg = fb_client.models.calls[0]["config"]
    assert first_cfg.response_mime_type == "application/json"
    assert first_cfg.response_schema is _GeminiImagePromptSpec

    # 2. Primary model deduplication when configured as gemini-3.8-flash
    cfg_dedup = Settings(
        database_url=f"sqlite:///{(tmp_path / 'text_dedup.db').as_posix()}",
        gemini_api_key="secret-text-key-xyz",
        gemini_model="gemini-3.8-flash",
    )
    dedup_client = _FakeMultiModalGeminiClient([err_503, err_429, err_404, spec])
    GeminiService(settings=cfg_dedup, client=dedup_client).generate_structured(
        "Create a prompt",
        response_model=_GeminiImagePromptSpec,
        system_instruction="Follow brand rules",
    )
    assert [c["model"] for c in dedup_client.models.calls] == [
        "gemini-3.8-flash",
        "gemini-2.5-flash",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite",
    ]

    # 3. Exhausting all candidates with 429 -> HTTP 429 gemini_quota_exceeded & redacted secret
    err_429_secret = genai_errors.APIError(
        429,
        {"error": {"message": "Quota exceeded for key secret-text-key-xyz on tier"}},
        None,
    )
    exhaust_429_client = _FakeMultiModalGeminiClient([err_404, err_503, err_429, err_429_secret])
    with pytest.raises(ExternalServiceError) as exc_429:
        GeminiService(settings=cfg, client=exhaust_429_client).generate_structured(
            "Prompt",
            response_model=_GeminiImagePromptSpec,
            system_instruction="Sys",
        )
    assert exc_429.value.status_code == 429
    assert exc_429.value.error_code == "gemini_quota_exceeded"
    assert "HTTP 429" in exc_429.value.message
    assert "[REDACTED]" in exc_429.value.message
    assert "secret-text-key-xyz" not in exc_429.value.message

    # 4. Exhausting all candidates with 503 -> HTTP 502 gemini_api_error & redacted secret
    err_503_secret = genai_errors.APIError(
        503,
        {"error": {"message": "Backend overloaded for secret-text-key-xyz"}},
        None,
    )
    exhaust_503_client = _FakeMultiModalGeminiClient([err_404, err_429, err_503, err_503_secret])
    with pytest.raises(ExternalServiceError) as exc_503:
        GeminiService(settings=cfg, client=exhaust_503_client).generate_structured(
            "Prompt",
            response_model=_GeminiImagePromptSpec,
            system_instruction="Sys",
        )
    assert exc_503.value.status_code == 502
    assert exc_503.value.error_code == "gemini_api_error"
    assert "HTTP 503" in exc_503.value.message
    assert "gemini-2.5-flash-lite" in exc_503.value.message
    assert "secret-text-key-xyz" not in exc_503.value.message
