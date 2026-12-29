"""Reusable HTTP API client for communicating with the existing FastAPI backend."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx


@dataclass
class ApiError(Exception):
    """Structured error raised when FastAPI returns an error or is unreachable."""

    message: str
    status_code: Optional[int] = None
    error_code: str = "api_error"
    detail: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

    def __str__(self) -> str:
        return self.message


_DEFAULT_TRANSPORT: Optional[httpx.BaseTransport] = None


class MarketingStudioApiClient:
    """Thin, stateless client wrapping FastAPI endpoints as the single source of truth."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        timeout_seconds: float = 60.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._transport = transport if transport is not None else _DEFAULT_TRANSPORT

    def _send_raw_request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> httpx.Response:
        clean_params = {
            k: v for k, v in (params or {}).items() if v is not None and v != ""
        }
        effective_timeout = timeout or self.timeout_seconds
        try:
            with httpx.Client(
                base_url=self.base_url,
                timeout=effective_timeout,
                transport=self._transport,
            ) as client:
                response = client.request(
                    method=method,
                    url=path,
                    params=clean_params or None,
                    json=json_body,
                    data=data,
                    files=files,
                )
        except httpx.ConnectError as exc:
            raise ApiError(
                message=(
                    f"Cannot connect to backend at {self.base_url}. "
                    "Ensure FastAPI is running on port 8000."
                ),
                error_code="connection_refused",
                detail=str(exc),
            ) from exc
        except httpx.TimeoutException as exc:
            raise ApiError(
                message=(
                    f"Request to {path} timed out after {effective_timeout:.0f}s. "
                    "The backend or external AI service may still be processing."
                ),
                error_code="request_timeout",
                detail=str(exc),
            ) from exc
        except httpx.HTTPError as exc:
            raise ApiError(
                message=f"Network error while calling {path}: {exc}",
                error_code="network_error",
                detail=str(exc),
            ) from exc

        if response.status_code >= 400:
            raise self._parse_http_error(response, path)
        return response

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        response = self._send_raw_request(
            method,
            path,
            params=params,
            json_body=json_body,
            timeout=timeout,
        )
        if not response.content:
            return {}
        try:
            data = response.json()
        except ValueError as exc:
            raise ApiError(
                message=f"Backend returned non-JSON response for {path}.",
                status_code=response.status_code,
                error_code="invalid_json_response",
            ) from exc
        return data

    @staticmethod
    def _parse_http_error(response: httpx.Response, path: str) -> ApiError:
        status_code = response.status_code
        payload: Dict[str, Any] = {}
        try:
            parsed = response.json()
            if isinstance(parsed, dict):
                payload = parsed
        except ValueError:
            payload = {}

        error_code = str(payload.get("error_code") or f"http_{status_code}")
        raw_message = payload.get("message") or payload.get("detail")

        if status_code == 422 and isinstance(payload.get("errors"), list):
            parts: List[str] = []
            for err in payload["errors"][:4]:
                loc = " -> ".join(str(x) for x in err.get("loc", []) if x != "body")
                msg = err.get("msg", "Invalid value")
                parts.append(f"{loc}: {msg}" if loc else str(msg))
            joined = "; ".join(parts)
            friendly = f"Validation failed: {joined}" if joined else str(raw_message or "Invalid request.")
            return ApiError(
                message=friendly,
                status_code=422,
                error_code=error_code,
                detail=joined or None,
            )

        if status_code == 409:
            return ApiError(
                message=str(raw_message or "Action blocked by current workflow or QC state."),
                status_code=409,
                error_code=error_code,
            )
        if status_code == 404:
            return ApiError(
                message=str(raw_message or f"Requested resource at {path} was not found."),
                status_code=404,
                error_code=error_code,
            )
        if status_code == 400:
            return ApiError(
                message=str(raw_message or "Invalid request parameters or business/channel routing."),
                status_code=400,
                error_code=error_code,
                details=payload.get("details") if isinstance(payload.get("details"), dict) else None,
            )
        if status_code >= 500:
            service = payload.get("service")
            prefix = f"{str(service).capitalize()} service error: " if service else "Server error: "
            return ApiError(
                message=f"{prefix}{raw_message or f'HTTP {status_code} while calling {path}'}",
                status_code=status_code,
                error_code=error_code,
                detail=payload.get("detail"),
            )

        return ApiError(
            message=str(raw_message or f"HTTP {status_code} error on {path}"),
            status_code=status_code,
            error_code=error_code,
        )

    # ------------------------------------------------------------------
    # System & Profile Endpoints
    # ------------------------------------------------------------------

    def get_health(self) -> Dict[str, Any]:
        return self._request("GET", "/health", timeout=10.0)

    def get_businesses(self) -> List[Dict[str, Any]]:
        data = self._request("GET", "/businesses", timeout=15.0)
        return list(data.get("businesses") or [])

    def get_channels(self, business_id: Optional[str] = None) -> List[Dict[str, Any]]:
        data = self._request(
            "GET",
            "/channels",
            params={"business_id": business_id},
            timeout=15.0,
        )
        return list(data.get("channels") or [])

    # ------------------------------------------------------------------
    # Phase 1 Campaign & Research Lookup Endpoints
    # ------------------------------------------------------------------

    def list_campaigns(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        data = self._request(
            "GET",
            "/campaigns",
            params={"business_id": business_id, "channel_id": channel_id},
            timeout=15.0,
        )
        return list(data.get("campaigns") or [])

    def get_campaign_detail(self, campaign_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/campaigns/{campaign_id}", timeout=15.0)

    def delete_campaign(self, campaign_id: str, business_id: str) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            f"/campaigns/{campaign_id}",
            params={"business_id": business_id},
            timeout=15.0,
        )

    def validate_topic(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/topics/validate", json_body=payload, timeout=30.0)

    def generate_campaign_ideas(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/campaigns/ideas", json_body=payload, timeout=60.0)

    def run_research(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/research", json_body=payload, timeout=90.0)

    def generate_strategy(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/strategy", json_body=payload, timeout=60.0)

    # ------------------------------------------------------------------
    # Phase 2 Content, Quality Control & Approval Endpoints
    # ------------------------------------------------------------------

    def generate_content(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/content/generate", json_body=payload, timeout=90.0)

    def list_content(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
        platform: Optional[str] = None,
        content_format: Optional[str] = None,
        language: Optional[str] = None,
        qc_status: Optional[str] = None,
        approval_status: Optional[str] = None,
        campaign_id: Optional[str] = None,
        created_after: Optional[str] = None,
        created_before: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/content",
            params={
                "business_id": business_id,
                "channel_id": channel_id,
                "platform": platform,
                "content_format": content_format,
                "language": language,
                "qc_status": qc_status,
                "approval_status": approval_status,
                "campaign_id": campaign_id,
                "created_after": created_after,
                "created_before": created_before,
                "page": page,
                "page_size": page_size,
            },
            timeout=20.0,
        )

    def get_content(self, content_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/content/{content_id}", timeout=15.0)

    def update_content(self, content_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("PATCH", f"/content/{content_id}", json_body=payload, timeout=20.0)

    def regenerate_content_section(self, content_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/content/{content_id}/regenerate-section",
            json_body=payload,
            timeout=60.0,
        )

    def run_quality_check(self, content_id: str) -> Dict[str, Any]:
        return self._request("POST", f"/content/{content_id}/quality-check", timeout=90.0)

    def submit_for_approval(
        self,
        content_id: str,
        *,
        submitted_by: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if submitted_by and submitted_by.strip():
            body["submitted_by"] = submitted_by.strip()
        if notes and notes.strip():
            body["notes"] = notes.strip()
        return self._request(
            "POST",
            f"/content/{content_id}/submit",
            json_body=body or None,
            timeout=20.0,
        )

    def approve_content(
        self,
        content_id: str,
        *,
        reviewed_by: str,
        reviewer_notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {"reviewed_by": reviewed_by.strip()}
        if reviewer_notes and reviewer_notes.strip():
            body["reviewer_notes"] = reviewer_notes.strip()
        return self._request(
            "POST",
            f"/content/{content_id}/approve",
            json_body=body,
            timeout=20.0,
        )

    def push_to_air(self, content_id: str) -> Dict[str, Any]:
        """Directly mark a content package as ready to air without QC/Approval gates."""
        return self._request(
            "POST",
            f"/content/{content_id}/push-to-air",
            timeout=20.0,
        )

    def reject_content(
        self,
        content_id: str,
        *,
        reviewed_by: str,
        reviewer_notes: str,
        revision_requested: bool = True,
    ) -> Dict[str, Any]:
        body = {
            "reviewed_by": reviewed_by.strip(),
            "reviewer_notes": reviewer_notes.strip(),
            "revision_requested": revision_requested,
        }
        return self._request(
            "POST",
            f"/content/{content_id}/reject",
            json_body=body,
            timeout=20.0,
        )

    # ------------------------------------------------------------------
    # Phase 10 Brand Studio, Verified Knowledge & Templates Endpoints
    # ------------------------------------------------------------------

    def update_channel_guidelines(
        self,
        channel_id: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        clean_payload = {
            k: v.strip() if isinstance(v, str) else v
            for k, v in payload.items()
            if v is not None and (not isinstance(v, str) or v.strip())
        }
        return self._request(
            "PATCH",
            f"/channels/{channel_id}",
            json_body=clean_payload,
            timeout=20.0,
        )

    def list_business_knowledge(
        self,
        business_id: str,
        *,
        active_only: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:
        params: Optional[Dict[str, Any]] = None
        if active_only is not None:
            params = {"active_only": active_only}
        data = self._request(
            "GET",
            f"/businesses/{business_id}/knowledge",
            params=params,
            timeout=15.0,
        )
        items = data.get("items") if isinstance(data, dict) else None
        return [item for item in (items or []) if isinstance(item, dict) and item.get("id")]

    def create_business_knowledge(
        self,
        business_id: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/businesses/{business_id}/knowledge",
            json_body=payload,
            timeout=20.0,
        )

    def delete_business_knowledge(
        self,
        business_id: str,
        item_id: str,
    ) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            f"/businesses/{business_id}/knowledge/{item_id}",
            timeout=20.0,
        )

    def list_templates(
        self,
        business_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        data = self._request(
            "GET",
            "/templates",
            params={"business_id": business_id},
            timeout=15.0,
        )
        templates = data.get("templates") if isinstance(data, dict) else None
        return [
            tpl
            for tpl in (templates or [])
            if isinstance(tpl, dict) and tpl.get("id") and tpl.get("topic_prompt")
        ]

    def create_template(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/templates",
            json_body=payload,
            timeout=20.0,
        )

    def delete_template(self, template_id: str) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            f"/templates/{template_id}",
            timeout=20.0,
        )

    # ------------------------------------------------------------------
    # Phase 11 Visual Asset Generation & Brand Media Endpoints
    # ------------------------------------------------------------------

    def generate_content_visual(
        self,
        content_id: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/content/{content_id}/generate-visual",
            json_body=payload,
            timeout=90.0,
        )

    def generate_content_image_prompt(
        self,
        content_id: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/content/{content_id}/generate-image-prompt",
            json_body=payload,
            timeout=60.0,
        )

    def list_content_assets(self, content_id: str) -> List[Dict[str, Any]]:
        data = self._request(
            "GET",
            f"/content/{content_id}/assets",
            timeout=15.0,
        )
        assets = data.get("assets") if isinstance(data, dict) else None
        return [
            asset
            for asset in (assets or [])
            if isinstance(asset, dict) and asset.get("id")
        ]

    def _upload_multipart_asset(
        self,
        *,
        business_id: str,
        file_name: str,
        file_bytes: bytes,
        mime_type: str,
        asset_kind: str,
        title: Optional[str] = None,
        content_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        form_data: Dict[str, Any] = {"asset_kind": asset_kind}
        if title and title.strip():
            form_data["title"] = title.strip()
        if content_id and content_id.strip():
            form_data["content_id"] = content_id.strip()
        response = self._send_raw_request(
            "POST",
            f"/businesses/{business_id}/assets",
            data=form_data,
            files={"file": (file_name, file_bytes, mime_type)},
            timeout=30.0,
        )
        try:
            return response.json()
        except ValueError as exc:
            raise ApiError(
                message=f"Backend returned non-JSON response for /businesses/{business_id}/assets.",
                status_code=response.status_code,
                error_code="invalid_json_response",
            ) from exc

    def upload_business_asset(
        self,
        business_id: str,
        file_name: str,
        file_bytes: bytes,
        mime_type: str,
        asset_kind: str = "brand_logo",
        title: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._upload_multipart_asset(
            business_id=business_id,
            file_name=file_name,
            file_bytes=file_bytes,
            mime_type=mime_type,
            asset_kind=asset_kind,
            title=title,
        )

    def upload_content_asset(
        self,
        content_id: str,
        business_id: str,
        file_name: str,
        file_bytes: bytes,
        mime_type: str,
        title: Optional[str] = None,
        asset_kind: str = "generated_visual",
    ) -> Dict[str, Any]:
        return self._upload_multipart_asset(
            business_id=business_id,
            file_name=file_name,
            file_bytes=file_bytes,
            mime_type=mime_type,
            asset_kind=asset_kind,
            title=title,
            content_id=content_id,
        )

    def list_business_assets(self, business_id: str) -> List[Dict[str, Any]]:
        data = self._request(
            "GET",
            f"/businesses/{business_id}/assets",
            timeout=15.0,
        )
        assets = data.get("assets") if isinstance(data, dict) else None
        return [
            asset
            for asset in (assets or [])
            if isinstance(asset, dict) and asset.get("id")
        ]

    def delete_media_asset(self, asset_id: str, business_id: str) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            f"/media/{asset_id}",
            params={"business_id": business_id},
            timeout=20.0,
        )

    def fetch_media_bytes(self, asset_id: str) -> bytes:
        response = self._send_raw_request(
            "GET",
            f"/media/{asset_id}/file",
            timeout=30.0,
        )
        return bytes(response.content)

    # ------------------------------------------------------------------
    # Phase 12 Content Deletion & Social Media Scheduling Endpoints
    # ------------------------------------------------------------------

    def delete_content(self, content_id: str, business_id: str) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            f"/content/{content_id}",
            params={"business_id": business_id},
            timeout=20.0,
        )

    def create_schedule(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/schedules",
            json_body=payload,
            timeout=20.0,
        )

    def list_schedules(
        self,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        data = self._request(
            "GET",
            "/schedules",
            params={
                "business_id": business_id,
                "channel_id": channel_id,
                "status": status,
            },
            timeout=15.0,
        )
        schedules = data.get("schedules") if isinstance(data, dict) else None
        return [
            item
            for item in (schedules or [])
            if isinstance(item, dict) and item.get("id")
        ]

    def update_schedule(self, schedule_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "PATCH",
            f"/schedules/{schedule_id}",
            json_body=payload,
            timeout=20.0,
        )

    def delete_schedule(self, schedule_id: str, business_id: str) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            f"/schedules/{schedule_id}",
            params={"business_id": business_id},
            timeout=20.0,
        )

    # ── Analytics & Performance Metrics (Phase 14) ───────────────────────────────────────

    def upsert_performance_metric(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/analytics/metrics",
            json_body=payload,
            timeout=20.0,
        )

    def list_performance_metrics(
        self,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {}
        if business_id:
            params["business_id"] = business_id
        if channel_id:
            params["channel_id"] = channel_id
        return self._request(
            "GET",
            "/analytics/metrics",
            params=params or None,
            timeout=20.0,
        )

    def get_analytics_overview(self, business_id: Optional[str] = None) -> Dict[str, Any]:
        params = {"business_id": business_id} if business_id else None
        return self._request(
            "GET",
            "/analytics/overview",
            params=params,
            timeout=20.0,
        )

    def delete_performance_metric(self, metric_id: str, business_id: str) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            f"/analytics/metrics/{metric_id}",
            params={"business_id": business_id},
            timeout=20.0,
        )
