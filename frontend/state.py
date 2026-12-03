"""Streamlit session state management and navigation helpers."""

from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient

DEFAULT_BACKEND_URL = "http://127.0.0.1:8000"

PRIMARY_NAV_ITEMS: List[Dict[str, str]] = [
    {"id": "Overview", "icon": "◈", "label": "Overview"},
    {"id": "Create Content", "icon": "✦", "label": "Create Content"},
    {"id": "Content Library", "icon": "▤", "label": "Content Library"},
    {"id": "Quality Control", "icon": "✓", "label": "Quality Control"},
    {"id": "Approval Center", "icon": "⚑", "label": "Approval Center"},
    {"id": "Content Calendar", "icon": "📅", "label": "Content Calendar"},
    {"id": "Analytics & Insights", "icon": "📈", "label": "Analytics & Insights"},
    {"id": "Settings", "icon": "⚙", "label": "Settings"},
]

NAV_PAGES: List[str] = [item["id"] for item in PRIMARY_NAV_ITEMS] + [
    "Content Details / Editor",
]

_PAGE_ALIASES: Dict[str, str] = {
    "Dashboard": "Overview",
    "Generate Content": "Create Content",
    "Research & Strategy": "Create Content",
}


def init_session_state() -> None:
    """Initialize required Streamlit session state keys cleanly."""
    defaults: Dict[str, Any] = {
        "backend_base_url": DEFAULT_BACKEND_URL,
        "current_page": "Overview",
        "nav_history": [],
        "active_business_id": None,
        "selected_content_id": None,
        "last_generated_content": None,
        "library_page": 1,
        "library_view_mode": "Grid",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = list(val) if isinstance(val, list) else val

    # Normalize any legacy page names
    curr = st.session_state.get("current_page")
    if curr in _PAGE_ALIASES:
        st.session_state["current_page"] = _PAGE_ALIASES[curr]


def get_api_client() -> MarketingStudioApiClient:
    """Return an API client bound to the configured backend URL."""
    base_url = str(st.session_state.get("backend_base_url") or DEFAULT_BACKEND_URL)
    return MarketingStudioApiClient(base_url=base_url)


def navigate_to(page_name: str, *, content_id: Optional[str] = None) -> None:
    """Switch active page, record history without consecutive duplicates, and focus optional ID."""
    resolved = _PAGE_ALIASES.get(page_name, page_name)
    current = str(st.session_state.get("current_page") or "Overview")
    if resolved in NAV_PAGES:
        if resolved != current:
            history: List[str] = list(st.session_state.get("nav_history") or [])
            if not history or history[-1] != current:
                history.append(current)
            st.session_state["nav_history"] = history
        st.session_state["current_page"] = resolved
    if content_id is not None:
        st.session_state["selected_content_id"] = content_id
    st.rerun()


def navigate_back() -> Optional[str]:
    """Pop the previous page from nav_history and set it as the active page."""
    history: List[str] = list(st.session_state.get("nav_history") or [])
    if not history:
        return None
    previous = history.pop()
    st.session_state["nav_history"] = history
    resolved = _PAGE_ALIASES.get(previous, previous)
    if resolved in NAV_PAGES:
        st.session_state["current_page"] = resolved
        return resolved
    return None


def load_reference_catalog(client: MarketingStudioApiClient) -> Dict[str, Any]:
    """Fetch businesses and channels from the backend without hardcoding IDs."""
    try:
        businesses = client.get_businesses()
        channels = client.get_channels()
        return {"businesses": businesses, "channels": channels, "error": None}
    except ApiError as exc:
        return {"businesses": [], "channels": [], "error": exc}


def get_channels_for_business(
    channels: List[Dict[str, Any]],
    business_id: Optional[str],
) -> List[Dict[str, Any]]:
    """Strictly filter channels owned by business_id."""
    if not business_id:
        return []
    return [ch for ch in channels if ch.get("business_id") == business_id]
