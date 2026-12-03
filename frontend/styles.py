"""Dark-slate SaaS design system for AI Marketing Studio (Brandlix & TOPHTMLCSS inspired)."""

import streamlit as st

DESIGN_SYSTEM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

:root {
    --bg-canvas: #0B0F19;
    --bg-sidebar: #080B12;
    --bg-card: #131926;
    --bg-input: #1A2234;
    --primary: #7C6BFF;
    --primary-start: #6558F5;
    --primary-end: #8B5CF6;
    --accent-cyan: #22D3EE;
    --accent-emerald: #10B981;
    --accent-amber: #F59E0B;
    --accent-rose: #F43F5E;
    --text-main: #F1F5F9;
    --text-heading: #F8FAFC;
    --text-muted: #94A3B8;
    --border-card: rgba(148, 163, 184, 0.14);
    --border-input: #334155;
}

/* Base dark-slate canvas & breathable typography */
html, body, .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
    background-color: var(--bg-canvas) !important;
    color: var(--text-main) !important;
    font-size: 15px;
    line-height: 1.55;
}

.block-container {
    padding-top: 1.35rem !important;
    padding-bottom: 2.5rem !important;
    padding-left: 2.2rem !important;
    padding-right: 2.2rem !important;
    max-width: 1440px !important;
}

header[data-testid="stHeader"] {
    background: rgba(11, 15, 25, 0.84) !important;
    backdrop-filter: blur(10px);
    border-bottom: 1px solid rgba(148, 163, 184, 0.08);
    height: 2.75rem !important;
}

[data-testid="stToolbar"] {
    right: 1rem;
}

h1, h2, h3, h4, h5 {
    font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: var(--text-heading) !important;
    letter-spacing: -0.02em;
    font-weight: 600 !important;
}

.stMarkdown p, .stMarkdown li {
    color: #CBD5E1;
}

.stMarkdown a {
    color: #93C5FD !important;
    text-decoration: none;
}

.stMarkdown a:hover {
    color: #C4B5FD !important;
    text-decoration: underline;
}

code {
    background: rgba(124, 107, 255, 0.15) !important;
    color: #C4B5FD !important;
    border: 1px solid rgba(124, 107, 255, 0.25);
    border-radius: 6px !important;
    padding: 0.1rem 0.38rem !important;
    font-size: 0.84em !important;
}

hr {
    border-color: rgba(148, 163, 184, 0.14) !important;
}

/* Deep Slate Sidebar */
section[data-testid="stSidebar"] {
    background-color: #080B12 !important;
    border-right: 1px solid rgba(148, 163, 184, 0.12) !important;
    min-width: 285px !important;
    max-width: 300px !important;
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
    color: #E2E8F0 !important;
}

/* Sidebar Brand Lockup */
.sb-brand {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.35rem 0.25rem 0.9rem 0.25rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.12);
    margin-bottom: 0.95rem;
}

.sb-brand-icon {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: linear-gradient(135deg, #6558F5 0%, #8B5CF6 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #FFFFFF !important;
    font-weight: 800;
    font-size: 1.05rem;
    box-shadow: 0 4px 16px rgba(124, 107, 255, 0.4);
    flex-shrink: 0;
}

.sb-brand-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 0.95rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: #F8FAFC !important;
    line-height: 1.15;
}

.sb-brand-sub {
    font-size: 0.73rem;
    color: #94A3B8 !important;
    letter-spacing: 0.02em;
}

.sb-section-label {
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: #64748B !important;
    margin: 0.8rem 0 0.45rem 0.2rem;
}

/* Sidebar Navigation Buttons */
section[data-testid="stSidebar"] .stButton > button {
    justify-content: flex-start !important;
    text-align: left !important;
    border-radius: 10px !important;
    padding: 0.58rem 0.85rem !important;
    font-size: 0.88rem !important;
    font-weight: 500 !important;
    margin-bottom: 0.18rem !important;
    transition: all 0.16s ease !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
    background: transparent !important;
    border: 1px solid transparent !important;
    color: #CBD5E1 !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
    background: #131926 !important;
    border-color: rgba(148, 163, 184, 0.2) !important;
    color: #F8FAFC !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(90deg, rgba(124, 107, 255, 0.26) 0%, rgba(139, 92, 246, 0.12) 100%) !important;
    border: 1px solid rgba(124, 107, 255, 0.55) !important;
    border-left: 3px solid #7C6BFF !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 12px rgba(124, 107, 255, 0.18);
}

/* Sidebar Business Identity Cards */
.sb-biz-card {
    background: #111725;
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 12px;
    padding: 0.7rem 0.8rem;
    margin-bottom: 0.4rem;
}

.sb-biz-card-active {
    background: linear-gradient(135deg, rgba(124, 107, 255, 0.16) 0%, #131926 100%);
    border: 1px solid rgba(124, 107, 255, 0.65);
    box-shadow: 0 0 0 1px rgba(124, 107, 255, 0.2);
}

.sb-biz-name {
    font-size: 0.83rem;
    font-weight: 600;
    color: #F8FAFC !important;
    line-height: 1.25;
}

.sb-biz-meta {
    font-size: 0.72rem;
    color: #94A3B8 !important;
    margin-top: 0.2rem;
}

/* Top Header Bar */
.studio-header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    padding-bottom: 0.95rem;
    margin-bottom: 1.2rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
}

.studio-header-left {
    display: flex;
    flex-direction: column;
    gap: 0.18rem;
}

.studio-greeting {
    font-size: 0.82rem;
    font-weight: 500;
    color: #94A3B8;
}

.studio-page-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 1.6rem;
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.025em;
    line-height: 1.2;
}

.studio-header-right {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
}

/* Welcome Hero Banner */
.hero-banner {
    background: linear-gradient(135deg, #131926 0%, #1A1F38 55%, #122136 100%);
    border: 1px solid rgba(124, 107, 255, 0.28);
    border-radius: 14px;
    padding: 1.5rem 1.75rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.05);
}

.hero-eyebrow {
    display: inline-block;
    font-size: 0.73rem;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: #C4B5FD;
    background: rgba(124, 107, 255, 0.18);
    border: 1px solid rgba(124, 107, 255, 0.35);
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    margin-bottom: 0.6rem;
}

.hero-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 1.7rem;
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.025em;
    margin: 0 0 0.35rem 0;
}

.hero-subtitle {
    font-size: 0.95rem;
    color: #94A3B8;
    margin: 0;
}

/* Elevated Slate / Glass KPI Cards */
.kpi-card {
    background: #131926;
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-top: 3px solid #7C6BFF;
    border-radius: 14px;
    padding: 1.05rem 1.15rem;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.03);
    margin-bottom: 0.75rem;
    min-height: 114px;
}

.kpi-card.kpi-blue { border-top-color: #22D3EE; }
.kpi-card.kpi-green { border-top-color: #10B981; }
.kpi-card.kpi-amber { border-top-color: #F59E0B; }
.kpi-card.kpi-red { border-top-color: #F43F5E; }
.kpi-card.kpi-slate { border-top-color: #64748B; }

.kpi-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 0.5rem;
}

.kpi-label {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #94A3B8;
}

.kpi-icon {
    font-size: 0.95rem;
    color: #C4B5FD;
    background: rgba(124, 107, 255, 0.16);
    border: 1px solid rgba(124, 107, 255, 0.25);
    width: 30px;
    height: 30px;
    border-radius: 8px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

.kpi-card.kpi-blue .kpi-icon { color: #67E8F9; background: rgba(34, 211, 238, 0.14); border-color: rgba(34, 211, 238, 0.25); }
.kpi-card.kpi-green .kpi-icon { color: #6EE7B7; background: rgba(16, 185, 129, 0.14); border-color: rgba(16, 185, 129, 0.25); }
.kpi-card.kpi-amber .kpi-icon { color: #FCD34D; background: rgba(245, 158, 11, 0.15); border-color: rgba(245, 158, 11, 0.28); }
.kpi-card.kpi-red .kpi-icon { color: #FDA4AF; background: rgba(244, 63, 94, 0.15); border-color: rgba(244, 63, 94, 0.28); }
.kpi-card.kpi-slate .kpi-icon { color: #CBD5E1; background: rgba(148, 163, 184, 0.14); border-color: rgba(148, 163, 184, 0.22); }

.kpi-value {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 1.95rem;
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.03em;
    line-height: 1.1;
}

.kpi-sub {
    font-size: 0.78rem;
    color: #94A3B8;
    margin-top: 0.35rem;
}

/* Brand Workspace Showcase Cards */
.brand-card {
    background: #131926;
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 14px;
    padding: 1.25rem 1.35rem;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.24);
    margin-bottom: 0.8rem;
}

.brand-card-active {
    background: linear-gradient(145deg, rgba(124, 107, 255, 0.11) 0%, #131926 55%);
    border-color: rgba(124, 107, 255, 0.6);
    box-shadow: 0 6px 24px rgba(124, 107, 255, 0.16);
}

.brand-card-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.75rem;
    margin-bottom: 0.75rem;
}

.brand-avatar {
    width: 42px;
    height: 42px;
    border-radius: 11px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 0.92rem;
    color: #FFFFFF;
    flex-shrink: 0;
}

.brand-avatar-re { background: linear-gradient(135deg, #6558F5 0%, #22D3EE 100%); }
.brand-avatar-num { background: linear-gradient(135deg, #8B5CF6 0%, #F43F5E 100%); }

.brand-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 1.05rem;
    font-weight: 700;
    color: #F8FAFC;
    line-height: 1.25;
}

.brand-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin: 0.45rem 0 0.85rem 0;
}

.brand-stats-row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.65rem;
    background: #0E131F;
    border: 1px solid rgba(148, 163, 184, 0.12);
    border-radius: 11px;
    padding: 0.7rem 0.8rem;
}

.brand-stat-num {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 1.25rem;
    font-weight: 700;
    color: #F8FAFC;
}

.brand-stat-lbl {
    font-size: 0.74rem;
    color: #94A3B8;
}

/* Studio Surfaces & Storyboards */
.surface-card {
    background: #131926;
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 14px;
    padding: 1.15rem 1.25rem;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.22);
    margin-bottom: 0.85rem;
    color: #E2E8F0;
}

.scene-card {
    background: #131926;
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-left: 4px solid #7C6BFF;
    border-radius: 14px;
    padding: 1rem 1.15rem;
    margin-bottom: 0.75rem;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
    color: #E2E8F0;
}

.scene-label {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #C4B5FD;
    margin-bottom: 0.4rem;
}

/* Telemetry Chart Card Headers */
.chart-head {
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
    margin-bottom: 0.65rem;
    padding-bottom: 0.55rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.12);
}

.chart-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 1rem;
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.015em;
}

.chart-subtitle {
    font-size: 0.8rem;
    color: #94A3B8;
}

/* Studio Brand Banners & Dedicated Output Stage */
.brand-identity-banner {
    border-radius: 14px;
    padding: 0.95rem 1.15rem;
    margin-bottom: 1rem;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.65rem;
}

.brand-identity-re {
    background: linear-gradient(135deg, rgba(101, 88, 245, 0.22) 0%, rgba(6, 182, 212, 0.14) 100%);
    border: 1px solid rgba(124, 107, 255, 0.45);
    box-shadow: 0 4px 18px rgba(101, 88, 245, 0.14);
}

.brand-identity-num {
    background: linear-gradient(135deg, rgba(139, 92, 246, 0.22) 0%, rgba(245, 158, 11, 0.14) 100%);
    border: 1px solid rgba(245, 158, 11, 0.42);
    box-shadow: 0 4px 18px rgba(139, 92, 246, 0.14);
}

.output-stage-card {
    background: linear-gradient(155deg, #131926 0%, #171E35 55%, #111D2E 100%);
    border: 1.5px solid rgba(124, 107, 255, 0.44);
    border-radius: 16px;
    padding: 1.2rem 1.3rem;
    box-shadow: 0 10px 34px rgba(101, 88, 245, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.05);
    margin-bottom: 0.9rem;
}

.output-stage-live {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.14) 0%, rgba(124, 107, 255, 0.16) 100%);
    border: 1px solid rgba(16, 185, 129, 0.42);
    border-radius: 12px;
    padding: 0.85rem 1.05rem;
    margin-bottom: 0.85rem;
}

.output-empty-card {
    background: rgba(11, 15, 25, 0.68);
    border: 1px dashed rgba(124, 107, 255, 0.38);
    border-radius: 14px;
    padding: 1.15rem 1.25rem;
    margin-bottom: 0.9rem;
}

.action-anchor-card {
    background: linear-gradient(135deg, rgba(101, 88, 245, 0.14) 0%, #131926 55%, rgba(6, 182, 212, 0.1) 100%);
    border: 1.5px solid rgba(124, 107, 255, 0.42);
    border-radius: 16px;
    padding: 1.15rem 1.35rem;
    margin-top: 0.45rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.28);
}

.linear-output-divider {
    height: 1px;
    background: linear-gradient(90deg, rgba(124, 107, 255, 0) 0%, rgba(124, 107, 255, 0.48) 50%, rgba(124, 107, 255, 0) 100%);
    margin: 1.4rem 0 1.1rem 0;
}

/* Beginner 4-Step Workflow Flowchart */
.flowchart-row {
    display: grid;
    grid-template-columns: 1fr auto 1fr auto 1fr auto 1fr;
    gap: 0.55rem;
    align-items: stretch;
    padding: 0.25rem 0;
}

.flow-step {
    background: #0F1524;
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-top: 3px solid #7C6BFF;
    border-radius: 12px;
    padding: 0.85rem 0.9rem;
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
}

.flow-step-2 { border-top-color: #06B6D4; }
.flow-step-3 { border-top-color: #F59E0B; }
.flow-step-4 { border-top-color: #10B981; }

.flow-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 24px;
    height: 24px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    color: #FFFFFF;
    background: #7C6BFF;
    margin-right: 0.4rem;
}

.flow-step-2 .flow-badge { background: #06B6D4; }
.flow-step-3 .flow-badge { background: #F59E0B; color: #0B0F19; }
.flow-step-4 .flow-badge { background: #10B981; color: #0B0F19; }

.flow-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 0.94rem;
    font-weight: 600;
    color: #F8FAFC;
    display: flex;
    align-items: center;
}

.flow-desc {
    font-size: 0.83rem;
    color: #CBD5E1;
    line-height: 1.42;
}

.flow-arrow {
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.25rem;
    font-weight: 700;
    color: #7C6BFF;
    padding: 0 0.1rem;
}

@media (max-width: 960px) {
    .flowchart-row {
        grid-template-columns: 1fr;
    }
    .flow-arrow {
        display: none;
    }
}

/* Quality Control Next-Step Action Card */
.qc-action-card {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.14) 0%, #131926 60%, rgba(124, 107, 255, 0.12) 100%);
    border: 1.5px solid rgba(16, 185, 129, 0.45);
    border-radius: 14px;
    padding: 1.05rem 1.2rem;
    margin: 0.75rem 0 0.85rem 0;
}

.qc-action-card-fail {
    background: linear-gradient(135deg, rgba(244, 63, 94, 0.15) 0%, #131926 65%);
    border: 1.5px solid rgba(244, 63, 94, 0.45);
    border-radius: 14px;
    padding: 1.05rem 1.2rem;
    margin: 0.75rem 0 0.85rem 0;
}

[data-testid="stStatusWidget"] {
    background-color: #131926 !important;
    border: 1px solid rgba(124, 107, 255, 0.35) !important;
    border-radius: 14px !important;
}

[data-testid="stStatusWidget"] summary,
[data-testid="stStatusWidget"] p {
    color: #E2E8F0 !important;
}

/* Translucent Dark-Mode Status Pills & Badges */
.pill {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.24rem 0.68rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    border: 1px solid transparent;
    white-space: nowrap;
}

.pill-brand { background: rgba(124, 107, 255, 0.16); color: #C4B5FD; border-color: rgba(124, 107, 255, 0.36); }
.pill-blue { background: rgba(34, 211, 238, 0.14); color: #67E8F9; border-color: rgba(34, 211, 238, 0.32); }
.pill-pass { background: rgba(16, 185, 129, 0.16); color: #6EE7B7; border-color: rgba(16, 185, 129, 0.36); }
.pill-warning, .pill-warn { background: rgba(245, 158, 11, 0.16); color: #FCD34D; border-color: rgba(245, 158, 11, 0.36); }
.pill-fail { background: rgba(244, 63, 94, 0.16); color: #FDA4AF; border-color: rgba(244, 63, 94, 0.36); }
.pill-neutral { background: rgba(148, 163, 184, 0.14); color: #CBD5E1; border-color: rgba(148, 163, 184, 0.25); }

/* Bold, High-Contrast Form Labels & Controls */
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
.stTextInput label,
.stTextArea label,
.stSelectbox label,
.stMultiSelect label,
.stNumberInput label,
.stRadio > label {
    color: #E2E8F0 !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    letter-spacing: 0.01em;
    margin-bottom: 0.32rem !important;
}

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background-color: #1A2234 !important;
    color: #F8FAFC !important;
    border: 1.5px solid #334155 !important;
    border-radius: 10px !important;
    padding: 0.58rem 0.8rem !important;
    font-size: 0.94rem !important;
    font-weight: 500 !important;
    caret-color: #7C6BFF !important;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #64748B !important;
    opacity: 1 !important;
}

.stTextInput input:focus,
.stTextArea textarea:focus,
.stNumberInput input:focus {
    border-color: #7C6BFF !important;
    box-shadow: 0 0 0 3px rgba(124, 107, 255, 0.28) !important;
    background-color: #1E283D !important;
}

/* Selectbox & MultiSelect Dark Surface */
.stSelectbox div[data-baseweb="select"] > div,
.stMultiSelect div[data-baseweb="select"] > div {
    background-color: #1A2234 !important;
    border: 1.5px solid #334155 !important;
    border-radius: 10px !important;
    color: #F8FAFC !important;
    min-height: 42px !important;
}

.stSelectbox div[data-baseweb="select"] > div:focus-within,
.stMultiSelect div[data-baseweb="select"] > div:focus-within {
    border-color: #7C6BFF !important;
    box-shadow: 0 0 0 3px rgba(124, 107, 255, 0.28) !important;
}

.stSelectbox div[data-baseweb="select"] span,
.stSelectbox div[data-baseweb="select"] input,
.stMultiSelect div[data-baseweb="select"] span {
    color: #F8FAFC !important;
    font-weight: 500 !important;
}

div[data-baseweb="popover"],
ul[role="listbox"] {
    background-color: #131926 !important;
    border: 1px solid #334155 !important;
    border-radius: 10px !important;
    color: #F8FAFC !important;
}

ul[role="listbox"] li[role="option"] {
    color: #E2E8F0 !important;
    background-color: transparent !important;
}

ul[role="listbox"] li[role="option"]:hover,
ul[role="listbox"] li[aria-selected="true"] {
    background-color: rgba(124, 107, 255, 0.22) !important;
    color: #FFFFFF !important;
}

/* Radio & Checkbox Readability */
.stRadio div[role="radiogroup"] {
    gap: 0.55rem;
}

.stRadio div[role="radiogroup"] label {
    background: #1A2234 !important;
    border: 1.5px solid #334155 !important;
    border-radius: 10px !important;
    padding: 0.42rem 0.85rem !important;
    color: #E2E8F0 !important;
    font-weight: 500 !important;
    transition: border-color 0.15s ease, background 0.15s ease;
}

.stRadio div[role="radiogroup"] label:has(input:checked) {
    background: rgba(124, 107, 255, 0.2) !important;
    border-color: #7C6BFF !important;
    color: #FFFFFF !important;
}

.stCheckbox label span {
    color: #E2E8F0 !important;
    font-weight: 500 !important;
}

/* Primary & Secondary Workspace Action Buttons */
.stApp .stButton > button[kind="primary"],
.stApp .stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6558F5 0%, #8B5CF6 100%) !important;
    border: 1px solid rgba(167, 139, 250, 0.4) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    border-radius: 10px !important;
    padding: 0.55rem 1.15rem !important;
    box-shadow: 0 4px 14px rgba(101, 88, 245, 0.35) !important;
    transition: all 0.16s ease !important;
}

.stApp .stButton > button[kind="primary"]:hover,
.stApp .stFormSubmitButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #5648EB 0%, #7C3AED 100%) !important;
    box-shadow: 0 6px 20px rgba(124, 107, 255, 0.45) !important;
    transform: translateY(-1px);
}

.stApp .stButton > button[kind="secondary"],
.stApp .stFormSubmitButton > button[kind="secondary"] {
    background: #1A2234 !important;
    border: 1.5px solid #334155 !important;
    color: #E2E8F0 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.15s ease !important;
}

.stApp .stButton > button[kind="secondary"]:hover,
.stApp .stFormSubmitButton > button[kind="secondary"]:hover {
    background: #222C42 !important;
    border-color: #7C6BFF !important;
    color: #FFFFFF !important;
}

/* Elevated Bordered Containers, Expanders, Tabs, Metrics, Code */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #131926 !important;
    border: 1px solid rgba(148, 163, 184, 0.14) !important;
    border-radius: 14px !important;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.22);
}

[data-testid="stExpander"] {
    background-color: #131926 !important;
    border: 1px solid rgba(148, 163, 184, 0.14) !important;
    border-radius: 14px !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: #E2E8F0 !important;
    font-weight: 600 !important;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 0.35rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
}

.stTabs button[data-baseweb="tab"] {
    color: #94A3B8 !important;
    font-weight: 600 !important;
    border-radius: 8px 8px 0 0;
    padding: 0.55rem 0.95rem;
}

.stTabs button[data-baseweb="tab"][aria-selected="true"] {
    color: #F8FAFC !important;
    background: rgba(124, 107, 255, 0.12) !important;
}

[data-testid="stMetric"] {
    background: #131926;
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 12px;
    padding: 0.75rem 0.9rem;
}

[data-testid="stMetricLabel"] p {
    color: #94A3B8 !important;
    font-size: 0.8rem !important;
}

[data-testid="stMetricValue"] {
    color: #F8FAFC !important;
}

[data-testid="stCodeBlock"] pre {
    background-color: #0D121E !important;
    border: 1px solid rgba(148, 163, 184, 0.16) !important;
    border-radius: 10px !important;
    color: #E2E8F0 !important;
}

[data-testid="stCaptionContainer"] p {
    color: #94A3B8 !important;
}
</style>
"""


def inject_custom_css() -> None:
    """Inject the AI Marketing Studio dark-slate SaaS design system CSS."""
    compact = "\n".join(line.strip() for line in DESIGN_SYSTEM_CSS.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)
