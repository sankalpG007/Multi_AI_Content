"""Neo-Brutalist Creator Studio design system for AI Marketing Studio."""

import streamlit as st

DESIGN_SYSTEM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
    --bg-canvas: #FAF8F2;
    --bg-sidebar: #FAF8F2;
    --bg-card: #FFFFFF;
    --bg-input: #FFFFFF;
    --ink: #111111;
    --ink-muted: #27272A;
    --yellow: #FFE033;
    --blue: #2B8CFF;
    --green: #1ED760;
    --red: #F04438;
    --charcoal: #161616;
    --border-ink: #111111;
    --shadow-hard: 4px 4px 0px #111111;
    --shadow-hard-sm: 3px 3px 0px #111111;
}

/* Warm Cream Canvas & Ultra-Legible Typography */
html, body, .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
    background-color: var(--bg-canvas) !important;
    color: var(--ink) !important;
    font-size: 16.5px !important;
    line-height: 1.55 !important;
}

section[data-testid="stMain"] [data-testid="stMainBlockContainer"],
div[data-testid="stMainBlockContainer"],
.stMainBlockContainer,
.main .block-container,
.block-container {
    padding-top: 5rem !important;
    padding-bottom: 2.75rem !important;
    padding-left: 2.2rem !important;
    padding-right: 2.2rem !important;
    max-width: 1320px !important;
}

header[data-testid="stHeader"] {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    border-bottom: none !important;
    box-shadow: none !important;
    height: 3.25rem !important;
}

[data-testid="stToolbar"] {
    right: 1rem;
}

h1, h2, h3, h4, h5 {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: #111111 !important;
    letter-spacing: -0.025em !important;
    font-weight: 700 !important;
}

h1 { font-size: 2.15rem !important; }
h2 { font-size: 1.7rem !important; }
h3 { font-size: 1.38rem !important; }
h4 { font-size: 1.16rem !important; }
h5 { font-size: 1.04rem !important; }

.stMarkdown p,
.stMarkdown li,
[data-testid="stText"] {
    color: #111111 !important;
    font-size: 16.5px !important;
    line-height: 1.55 !important;
}

.stMarkdown a {
    color: #111111 !important;
    font-weight: 700 !important;
    text-decoration: underline !important;
    text-decoration-thickness: 2px !important;
    text-decoration-color: #2B8CFF !important;
}

.stMarkdown a:hover {
    background-color: #FFE033 !important;
}

code {
    background: #FFE033 !important;
    color: #111111 !important;
    border: 1.5px solid #111111 !important;
    border-radius: 6px !important;
    padding: 0.12rem 0.42rem !important;
    font-size: 0.88em !important;
    font-weight: 700 !important;
}

hr {
    border: none !important;
    border-top: 2.5px solid #111111 !important;
    margin: 1.25rem 0 !important;
}

/* Neo-Brutalist Navigation Rail Sidebar */
section[data-testid="stSidebar"] {
    background-color: #FAF8F2 !important;
    border-right: 2.5px solid #111111 !important;
    min-width: 295px !important;
    max-width: 315px !important;
}

section[data-testid="stSidebar"] .block-container,
section[data-testid="stSidebar"] > div:first-child {
    padding-top: 1rem !important;
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label {
    color: #111111 !important;
}

.sb-brand {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.7rem 0.75rem;
    background: #FFFFFF;
    border: 2.5px solid #111111;
    border-radius: 14px;
    box-shadow: 4px 4px 0px #111111;
    margin-bottom: 0.85rem;
}

.sb-brand-icon {
    width: 42px;
    height: 42px;
    border-radius: 10px;
    background: #FFE033;
    border: 2px solid #111111;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #111111 !important;
    font-weight: 800;
    font-size: 1.2rem;
    box-shadow: 2px 2px 0px #111111;
    flex-shrink: 0;
}

.sb-brand-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    color: #111111 !important;
    line-height: 1.15;
}

.sb-brand-sub {
    font-size: 0.82rem;
    font-weight: 600;
    color: #27272A !important;
    margin-top: 0.12rem;
}

.sb-cta-card {
    background: #F04438;
    color: #FFFFFF !important;
    border: 2.5px solid #111111;
    border-radius: 14px;
    padding: 0.78rem 0.9rem;
    box-shadow: 4px 4px 0px #111111;
    margin-bottom: 0.95rem;
}

.sb-cta-eyebrow {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: #FFE033 !important;
}

.sb-cta-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.02rem;
    font-weight: 700;
    color: #FFFFFF !important;
    margin-top: 0.15rem;
    line-height: 1.25;
}

.sb-section-label {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #111111 !important;
    margin: 0.85rem 0 0.45rem 0.15rem;
}

/* Sidebar Navigation Buttons */
section[data-testid="stSidebar"] .stButton > button {
    justify-content: flex-start !important;
    text-align: left !important;
    border-radius: 12px !important;
    padding: 0.62rem 0.9rem !important;
    min-height: 48px !important;
    font-size: 16px !important;
    font-weight: 700 !important;
    margin-bottom: 0.35rem !important;
    border: 2px solid #111111 !important;
    transition: transform 0.12s ease, box-shadow 0.12s ease !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"],
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    color: #111111 !important;
    box-shadow: 2px 2px 0px #111111 !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"] p,
section[data-testid="stSidebar"] .stButton > button[kind="secondary"] span,
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"] p,
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"] span {
    color: #111111 !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover,
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"]:hover {
    background: #FFE033 !important;
    background-color: #FFE033 !important;
    color: #111111 !important;
    transform: translate(-1px, -1px);
    box-shadow: 3px 3px 0px #111111 !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"],
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {
    background: #F04438 !important;
    background-color: #F04438 !important;
    border: 2.5px solid #111111 !important;
    color: #FFFFFF !important;
    font-weight: 700 !important;
    box-shadow: 3px 3px 0px #111111 !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] p,
section[data-testid="stSidebar"] .stButton > button[kind="primary"] span,
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] p,
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] span {
    color: #FFFFFF !important;
}

/* Sidebar Business Identity Cards */
.sb-biz-card {
    background: #FFFFFF;
    border: 2px solid #111111;
    border-radius: 12px;
    padding: 0.72rem 0.82rem;
    margin-bottom: 0.45rem;
    box-shadow: 2px 2px 0px #111111;
}

.sb-biz-card-active {
    background: #FFE033;
    border: 2.5px solid #111111;
    box-shadow: 3px 3px 0px #111111;
}

.sb-biz-name {
    font-size: 0.94rem;
    font-weight: 700;
    color: #111111 !important;
    line-height: 1.25;
}

.sb-biz-meta {
    font-size: 0.8rem;
    font-weight: 600;
    color: #27272A !important;
    margin-top: 0.22rem;
}

/* Top Header Bar */
.studio-header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    background: #FFFFFF;
    border: 2.5px solid #111111;
    border-radius: 16px;
    padding: 0.95rem 1.2rem;
    margin-bottom: 1.25rem;
    box-shadow: 4px 4px 0px #111111;
}

.studio-header-left {
    display: flex;
    flex-direction: column;
    gap: 0.16rem;
    min-width: 220px;
}

.studio-greeting {
    font-size: 0.92rem;
    font-weight: 600;
    color: #27272A;
}

.studio-page-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.85rem;
    font-weight: 700;
    color: #111111;
    letter-spacing: -0.025em;
    line-height: 1.15;
}

.studio-header-right {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
}

/* Numbered Step Headers & High-Contrast Quick Topic Idea Cards */
.step-header-row {
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
    margin-bottom: 0.65rem;
}

.step-num-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 34px;
    height: 34px;
    border-radius: 10px;
    background: #FFE033;
    color: #111111 !important;
    border: 2px solid #111111;
    box-shadow: 2px 2px 0px #111111;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 1rem;
    font-weight: 700;
    flex-shrink: 0;
}

.step-header-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.18rem;
    font-weight: 700;
    color: #111111 !important;
    line-height: 1.25;
}

.step-header-sub {
    font-size: 15.5px;
    font-weight: 500;
    color: #27272A !important;
    margin-top: 0.15rem;
}

.quick-idea-card {
    background: #FFFBEB;
    color: #111111 !important;
    border: 2.5px solid #111111;
    border-radius: 14px;
    padding: 0.95rem 1rem;
    box-shadow: 4px 4px 0px #111111;
    min-height: 122px;
    margin-bottom: 0.5rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 0.45rem;
}

.quick-idea-tag {
    display: inline-block;
    width: fit-content;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    background: #FFE033;
    color: #111111 !important;
    border: 1.5px solid #111111;
    border-radius: 999px;
    padding: 0.14rem 0.55rem;
}

.quick-idea-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 16px;
    font-weight: 700;
    color: #111111 !important;
    line-height: 1.38;
}

.quick-idea-hint {
    font-size: 14.5px;
    font-weight: 600;
    color: #27272A !important;
}

/* Neo-Brutalist Hero Banner (Charcoal Left + Sunshine Yellow Right) */
.brutal-hero-grid {
    display: grid;
    grid-template-columns: 1.7fr 1fr;
    gap: 1rem;
    margin-bottom: 1.25rem;
}

@media (max-width: 900px) {
    .brutal-hero-grid {
        grid-template-columns: 1fr;
    }
}

.brutal-hero-main {
    background: #161616;
    color: #FFFFFF;
    border: 2.5px solid #111111;
    border-radius: 16px;
    padding: 1.5rem 1.75rem;
    box-shadow: 4px 4px 0px #111111;
}

.brutal-hero-eyebrow {
    display: inline-block;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.82rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #111111;
    background: #FFE033;
    border: 2px solid #111111;
    padding: 0.25rem 0.72rem;
    border-radius: 999px;
    margin-bottom: 0.75rem;
}

.brutal-hero-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 34px !important;
    font-weight: 700;
    color: #FFFFFF !important;
    letter-spacing: -0.03em;
    line-height: 1.14;
    margin: 0 0 0.5rem 0;
}

.brutal-hero-subtitle,
.brutal-hero-main .brutal-hero-subtitle,
.stMarkdown .brutal-hero-main p {
    font-size: 16.5px !important;
    font-weight: 500 !important;
    color: #F4F4F5 !important;
    line-height: 1.5 !important;
    margin: 0;
}

.brutal-hero-cta {
    background: #FFE033;
    color: #111111;
    border: 2.5px solid #111111;
    border-radius: 16px;
    padding: 1.45rem 1.5rem;
    box-shadow: 4px 4px 0px #111111;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 0.6rem;
}

.brutal-hero-cta-kicker {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.82rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: #111111;
}

.brutal-hero-cta-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.35rem;
    font-weight: 700;
    color: #111111;
    line-height: 1.2;
}

.brutal-hero-cta-sub {
    font-size: 15.5px;
    font-weight: 600;
    color: #111111;
    line-height: 1.45;
}

/* Color-Blocked Neo-Brutalist KPI Cards */
.brutal-kpi {
    background: #FFE033;
    color: #111111;
    border: 2.5px solid #111111;
    border-radius: 16px;
    padding: 1.15rem 1.25rem;
    box-shadow: 4px 4px 0px #111111;
    margin-bottom: 0.85rem;
    min-height: 142px;
}

.brutal-kpi-yellow { background: #FFE033; color: #111111 !important; }
.brutal-kpi-blue   { background: #2B8CFF; color: #FFFFFF !important; }
.brutal-kpi-green  { background: #1ED760; color: #111111 !important; }
.brutal-kpi-red    { background: #F04438; color: #FFFFFF !important; }
.brutal-kpi-blue .brutal-kpi-label,
.brutal-kpi-blue .brutal-kpi-value,
.brutal-kpi-blue .brutal-kpi-delta,
.brutal-kpi-red .brutal-kpi-label,
.brutal-kpi-red .brutal-kpi-value,
.brutal-kpi-red .brutal-kpi-delta { color: #FFFFFF !important; }

.brutal-kpi-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    margin-bottom: 0.55rem;
}

.brutal-kpi-label {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.88rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.brutal-kpi-icon {
    font-size: 1.05rem;
    font-weight: 700;
    background: #FFFFFF;
    color: #111111;
    border: 2px solid #111111;
    width: 34px;
    height: 34px;
    border-radius: 10px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    box-shadow: 2px 2px 0px #111111;
    flex-shrink: 0;
}

.brutal-kpi-value {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 38px !important;
    font-weight: 700;
    letter-spacing: -0.03em;
    line-height: 1.05;
    margin-bottom: 0.4rem;
}

.brutal-kpi-delta {
    font-size: 0.92rem;
    font-weight: 600;
    line-height: 1.35;
}

/* Reusable Neo-Brutalist Content & Tool Cards */
.brutal-card {
    background: #FFFFFF;
    color: #111111;
    border: 2.5px solid #111111;
    border-radius: 16px;
    overflow: hidden;
    box-shadow: 4px 4px 0px #111111;
    margin-bottom: 0.9rem;
}

.brutal-card-bar {
    padding: 0.65rem 1.15rem;
    border-bottom: 2.5px solid #111111;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.6rem;
    flex-wrap: wrap;
}

.brutal-bar-yellow { background: #FFE033; color: #111111 !important; }
.brutal-bar-blue   { background: #2B8CFF; color: #FFFFFF !important; }
.brutal-bar-green  { background: #1ED760; color: #111111 !important; }
.brutal-bar-red    { background: #F04438; color: #FFFFFF !important; }
.brutal-bar-charcoal { background: #161616; color: #FFFFFF !important; }
.brutal-bar-blue .brutal-card-title,
.brutal-bar-blue .brutal-card-sub,
.brutal-bar-red .brutal-card-title,
.brutal-bar-red .brutal-card-sub,
.brutal-bar-charcoal .brutal-card-title,
.brutal-bar-charcoal .brutal-card-sub { color: #FFFFFF !important; }

.brutal-card-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.12rem;
    font-weight: 700;
    line-height: 1.25;
}

.brutal-card-sub {
    font-size: 0.92rem;
    font-weight: 600;
    opacity: 0.92;
}

.brutal-card-body {
    padding: 1rem 1.15rem;
    font-size: 16px;
    line-height: 1.55;
    color: #111111;
}

/* Studio Surfaces, Brand Cards & Storyboards */
.surface-card {
    background: #FFFFFF;
    border: 2.5px solid #111111;
    border-radius: 16px;
    padding: 1.1rem 1.2rem;
    box-shadow: 4px 4px 0px #111111;
    margin-bottom: 0.9rem;
    color: #111111;
}

.brand-card {
    background: #FFFFFF;
    border: 2.5px solid #111111;
    border-radius: 16px;
    padding: 1.15rem 1.25rem;
    box-shadow: 4px 4px 0px #111111;
    margin-bottom: 0.85rem;
    color: #111111;
}

.brand-card-active {
    background: #FFFDF0;
    border: 2.5px solid #111111;
    box-shadow: 4px 4px 0px #111111;
}

.brand-card-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.75rem;
    margin-bottom: 0.75rem;
}

.brand-avatar {
    width: 44px;
    height: 44px;
    border-radius: 11px;
    border: 2px solid #111111;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 700;
    font-size: 1rem;
    flex-shrink: 0;
    box-shadow: 2px 2px 0px #111111;
}

.brand-avatar-re { background: #2B8CFF; color: #FFFFFF; }
.brand-avatar-num { background: #FFE033; color: #111111; }

.brand-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.08rem;
    font-weight: 700;
    color: #111111;
    line-height: 1.25;
}

.brand-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
    margin: 0.45rem 0 0.85rem 0;
}

.brand-stats-row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.65rem;
    background: #FAF8F2;
    border: 2px solid #111111;
    border-radius: 12px;
    padding: 0.75rem 0.85rem;
}

.brand-stat-num {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 1.45rem;
    font-weight: 700;
    color: #111111;
}

.brand-stat-lbl {
    font-size: 0.85rem;
    font-weight: 600;
    color: #27272A;
}

.scene-card {
    background: #FFFFFF;
    border: 2.5px solid #111111;
    border-left: 7px solid #2B8CFF;
    border-radius: 14px;
    padding: 1.05rem 1.15rem;
    margin-bottom: 0.85rem;
    box-shadow: 4px 4px 0px #111111;
    color: #111111;
}

.scene-label {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.84rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #111111;
    margin-bottom: 0.45rem;
}

.chart-head {
    display: flex;
    flex-direction: column;
    gap: 0.18rem;
    margin-bottom: 0.7rem;
    padding-bottom: 0.55rem;
    border-bottom: 2px solid #111111;
}

.chart-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.08rem;
    font-weight: 700;
    color: #111111;
}

.chart-subtitle {
    font-size: 0.92rem;
    font-weight: 500;
    color: #27272A;
}

/* Studio Brand Banners & Dedicated Output Stage */
.brand-identity-banner {
    border: 2.5px solid #111111;
    border-radius: 14px;
    padding: 1rem 1.2rem;
    margin-bottom: 1rem;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.65rem;
    box-shadow: 4px 4px 0px #111111;
    color: #111111;
}

.brand-identity-re {
    background: #E8F3FF;
}

.brand-identity-num {
    background: #FFF6CC;
}

.output-stage-live {
    background: #DCFCE7;
    border: 2.5px solid #111111;
    border-radius: 14px;
    padding: 0.95rem 1.15rem;
    margin-bottom: 0.95rem;
    box-shadow: 4px 4px 0px #111111;
    color: #111111;
}

.output-empty-card {
    background: #FFFFFF;
    border: 2.5px dashed #111111;
    border-radius: 16px;
    padding: 1.25rem 1.35rem;
    margin-bottom: 0.95rem;
    box-shadow: 4px 4px 0px #111111;
    color: #111111;
}

.action-anchor-card {
    background: #FFE033;
    border: 2.5px solid #111111;
    border-radius: 16px;
    padding: 1.2rem 1.35rem;
    margin-top: 0.5rem;
    margin-bottom: 0.95rem;
    box-shadow: 4px 4px 0px #111111;
    color: #111111;
}

.linear-output-divider {
    height: 3px;
    background: #111111;
    margin: 1.5rem 0 1.2rem 0;
}

/* Quality Control Action Cards */
.qc-action-card {
    background: #DCFCE7;
    border: 2.5px solid #111111;
    border-radius: 16px;
    padding: 1.1rem 1.25rem;
    margin: 0.75rem 0 0.9rem 0;
    box-shadow: 4px 4px 0px #111111;
    color: #111111;
}

.qc-action-card-fail {
    background: #FEE2E2;
    border: 2.5px solid #111111;
    border-radius: 16px;
    padding: 1.1rem 1.25rem;
    margin: 0.75rem 0 0.9rem 0;
    box-shadow: 4px 4px 0px #111111;
    color: #111111;
}

[data-testid="stStatusWidget"] {
    background-color: #FFFFFF !important;
    border: 2.5px solid #111111 !important;
    border-radius: 14px !important;
    box-shadow: 4px 4px 0px #111111 !important;
}

[data-testid="stStatusWidget"] summary,
[data-testid="stStatusWidget"] p {
    color: #111111 !important;
    font-size: 16px !important;
    font-weight: 600 !important;
}

/* High-Contrast Neo-Brutalist Status Pills */
.pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.28rem 0.72rem;
    border-radius: 999px;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.82rem;
    font-weight: 700;
    border: 2px solid #111111;
    white-space: nowrap;
}

.pill-brand { background: #FFE033; color: #111111; }
.pill-blue { background: #2B8CFF; color: #FFFFFF; }
.pill-pass { background: #1ED760; color: #111111; }
.pill-warning, .pill-warn { background: #FFE033; color: #111111; }
.pill-fail { background: #F04438; color: #FFFFFF; }
.pill-neutral { background: #FFFFFF; color: #111111; }

/* Bold 16px Inputs, Labels, Selectboxes & Radios */
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
.stTextInput label,
.stTextArea label,
.stSelectbox label,
.stMultiSelect label,
.stNumberInput label,
.stDateInput label,
.stTimeInput label,
.stRadio > label {
    color: #111111 !important;
    font-weight: 700 !important;
    font-size: 16px !important;
    margin-bottom: 0.35rem !important;
}

.stTextInput input,
.stTextArea textarea,
.stNumberInput input,
.stDateInput input,
.stTimeInput input {
    background-color: #FFFFFF !important;
    color: #111111 !important;
    border: 2px solid #111111 !important;
    border-radius: 10px !important;
    padding: 0.6rem 0.85rem !important;
    font-size: 16px !important;
    font-weight: 600 !important;
    caret-color: #111111 !important;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #52525B !important;
    opacity: 1 !important;
}

.stTextInput input:focus,
.stTextArea textarea:focus,
.stNumberInput input:focus {
    border-color: #111111 !important;
    box-shadow: 3px 3px 0px #111111 !important;
    background-color: #FFFDF5 !important;
}

.stSelectbox div[data-baseweb="select"] > div,
.stMultiSelect div[data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 2px solid #111111 !important;
    border-radius: 10px !important;
    color: #111111 !important;
    min-height: 46px !important;
    font-size: 16px !important;
}

.stSelectbox div[data-baseweb="select"] > div:focus-within,
.stMultiSelect div[data-baseweb="select"] > div:focus-within {
    box-shadow: 3px 3px 0px #111111 !important;
}

.stSelectbox div[data-baseweb="select"] span,
.stSelectbox div[data-baseweb="select"] input,
.stMultiSelect div[data-baseweb="select"] span {
    color: #111111 !important;
    font-weight: 600 !important;
    font-size: 16px !important;
}

div[data-baseweb="popover"],
ul[role="listbox"] {
    background-color: #FFFFFF !important;
    border: 2.5px solid #111111 !important;
    border-radius: 12px !important;
    box-shadow: 4px 4px 0px #111111 !important;
    color: #111111 !important;
}

ul[role="listbox"] li[role="option"] {
    color: #111111 !important;
    background-color: transparent !important;
    font-size: 16px !important;
    font-weight: 600 !important;
}

ul[role="listbox"] li[role="option"]:hover,
ul[role="listbox"] li[aria-selected="true"] {
    background-color: #FFE033 !important;
    color: #111111 !important;
}

.stRadio div[role="radiogroup"] {
    gap: 0.6rem;
}

.stRadio div[role="radiogroup"] label {
    background: #FFFFFF !important;
    border: 2px solid #111111 !important;
    border-radius: 10px !important;
    padding: 0.48rem 0.95rem !important;
    color: #111111 !important;
    font-size: 16px !important;
    font-weight: 700 !important;
    box-shadow: 2px 2px 0px #111111 !important;
}

.stRadio div[role="radiogroup"] label:has(input:checked) {
    background: #FFE033 !important;
    border-color: #111111 !important;
    color: #111111 !important;
    box-shadow: 3px 3px 0px #111111 !important;
}

.stCheckbox label span {
    color: #111111 !important;
    font-size: 16px !important;
    font-weight: 600 !important;
}

/* Tactile Neo-Brutalist Buttons */
.stApp .stButton > button,
.stApp .stDownloadButton > button,
.stApp .stFormSubmitButton > button,
.stApp .stLinkButton > a {
    min-height: 48px !important;
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 16px !important;
    font-weight: 700 !important;
    border: 2.5px solid #111111 !important;
    border-radius: 12px !important;
    padding: 0.55rem 1.15rem !important;
    box-shadow: 3px 3px 0px #111111 !important;
    transition: transform 0.12s ease, box-shadow 0.12s ease !important;
}

.stApp .stButton > button[kind="primary"],
.stApp .stButton > button[data-testid="stBaseButton-primary"],
.stApp .stFormSubmitButton > button[kind="primary"],
.stApp .stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: #F04438 !important;
    background-color: #F04438 !important;
    color: #FFFFFF !important;
}

.stApp .stButton > button[kind="primary"] *,
.stApp .stButton > button[data-testid="stBaseButton-primary"] *,
.stApp .stFormSubmitButton > button[kind="primary"] *,
.stApp .stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] * {
    color: #FFFFFF !important;
}

.stApp .stButton > button[kind="primary"]:hover,
.stApp .stButton > button[data-testid="stBaseButton-primary"]:hover,
.stApp .stFormSubmitButton > button[kind="primary"]:hover,
.stApp .stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background: #D92D20 !important;
    background-color: #D92D20 !important;
    transform: translate(-1px, -1px);
    box-shadow: 4px 4px 0px #111111 !important;
}

.stApp .stButton > button[kind="secondary"],
.stApp .stButton > button[data-testid="stBaseButton-secondary"],
.stApp .stDownloadButton > button,
.stApp .stFormSubmitButton > button[kind="secondary"],
.stApp .stFormSubmitButton > button[data-testid="stBaseButton-secondaryFormSubmit"],
.stApp .stLinkButton > a {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    color: #111111 !important;
}

.stApp .stButton > button[kind="secondary"] *,
.stApp .stButton > button[data-testid="stBaseButton-secondary"] *,
.stApp .stDownloadButton > button *,
.stApp .stFormSubmitButton > button[kind="secondary"] *,
.stApp .stFormSubmitButton > button[data-testid="stBaseButton-secondaryFormSubmit"] *,
.stApp .stLinkButton > a * {
    color: #111111 !important;
}

.stApp .stButton > button[kind="secondary"]:hover,
.stApp .stButton > button[data-testid="stBaseButton-secondary"]:hover,
.stApp .stDownloadButton > button:hover,
.stApp .stFormSubmitButton > button[kind="secondary"]:hover,
.stApp .stFormSubmitButton > button[data-testid="stBaseButton-secondaryFormSubmit"]:hover,
.stApp .stLinkButton > a:hover {
    background: #FFE033 !important;
    background-color: #FFE033 !important;
    color: #111111 !important;
    transform: translate(-1px, -1px);
    box-shadow: 4px 4px 0px #111111 !important;
}

/* Step 5 Quick Topic Ideas: Explicit Sunshine Yellow Tactile Action Buttons */
[class*="st-key-gen_quick_idea_"] button {
    background: #FFE033 !important;
    background-color: #FFE033 !important;
    color: #111111 !important;
    border: 2.5px solid #111111 !important;
    box-shadow: 3px 3px 0px #111111 !important;
}

[class*="st-key-gen_quick_idea_"] button * {
    color: #111111 !important;
}

[class*="st-key-gen_quick_idea_"] button:hover {
    background: #2B8CFF !important;
    background-color: #2B8CFF !important;
    color: #FFFFFF !important;
}

[class*="st-key-gen_quick_idea_"] button:hover * {
    color: #FFFFFF !important;
}

/* File Uploader Light Surface */
[data-testid="stFileUploader"] section {
    background-color: #FFFFFF !important;
    border: 2px dashed #111111 !important;
    border-radius: 12px !important;
    color: #111111 !important;
}

[data-testid="stFileUploader"] section * {
    color: #111111 !important;
}

/* Containers, Expanders, Tabs, Metrics, Code & Captions */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #FFFFFF !important;
    border: 2.5px solid #111111 !important;
    border-radius: 16px !important;
    box-shadow: 4px 4px 0px #111111 !important;
    padding: 0.35rem !important;
}

[data-testid="stExpander"] {
    background-color: #FFFFFF !important;
    border: 2.5px solid #111111 !important;
    border-radius: 14px !important;
    box-shadow: 4px 4px 0px #111111 !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: #111111 !important;
    font-size: 16px !important;
    font-weight: 700 !important;
}

[data-baseweb="tab-list"],
.stTabs [data-baseweb="tab-list"] {
    gap: 10px !important;
    border-bottom: 2.5px solid #111111 !important;
    padding-bottom: 8px !important;
    flex-wrap: wrap !important;
}

[data-baseweb="tab-list"] button[data-baseweb="tab"],
.stTabs button[data-baseweb="tab"] {
    color: #111111 !important;
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    border: 2px solid #111111 !important;
    border-radius: 10px !important;
    font-size: 16px !important;
    font-weight: 700 !important;
    padding: 0.55rem 1.05rem !important;
    opacity: 1 !important;
}

[data-baseweb="tab-list"] button[data-baseweb="tab"] p,
[data-baseweb="tab-list"] button[data-baseweb="tab"] span,
[data-baseweb="tab-list"] button[data-baseweb="tab"] div,
.stTabs button[data-baseweb="tab"] p,
.stTabs button[data-baseweb="tab"] span,
.stTabs button[data-baseweb="tab"] div {
    color: #111111 !important;
    font-size: 16px !important;
    font-weight: 700 !important;
}

[data-baseweb="tab-list"] button[data-baseweb="tab"]:hover,
.stTabs button[data-baseweb="tab"]:hover {
    background: #FFF6CC !important;
    background-color: #FFF6CC !important;
    color: #111111 !important;
}

[data-baseweb="tab-list"] button[data-baseweb="tab"][aria-selected="true"],
.stTabs button[data-baseweb="tab"][aria-selected="true"] {
    color: #111111 !important;
    background: #FFE033 !important;
    background-color: #FFE033 !important;
    border: 2.5px solid #111111 !important;
    box-shadow: 3px 3px 0px #111111 !important;
}

[data-baseweb="tab-list"] button[data-baseweb="tab"][aria-selected="true"] p,
[data-baseweb="tab-list"] button[data-baseweb="tab"][aria-selected="true"] span,
[data-baseweb="tab-list"] button[data-baseweb="tab"][aria-selected="true"] div {
    color: #111111 !important;
}

[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 2.5px solid #111111 !important;
    border-radius: 14px !important;
    padding: 0.85rem 1rem !important;
    box-shadow: 4px 4px 0px #111111 !important;
}

[data-testid="stMetricLabel"] p {
    color: #27272A !important;
    font-size: 15px !important;
    font-weight: 700 !important;
}

[data-testid="stMetricValue"] {
    color: #111111 !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 700 !important;
}

[data-testid="stCodeBlock"] pre {
    background-color: #FAF8F2 !important;
    border: 2px solid #111111 !important;
    border-radius: 12px !important;
    color: #111111 !important;
    font-size: 15px !important;
}

[data-testid="stCaptionContainer"] p {
    color: #27272A !important;
    font-size: 15px !important;
    font-weight: 600 !important;
    line-height: 1.45 !important;
}

[data-testid="stAlert"] p {
    color: #111111 !important;
    font-size: 16px !important;
    font-weight: 600 !important;
}

/* Clickable Post-Login Workspace Selector Cards */
.workspace-card-link {
    text-decoration: none !important;
    color: inherit !important;
    display: block !important;
    cursor: pointer !important;
    margin-bottom: 1rem !important;
}

.workspace-card-link:hover .brutal-card {
    transform: translate(-3px, -3px);
    box-shadow: 7px 7px 0px #111111 !important;
}

.workspace-portrait-box {
    width: 100%;
    height: 380px;
    border-radius: 12px;
    border: 2px solid #111111;
    background: #FAF8F2;
    overflow: hidden;
    margin-bottom: 0.85rem;
    display: flex;
    align-items: flex-end;
    justify-content: center;
}

.workspace-portrait-img {
    width: 100%;
    height: 100%;
    object-fit: contain;
    object-position: center bottom;
    display: block;
}

a.workspace-card-link,
a.workspace-card-link:hover,
a.workspace-card-link:focus,
a.workspace-card-link * {
    text-decoration: none !important;
}

.workspace-portrait-img-re {
    transform: scale(1.04);
    transform-origin: center bottom;
    padding-top: 12px;
}

.ws-card-re {
    background: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 16px !important;
    box-shadow: 0 8px 26px rgba(15, 23, 42, 0.08) !important;
    overflow: hidden;
    transition: transform 0.16s ease, box-shadow 0.16s ease;
}

.workspace-card-link:hover .ws-card-re {
    transform: translateY(-4px);
    box-shadow: 0 14px 34px rgba(29, 78, 216, 0.18) !important;
}

.ws-card-re .ws-bar {
    background: linear-gradient(135deg, #0F2942 0%, #1D4ED8 100%);
    color: #FFFFFF;
    padding: 0.9rem 1.2rem;
    border-bottom: 1px solid #E2E8F0;
}

.ws-card-re .ws-title {
    font-family: 'Inter', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.18rem;
    font-weight: 700;
    color: #FFFFFF !important;
}

.ws-card-re .ws-sub {
    font-size: 0.9rem;
    color: #DBEAFE !important;
    font-weight: 500;
}

.ws-card-re .ws-portrait-wrap {
    background: linear-gradient(180deg, #EFF6FF 0%, #DBEAFE 100%);
    border: 1px solid #BFDBFE;
}

.ws-card-re .ws-pill {
    background: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
    border-radius: 999px;
    padding: 0.22rem 0.72rem;
    font-size: 0.78rem;
    font-weight: 700;
    display: inline-block;
}

.ws-card-re .ws-desc {
    color: #334155 !important;
    font-size: 15.5px;
    line-height: 1.5;
}

.ws-card-re .ws-enter-cta {
    margin-top: 0.95rem;
    background: #1D4ED8;
    color: #FFFFFF !important;
    border: none;
    border-radius: 10px;
    padding: 0.76rem 1rem;
    text-align: center;
    font-family: 'Inter', 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 700;
    font-size: 0.98rem;
}

.ws-card-num {
    background: #1C120B !important;
    border: 1px solid rgba(245, 158, 11, 0.35) !important;
    border-radius: 16px !important;
    box-shadow: 0 10px 32px rgba(0, 0, 0, 0.48) !important;
    overflow: hidden;
    transition: transform 0.16s ease, box-shadow 0.16s ease;
}

.workspace-card-link:hover .ws-card-num {
    transform: translateY(-4px);
    box-shadow: 0 16px 38px rgba(245, 158, 11, 0.26) !important;
}

.ws-card-num .ws-bar {
    background: linear-gradient(135deg, #0D0805 0%, #2B1A0E 100%);
    color: #FEF3C7;
    padding: 0.9rem 1.2rem;
    border-bottom: 1px solid rgba(245, 158, 11, 0.28);
}

.ws-card-num .ws-title {
    font-family: 'Playfair Display', Georgia, serif !important;
    font-size: 1.22rem;
    font-weight: 700;
    color: #FEF3C7 !important;
}

.ws-card-num .ws-sub {
    font-size: 0.9rem;
    color: #FCD34D !important;
    font-weight: 500;
}

.ws-card-num .ws-portrait-wrap {
    background: radial-gradient(circle at 50% 35%, rgba(245, 158, 11, 0.22) 0%, #120B07 78%);
    border: 1px solid rgba(245, 158, 11, 0.3);
}

.ws-card-num .ws-pill {
    background: rgba(245, 158, 11, 0.12);
    color: #FBBF24;
    border: 1px solid rgba(245, 158, 11, 0.5);
    border-radius: 999px;
    padding: 0.22rem 0.72rem;
    font-size: 0.78rem;
    font-weight: 700;
    display: inline-block;
}

.ws-card-num .ws-desc {
    color: #D6C7B2 !important;
    font-size: 15.5px;
    line-height: 1.5;
}

.ws-card-num .ws-enter-cta {
    margin-top: 0.95rem;
    background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%);
    color: #120B07 !important;
    border: none;
    border-radius: 999px;
    padding: 0.76rem 1rem;
    text-align: center;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 800;
    font-size: 0.98rem;
}

.workspace-enter-btn {
    margin-top: 0.9rem;
    background: #F04438;
    color: #FFFFFF !important;
    border: 2.5px solid #111111;
    border-radius: 12px;
    padding: 0.72rem 1rem;
    text-align: center;
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1rem;
    font-weight: 700;
    box-shadow: 3px 3px 0px #111111;
}

/* Mobile-Friendly Responsive Layout (<= 768px) */
@media (max-width: 768px) {
    html, body, .stApp {
        overflow-x: hidden !important;
    }

    section[data-testid="stMain"] [data-testid="stMainBlockContainer"],
    div[data-testid="stMainBlockContainer"],
    .stMainBlockContainer,
    .main .block-container,
    .block-container {
        padding: 0.75rem 0.65rem 2.5rem 0.65rem !important;
        max-width: 100% !important;
    }

    [data-testid="stHorizontalBlock"] {
        flex-direction: column !important;
        gap: 0.65rem !important;
    }

    [data-testid="column"] {
        width: 100% !important;
        min-width: 100% !important;
        flex: 1 1 100% !important;
    }

    h1 { font-size: 1.65rem !important; }
    h2 { font-size: 1.38rem !important; }
    h3 { font-size: 1.18rem !important; }

    .studio-header,
    .brutal-hero-main,
    .brutal-hero-cta,
    .brutal-kpi,
    .brutal-card,
    .surface-card,
    .brand-card,
    .scene-card,
    .quick-idea-card,
    .brand-identity-banner,
    .output-stage-live,
    .output-empty-card,
    .action-anchor-card,
    .qc-action-card,
    .qc-action-card-fail,
    .sb-brand,
    .sb-cta-card {
        box-shadow: 2px 2px 0px #111111 !important;
        max-width: 100% !important;
    }

    .studio-header,
    .brutal-hero-main,
    .brutal-hero-cta,
    .surface-card,
    .brand-card,
    .scene-card {
        padding: 0.85rem 0.9rem !important;
    }

    .brutal-kpi {
        padding: 0.85rem 0.95rem !important;
        min-height: auto !important;
    }

    .brutal-kpi-value {
        font-size: 30px !important;
    }

    .brutal-hero-title {
        font-size: 26px !important;
    }

    .studio-page-title {
        font-size: 1.45rem !important;
    }

    .workspace-portrait-box {
        height: 300px !important;
    }

    .brutal-card-body {
        padding: 0.8rem 0.9rem !important;
    }

    .brand-stats-row {
        grid-template-columns: 1fr !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stExpander"],
    [data-testid="stMetric"],
    [data-testid="stStatusWidget"] {
        box-shadow: 2px 2px 0px #111111 !important;
        max-width: 100% !important;
    }

    .stApp .stButton > button,
    .stApp .stDownloadButton > button,
    .stApp .stFormSubmitButton > button,
    .stApp .stLinkButton > a {
        min-height: 44px !important;
        width: 100% !important;
    }

    pre,
    code,
    table,
    [data-testid="stCodeBlock"],
    [data-testid="stCodeBlock"] pre,
    [data-testid="stDataFrame"],
    [data-testid="stTable"] {
        overflow-x: auto !important;
        max-width: 100% !important;
    }
}
</style>
"""


REAL_ESTATE_THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg-canvas: #F8FAFC;
    --bg-sidebar: #0F2942;
    --bg-card: #FFFFFF;
    --bg-input: #FFFFFF;
    --ink: #0F172A;
    --ink-muted: #334155;
    --border-ink: #E2E8F0;
    --shadow-hard: 0 4px 18px rgba(15, 23, 42, 0.06);
    --shadow-hard-sm: 0 2px 10px rgba(15, 23, 42, 0.05);
}

html, body, .stApp {
    font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
    background-color: #F8FAFC !important;
    color: #0F172A !important;
}

h1, h2, h3, h4, h5 {
    font-family: 'Inter', system-ui, sans-serif !important;
    color: #0F172A !important;
}

.stMarkdown p, .stMarkdown li, [data-testid="stText"] {
    color: #334155 !important;
}

section[data-testid="stMain"] [data-testid="stMainBlockContainer"],
div[data-testid="stMainBlockContainer"],
.stMainBlockContainer,
.main .block-container,
.block-container {
    max-width: 1280px !important;
    padding: 1.5rem 2rem 3rem 2rem !important;
}

header[data-testid="stHeader"] {
    background: #F8FAFC !important;
    border-bottom: 1px solid #E2E8F0 !important;
}

section[data-testid="stSidebar"] {
    background-color: #0F2942 !important;
    border-right: 1px solid #1E3A5F !important;
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
.sb-section-label {
    color: #F8FAFC !important;
}

.sb-brand, .sb-biz-card, .sb-biz-card-active {
    background: #1E3A5F !important;
    border: 1px solid rgba(255, 255, 255, 0.14) !important;
    box-shadow: none !important;
    border-radius: 12px !important;
}

.sb-brand-title, .sb-biz-name { color: #FFFFFF !important; }
.sb-brand-sub, .sb-biz-meta { color: #DBEAFE !important; }
.sb-brand-icon { background: #1D4ED8 !important; color: #FFFFFF !important; border: none !important; box-shadow: none !important; }
.sb-cta-card { background: linear-gradient(135deg, #1D4ED8 0%, #2563EB 100%) !important; border: none !important; box-shadow: 0 4px 14px rgba(29, 78, 216, 0.35) !important; }
.sb-cta-eyebrow { color: #DBEAFE !important; }

section[data-testid="stSidebar"] .stButton > button[kind="secondary"],
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"] {
    background: rgba(255, 255, 255, 0.08) !important;
    color: #F8FAFC !important;
    border: 1px solid rgba(255, 255, 255, 0.14) !important;
    box-shadow: none !important;
    border-radius: 10px !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"] *,
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"] * {
    color: #F8FAFC !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover,
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"]:hover {
    background: #1E3A5F !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"],
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"],
.stApp .stButton > button[kind="primary"],
.stApp .stButton > button[data-testid="stBaseButton-primary"],
.stApp .stFormSubmitButton > button[kind="primary"],
.stApp .stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: #1D4ED8 !important;
    background-color: #1D4ED8 !important;
    color: #FFFFFF !important;
    border: 1px solid #1E40AF !important;
    border-radius: 10px !important;
    box-shadow: 0 2px 8px rgba(29, 78, 216, 0.25) !important;
}

.stApp .stButton > button[kind="primary"]:hover,
.stApp .stFormSubmitButton > button[kind="primary"]:hover {
    background: #1E40AF !important;
    background-color: #1E40AF !important;
}

.studio-header, .brutal-card, .surface-card, .brand-card, .scene-card,
.quick-idea-card, .output-empty-card, div[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stExpander"], [data-testid="stMetric"], [data-testid="stStatusWidget"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 14px !important;
    box-shadow: 0 4px 18px rgba(15, 23, 42, 0.06) !important;
}

.brutal-card-bar { border-bottom: 1px solid #E2E8F0 !important; }
.brutal-bar-yellow, .brutal-bar-blue, .brutal-bar-green, .brutal-bar-charcoal {
    background: #EFF6FF !important;
    color: #1D4ED8 !important;
}
.brutal-bar-yellow .brutal-card-title, .brutal-bar-blue .brutal-card-title,
.brutal-bar-green .brutal-card-title, .brutal-bar-charcoal .brutal-card-title { color: #0F2942 !important; }
.brutal-bar-yellow .brutal-card-sub, .brutal-bar-blue .brutal-card-sub,
.brutal-bar-green .brutal-card-sub, .brutal-bar-charcoal .brutal-card-sub { color: #1D4ED8 !important; }

.brutal-hero-main {
    background: linear-gradient(135deg, #0F2942 0%, #1D4ED8 100%) !important;
    border: none !important;
    border-radius: 14px !important;
    padding: 1.4rem 1.6rem !important;
    box-shadow: 0 8px 26px rgba(15, 41, 66, 0.18) !important;
}
.brutal-hero-main h1, .brutal-hero-main h2, .brutal-hero-main h3,
.brutal-hero-main .brutal-hero-title {
    color: #FFFFFF !important;
}
.brutal-hero-main p, .brutal-hero-main .brutal-hero-subtitle {
    color: #E0F2FE !important;
}
.brutal-hero-eyebrow {
    background: rgba(186, 230, 253, 0.16) !important;
    color: #BAE6FD !important;
    border: 1px solid rgba(186, 230, 253, 0.4) !important;
    border-radius: 999px !important;
    padding: 4px 12px !important;
    font-size: 0.78rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.04em !important;
    display: inline-block !important;
    margin-bottom: 0.55rem !important;
}

@keyframes flowPulse {
    0%, 100% { opacity: 0.45; transform: translateX(0); }
    50% { opacity: 1; transform: translateX(3px); }
}

.flow-steps-row {
    display: flex !important;
    align-items: center !important;
    flex-wrap: wrap !important;
    gap: 8px !important;
    margin: 10px 0 !important;
}
.flow-step-chip {
    background: #FFFFFF !important;
    color: #0F172A !important;
    border: 1px solid #BFDBFE !important;
    border-radius: 10px !important;
    padding: 7px 11px !important;
    font-size: 0.82rem !important;
    font-weight: 700 !important;
    box-shadow: 0 2px 6px rgba(29, 78, 216, 0.08) !important;
}
.flow-step-final {
    background: #1D4ED8 !important;
    color: #FFFFFF !important;
    border-color: #1D4ED8 !important;
}
.flow-arrow {
    color: #1D4ED8 !important;
    font-weight: 800 !important;
    font-size: 1rem !important;
    display: inline-block !important;
    animation: flowPulse 1.8s ease-in-out infinite !important;
}
.flow-arrow-delay { animation-delay: 0.45s !important; }

.guardrail-grid {
    display: grid !important;
    grid-template-columns: repeat(2, 1fr) !important;
    gap: 8px !important;
}
.guardrail-chip {
    background: #F8FAFC !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 10px !important;
    padding: 9px 10px !important;
    font-size: 0.82rem !important;
    line-height: 1.35 !important;
    color: #334155 !important;
    display: flex !important;
    align-items: flex-start !important;
    gap: 6px !important;
}
.guardrail-chip-icon { flex-shrink: 0 !important; }
.guardrail-footer { margin-top: 10px !important; }
.bw-pill-amber { background: #FFFBEB !important; color: #B45309 !important; border: 1px solid #FDE68A !important; }

.brutal-hero-cta {
    background: #EFF6FF !important;
    border: 1px solid #BFDBFE !important;
    border-radius: 14px !important;
    padding: 1.4rem 1.5rem !important;
    box-shadow: 0 4px 18px rgba(29, 78, 216, 0.08) !important;
}
.brutal-hero-cta-kicker, .brutal-hero-cta-title { color: #0F172A !important; }
.brutal-hero-cta-sub { color: #334155 !important; }

.brutal-kpi {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 14px !important;
    padding: 16px 18px !important;
    min-height: 120px !important;
    height: 100% !important;
    box-shadow: 0 4px 18px rgba(15, 23, 42, 0.06) !important;
    color: #0F172A !important;
}
.brutal-kpi-yellow { background: #EFF6FF !important; border: 1px solid #BFDBFE !important; border-top: 4px solid #1D4ED8 !important; }
.brutal-kpi-yellow .brutal-kpi-icon { background: #DBEAFE !important; color: #1D4ED8 !important; border-color: #93C5FD !important; }
.brutal-kpi-blue { background: #FFFBEB !important; border: 1px solid #FDE68A !important; border-top: 4px solid #D97706 !important; }
.brutal-kpi-blue .brutal-kpi-icon { background: #FEF3C7 !important; color: #D97706 !important; border-color: #FCD34D !important; }
.brutal-kpi-green { background: #ECFDF5 !important; border: 1px solid #A7F3D0 !important; border-top: 4px solid #059669 !important; }
.brutal-kpi-green .brutal-kpi-icon { background: #D1FAE5 !important; color: #059669 !important; border-color: #6EE7B7 !important; }
.brutal-kpi-red { background: #FFF1F2 !important; border: 1px solid #FECDD3 !important; border-top: 4px solid #E11D48 !important; }
.brutal-kpi-red .brutal-kpi-icon { background: #FFE4E6 !important; color: #E11D48 !important; border-color: #FDA4AF !important; }
.brutal-kpi-label, .brutal-kpi-value, .brutal-kpi-delta { color: #0F172A !important; }
.brutal-kpi-icon { background: #EFF6FF !important; color: #1D4ED8 !important; border: 1px solid #BFDBFE !important; box-shadow: none !important; }

.brand-stats-row {
    display: grid !important;
    grid-template-columns: repeat(3, 1fr) !important;
    gap: 10px !important;
    margin-top: 14px !important;
}

.brand-stat-box {
    background: #F8FAFC !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 10px !important;
    padding: 10px 8px !important;
    text-align: center !important;
}

.brand-card {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 14px !important;
    padding: 16px 18px !important;
    margin-bottom: 12px !important;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04) !important;
}

.brand-card-active {
    border: 1.5px solid #1D4ED8 !important;
    box-shadow: 0 4px 14px rgba(29, 78, 216, 0.08) !important;
}

.brand-card-top {
    display: flex !important;
    align-items: center !important;
    justify-content: space-between !important;
    gap: 12px !important;
}

.brand-card-head-left {
    display: flex !important;
    align-items: center !important;
    gap: 10px !important;
    min-width: 0;
}

.brand-avatar {
    width: 40px !important;
    height: 40px !important;
    border-radius: 10px !important;
    background: #EFF6FF !important;
    color: #1D4ED8 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    flex-shrink: 0 !important;
}

.brand-title { font-size: 0.98rem !important; font-weight: 700 !important; color: #0F172A !important; line-height: 1.25 !important; }
.brand-subtitle { font-size: 0.80rem !important; font-weight: 500 !important; color: #475569 !important; margin-top: 2px !important; }
.bw-pill { border-radius: 999px !important; padding: 4px 12px !important; font-size: 0.78rem !important; font-weight: 600 !important; white-space: nowrap !important; }
.bw-pill-active { background: #DCFCE7 !important; color: #15803D !important; }
.bw-pill-inactive { background: #F1F5F9 !important; color: #475569 !important; }
.brand-stat-num { font-size: 1.25rem !important; font-weight: 700 !important; color: #0F172A !important; line-height: 1.2 !important; }
.brand-stat-lbl { font-size: 0.75rem !important; font-weight: 600 !important; color: #64748B !important; text-transform: uppercase !important; letter-spacing: 0.04em !important; margin-top: 2px !important; }

.lc-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
.lc-title { font-size: 1.08rem; font-weight: 700; color: #0F172A; line-height: 1.25; }
.lc-meta { font-size: 0.85rem; font-weight: 600; color: #475569; margin-top: 3px; }
.lc-snippet { font-size: 0.96rem; color: #334155; margin-top: 6px; line-height: 1.45; }

.pill { border: 1px solid #BFDBFE !important; background: #EFF6FF !important; color: #1D4ED8 !important; }
.stApp .stButton > button[kind="secondary"],
.stApp .stDownloadButton > button {
    background: #FFFFFF !important;
    color: #0F172A !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 10px !important;
    box-shadow: none !important;
}

.stTextInput input, .stTextArea textarea, .stNumberInput input,
.stSelectbox div[data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 10px !important;
    color: #0F172A !important;
}

[data-baseweb="tab-list"] { border-bottom: 1px solid #E2E8F0 !important; }
[data-baseweb="tab-list"] button[data-baseweb="tab"] {
    border: 1px solid #E2E8F0 !important;
    background: #FFFFFF !important;
    color: #334155 !important;
    box-shadow: none !important;
}
[data-baseweb="tab-list"] button[data-baseweb="tab"][aria-selected="true"] {
    background: #EFF6FF !important;
    color: #1D4ED8 !important;
    border-color: #1D4ED8 !important;
    box-shadow: none !important;
}
</style>
"""

NUMEROLOGY_THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --bg-canvas: #120B07;
    --bg-sidebar: #0D0805;
    --bg-card: #1C120B;
    --bg-input: #24170E;
    --ink: #F8FAFC;
    --ink-muted: #D6C7B2;
    --border-ink: rgba(245, 158, 11, 0.28);
}

html, body, .stApp {
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif !important;
    background-color: #120B07 !important;
    background-image: radial-gradient(circle at 88% 8%, rgba(245, 158, 11, 0.14) 0%, transparent 45%) !important;
    color: #F8FAFC !important;
}

h1, h2, h3, h4, h5, .studio-page-title, .brutal-hero-title, .brutal-card-title {
    font-family: 'Playfair Display', Georgia, serif !important;
    color: #FEF3C7 !important;
}

.stMarkdown p, .stMarkdown li, [data-testid="stText"], [data-testid="stCaptionContainer"] p {
    color: #D6C7B2 !important;
}

section[data-testid="stMain"] [data-testid="stMainBlockContainer"],
div[data-testid="stMainBlockContainer"],
.stMainBlockContainer,
.main .block-container,
.block-container {
    max-width: 1280px !important;
    padding: 1.5rem 2rem 3rem 2rem !important;
}

header[data-testid="stHeader"] {
    background: #0D0805 !important;
    border-bottom: 1px solid rgba(245, 158, 11, 0.18) !important;
}

section[data-testid="stSidebar"] {
    background-color: #0D0805 !important;
    border-right: 1px solid rgba(245, 158, 11, 0.24) !important;
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
.sb-section-label {
    color: #FEF3C7 !important;
}

.sb-brand, .sb-biz-card, .sb-biz-card-active {
    background: #1C120B !important;
    border: 1px solid rgba(245, 158, 11, 0.32) !important;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45) !important;
    border-radius: 14px !important;
}
.sb-brand-title, .sb-biz-name { color: #FEF3C7 !important; }
.sb-brand-sub, .sb-biz-meta { color: #D6C7B2 !important; }
.sb-brand-icon { background: linear-gradient(135deg, #F59E0B, #D97706) !important; color: #120B07 !important; border: none !important; box-shadow: none !important; }
.sb-cta-card { background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%) !important; border: none !important; box-shadow: 0 6px 18px rgba(245, 158, 11, 0.28) !important; }
.sb-cta-eyebrow, .sb-cta-title { color: #120B07 !important; }

section[data-testid="stSidebar"] .stButton > button[kind="secondary"],
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"] {
    background: #1C120B !important;
    color: #FEF3C7 !important;
    border: 1px solid rgba(245, 158, 11, 0.28) !important;
    box-shadow: none !important;
    border-radius: 999px !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="secondary"] *,
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"] * { color: #FEF3C7 !important; }

section[data-testid="stSidebar"] .stButton > button[kind="primary"],
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"],
.stApp .stButton > button[kind="primary"],
.stApp .stButton > button[data-testid="stBaseButton-primary"],
.stApp .stFormSubmitButton > button[kind="primary"],
.stApp .stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%) !important;
    color: #120B07 !important;
    border: none !important;
    border-radius: 999px !important;
    font-weight: 800 !important;
    box-shadow: 0 4px 16px rgba(245, 158, 11, 0.3) !important;
}
.stApp .stButton > button[kind="primary"] *,
.stApp .stFormSubmitButton > button[kind="primary"] *,
section[data-testid="stSidebar"] .stButton > button[kind="primary"] * {
    color: #120B07 !important;
}

.studio-header, .brutal-card, .surface-card, .brand-card, .scene-card,
.quick-idea-card, .output-empty-card, div[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stExpander"], [data-testid="stMetric"], [data-testid="stStatusWidget"] {
    background: #1C120B !important;
    border: 1px solid rgba(245, 158, 11, 0.28) !important;
    border-radius: 16px !important;
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.45) !important;
    color: #F8FAFC !important;
}

.brutal-card-bar {
    background: #24170E !important;
    border-bottom: 1px solid rgba(245, 158, 11, 0.25) !important;
}
.brutal-card-sub, .chart-subtitle, .brand-stat-lbl, .brand-stat-num { color: #D6C7B2 !important; }
.brutal-card-body, .brand-title, .chart-title { color: #F8FAFC !important; }

.brutal-hero-main {
    background: linear-gradient(135deg, #1A1008 0%, #2D1B0C 55%, #4A2B0E 100%) !important;
    border: 1px solid rgba(245, 158, 11, 0.40) !important;
    border-radius: 14px !important;
    padding: 1.4rem 1.6rem !important;
    box-shadow: 0 10px 34px rgba(0, 0, 0, 0.5) !important;
}
.brutal-hero-eyebrow {
    background: rgba(245, 158, 11, 0.14) !important;
    color: #FBBF24 !important;
    border: 1px solid rgba(245, 158, 11, 0.45) !important;
    border-radius: 999px !important;
    padding: 4px 12px !important;
    font-size: 0.78rem !important;
    font-weight: 700 !important;
    display: inline-block !important;
    margin-bottom: 0.55rem !important;
}
.brutal-hero-main .brutal-hero-title { color: #FEF3C7 !important; }
.brutal-hero-main .brutal-hero-subtitle { color: #E5D5C0 !important; }
.brutal-hero-cta {
    background: #1C120B !important;
    border: 1px solid rgba(245, 158, 11, 0.30) !important;
    border-top: 3px solid #F59E0B !important;
    border-radius: 14px !important;
    padding: 1.3rem 1.4rem !important;
    color: #FEF3C7 !important;
}
.brutal-hero-cta-kicker { color: #FBBF24 !important; }
.brutal-hero-cta-title { color: #FEF3C7 !important; }
.brutal-hero-cta-sub { color: #D6C7B2 !important; }
.flow-steps-row { display: flex !important; align-items: center !important; flex-wrap: wrap !important; gap: 8px !important; margin: 10px 0 !important; }
.flow-step-chip { background: rgba(18, 11, 7, 0.14) !important; color: #120B07 !important; border: 1px solid rgba(18, 11, 7, 0.28) !important; border-radius: 10px !important; padding: 6px 10px !important; font-size: 0.82rem !important; font-weight: 700 !important; }
.flow-step-final { background: #120B07 !important; color: #FEF3C7 !important; }
.flow-arrow { color: #120B07 !important; font-weight: 800 !important; }
.guardrail-grid { display: grid !important; grid-template-columns: repeat(2, 1fr) !important; gap: 8px !important; }
.guardrail-chip { background: #26180F !important; border: 1px solid rgba(245, 158, 11, 0.2) !important; border-radius: 10px !important; padding: 9px 10px !important; font-size: 0.82rem !important; line-height: 1.35 !important; color: #D6C7B2 !important; display: flex !important; align-items: flex-start !important; gap: 6px !important; }
.guardrail-chip-icon { flex-shrink: 0 !important; }
.guardrail-footer { margin-top: 10px !important; }
.bw-pill-amber { background: rgba(245, 158, 11, 0.16) !important; color: #FCD34D !important; border: 1px solid rgba(245, 158, 11, 0.35) !important; }

.brutal-kpi {
    background: #1E160E !important;
    border: 1px solid rgba(245, 158, 11, 0.28) !important;
    border-radius: 14px !important;
    padding: 16px 18px !important;
    min-height: 122px !important;
    height: 100% !important;
    box-shadow: 0 8px 26px rgba(0, 0, 0, 0.45) !important;
    color: #FEF3C7 !important;
}
.brutal-kpi-yellow { background: #1E160E !important; border-top: 4px solid #F59E0B !important; }
.brutal-kpi-blue { background: #1F1810 !important; border-top: 4px solid #EAB308 !important; }
.brutal-kpi-green { background: #101E17 !important; border-top: 4px solid #10B981 !important; }
.brutal-kpi-red { background: #231214 !important; border-top: 4px solid #F43F5E !important; }
.brutal-kpi-label { color: #D6C7B2 !important; }
.brutal-kpi-value { color: #FEF3C7 !important; font-size: 1.8rem !important; font-weight: 700 !important; }
.brutal-kpi-delta { color: #D6C7B2 !important; }
.brutal-kpi-icon { background: rgba(245, 158, 11, 0.14) !important; color: #FBBF24 !important; border: 1px solid rgba(245, 158, 11, 0.45) !important; box-shadow: none !important; }

.lc-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
.lc-title { font-family: 'Playfair Display', Georgia, serif !important; font-size: 1.05rem; font-weight: 700; color: #FEF3C7 !important; line-height: 1.25; }
.lc-meta { font-size: 0.85rem; font-weight: 600; color: #D6C7B2 !important; margin-top: 3px; }
.lc-snippet { font-size: 0.96rem; color: #E5D5C0 !important; margin-top: 6px; line-height: 1.45; }

.quick-idea-card { background: #1C120B !important; border: 1px solid rgba(245, 158, 11, 0.35) !important; color: #FEF3C7 !important; }
.quick-idea-title { color: #FEF3C7 !important; }
.quick-idea-hint { color: #D6C7B2 !important; }
.quick-idea-tag { background: rgba(245, 158, 11, 0.16) !important; color: #FBBF24 !important; border: 1px solid rgba(245, 158, 11, 0.4) !important; }

.brand-stats-row {
    display: grid !important;
    grid-template-columns: repeat(3, 1fr) !important;
    gap: 10px !important;
    margin-top: 14px !important;
}

.brand-stat-box {
    background: #26180F !important;
    border: 1px solid rgba(245, 158, 11, 0.18) !important;
    border-radius: 10px !important;
    padding: 10px 8px !important;
    text-align: center !important;
}

.brand-card {
    background: #1C120B !important;
    border: 1px solid rgba(245, 158, 11, 0.28) !important;
    border-radius: 14px !important;
    padding: 16px 18px !important;
    margin-bottom: 12px !important;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.45) !important;
}

.brand-card-active {
    border: 1.5px solid #F59E0B !important;
    box-shadow: 0 4px 18px rgba(245, 158, 11, 0.12) !important;
}

.brand-card-top {
    display: flex !important;
    align-items: center !important;
    justify-content: space-between !important;
    gap: 12px !important;
}

.brand-card-head-left {
    display: flex !important;
    align-items: center !important;
    gap: 10px !important;
    min-width: 0;
}

.brand-avatar {
    width: 40px !important;
    height: 40px !important;
    border-radius: 10px !important;
    background: rgba(245, 158, 11, 0.16) !important;
    color: #FBBF24 !important;
    border: 1px solid rgba(245, 158, 11, 0.35) !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    flex-shrink: 0 !important;
}

.brand-title { font-size: 0.98rem !important; font-weight: 700 !important; color: #FEF3C7 !important; line-height: 1.25 !important; }
.brand-subtitle { font-size: 0.80rem !important; font-weight: 500 !important; color: #D6C7B2 !important; margin-top: 2px !important; }
.bw-pill { border-radius: 999px !important; padding: 4px 12px !important; font-size: 0.78rem !important; font-weight: 600 !important; white-space: nowrap !important; }
.bw-pill-active { background: rgba(34, 197, 94, 0.18) !important; color: #86EFAC !important; border: 1px solid rgba(34, 197, 94, 0.35) !important; }
.bw-pill-inactive { background: rgba(255, 255, 255, 0.08) !important; color: #D6C7B2 !important; }
.brand-stat-num { font-size: 1.25rem !important; font-weight: 700 !important; color: #FEF3C7 !important; line-height: 1.2 !important; }
.brand-stat-lbl { font-size: 0.75rem !important; font-weight: 600 !important; color: #D6C7B2 !important; text-transform: uppercase !important; letter-spacing: 0.04em !important; margin-top: 2px !important; }

.pill { background: rgba(245, 158, 11, 0.12) !important; color: #FBBF24 !important; border: 1px solid rgba(245, 158, 11, 0.5) !important; }
.stApp .stButton > button:not([kind="primary"]),
.stApp .stButton > button[kind="secondary"],
.stApp .stDownloadButton > button {
    background: #2A1B10 !important;
    color: #FEF3C7 !important;
    border: 1px solid rgba(245, 158, 11, 0.55) !important;
    border-radius: 10px !important;
    box-shadow: none !important;
}
.stApp .stButton > button:not([kind="primary"]):hover,
.stApp .stButton > button[kind="secondary"]:hover,
.stApp .stDownloadButton > button:hover {
    background: #F59E0B !important;
    color: #120B07 !important;
    border-color: #F59E0B !important;
}
.stApp .stButton > button:not([kind="primary"]) *,
.stApp .stButton > button[kind="secondary"] *,
.stApp .stDownloadButton > button * { color: #FEF3C7 !important; }
.stApp .stButton > button:not([kind="primary"]):hover *,
.stApp .stButton > button[kind="secondary"]:hover *,
.stApp .stDownloadButton > button:hover * { color: #120B07 !important; }

[data-testid="stWidgetLabel"] p, .stTextInput label, .stTextArea label,
.stSelectbox label, .stMultiSelect label, .stNumberInput label,
.stDateInput label, .stTimeInput label, .stRadio > label,
.stCheckbox label span, [data-testid="stExpander"] summary, [data-testid="stExpander"] summary p {
    color: #FEF3C7 !important;
}

.stTextInput input, .stTextArea textarea, .stNumberInput input,
.stDateInput input, .stTimeInput input,
.stSelectbox div[data-baseweb="select"] > div,
.stMultiSelect div[data-baseweb="select"] > div,
[data-testid="stFileUploader"] section {
    background-color: #24170E !important;
    border: 1px solid rgba(245, 158, 11, 0.38) !important;
    color: #F8FAFC !important;
}
.stSelectbox div[data-baseweb="select"] span,
.stSelectbox div[data-baseweb="select"] input,
[data-testid="stFileUploader"] section * { color: #F8FAFC !important; }

div[data-baseweb="popover"], ul[role="listbox"] {
    background-color: #1C120B !important;
    border: 1px solid rgba(245, 158, 11, 0.4) !important;
}
ul[role="listbox"] li[role="option"] { color: #FEF3C7 !important; }
ul[role="listbox"] li[role="option"]:hover, ul[role="listbox"] li[aria-selected="true"] {
    background-color: rgba(245, 158, 11, 0.22) !important;
    color: #FEF3C7 !important;
}

[data-baseweb="tab-list"] { border-bottom: 1px solid rgba(245, 158, 11, 0.3) !important; }
[data-baseweb="tab-list"] button[data-baseweb="tab"] {
    background: #24170E !important;
    color: #D6C7B2 !important;
    border: 1px solid rgba(245, 158, 11, 0.3) !important;
    box-shadow: none !important;
}
[data-baseweb="tab-list"] button[data-baseweb="tab"] * { color: #D6C7B2 !important; }
[data-baseweb="tab-list"] button[data-baseweb="tab"][aria-selected="true"] {
    background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%) !important;
    border-color: #F59E0B !important;
    box-shadow: none !important;
}
[data-baseweb="tab-list"] button[data-baseweb="tab"][aria-selected="true"] * { color: #120B07 !important; }

[data-testid="stCodeBlock"] pre {
    background-color: #24170E !important;
    border: 1px solid rgba(245, 158, 11, 0.35) !important;
    color: #FEF3C7 !important;
}
</style>
"""


MOBILE_RESPONSIVE_CSS = """
<style>
@media (max-width: 768px) {
    html, body, .stApp { overflow-x: hidden !important; }
    section[data-testid="stMain"] [data-testid="stMainBlockContainer"],
    div[data-testid="stMainBlockContainer"],
    .stMainBlockContainer,
    .main .block-container,
    .block-container {
        padding: 0.75rem 0.65rem 2.5rem 0.65rem !important;
        max-width: 100% !important;
    }
    [data-testid="stHorizontalBlock"] { flex-direction: column !important; gap: 0.65rem !important; }
    [data-testid="column"] { width: 100% !important; min-width: 100% !important; flex: 1 1 100% !important; }
    .brutal-hero-grid { grid-template-columns: 1fr !important; }
    .brand-stats-row { grid-template-columns: repeat(3, 1fr) !important; gap: 6px !important; }
    .guardrail-grid { grid-template-columns: 1fr !important; }
    .workspace-portrait-box { height: 300px !important; }
    .stApp .stButton > button,
    .stApp .stDownloadButton > button,
    .stApp .stFormSubmitButton > button,
    .stApp .stLinkButton > a { min-height: 44px !important; width: 100% !important; }
    pre, code, table, [data-testid="stCodeBlock"], [data-testid="stCodeBlock"] pre,
    [data-testid="stDataFrame"], [data-testid="stTable"] { overflow-x: auto !important; max-width: 100% !important; }
}
</style>
"""


def inject_custom_css(workspace_id: str | None = None) -> None:
    """Inject ONLY the active workspace's dedicated brand theme (plus mobile responsiveness)."""
    if workspace_id == "real_estate":
        raw_css = REAL_ESTATE_THEME_CSS
    elif workspace_id == "numerology":
        raw_css = NUMEROLOGY_THEME_CSS
    else:
        raw_css = DESIGN_SYSTEM_CSS
    compact = "\n".join(line.strip() for line in raw_css.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)
    if workspace_id in ("real_estate", "numerology"):
        compact_mobile = "\n".join(line.strip() for line in MOBILE_RESPONSIVE_CSS.splitlines() if line.strip())
        st.markdown(compact_mobile, unsafe_allow_html=True)
