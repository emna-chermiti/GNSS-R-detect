"""Light instrument-workbench theme for the Streamlit dashboard.

The page is a pale graph-paper canvas with white rounded panels, a top
navigation bar (brand, tabs, health pill, events, settings) and a floating
playback bar at the bottom. Every existing ``gnssr-*`` class keeps its name, so
all five tabs share the same look.
"""

from __future__ import annotations

import streamlit as st

THEME_CSS = """
@import url("https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap");
:root {
  --bg: #eef1f5;
  --grid-line: #d5dbe3;
  --panel: #ffffff;
  --panel-hi: #f6f8fa;
  --border: rgba(23, 32, 51, 0.09);
  --border-hi: rgba(23, 32, 51, 0.18);
  --text: #172033;
  --dim: #475467;
  --muted: #667085;   /* 4.8:1 on white (WCAG AA) */
  color-scheme: light;
  --brand: #5b4bdb;   /* violet: identity only, never a data or status colour */
  --brand-ink: #4a3bc4;
  --brand-tint: #f4f2fe;
  --brand-line: #e4e0fb;
  --brand-outline: #c8c0f4; /* thin violet border on boxes */
  --surface: #ffffff;   /* controls, chips, selected tab */
  --chip-bg: #e5e7eb;
  --track: #e4e7ec;     /* empty meter and pill tracks */
  --soft: rgba(23, 32, 51, 0.06);
  --nav-bg: rgba(255, 255, 255, 0.78);
  --tab-hover: rgba(255, 255, 255, 0.55);
  --ok-text: #1f6f31;
  --warn-text: #b23c0c;
  --scroll: #cfd4da;
  --console: #172033; /* playback transport */
  --console-hi: #24304a;
  --console-text: #e6ebf3;
  --console-dim: #9aa6ba;
  --direct: #3d6f91;  /* direct channel: steel blue */
  --reflected: #b8892d; /* reflected channel: muted gold, never used for status */
  --reflected-text: #8a6516;
  --blue: #3d6f91;
  --cyan: #3d6f91;
  --violet: #8a6516;
  --green: #2f9e44;
  --amber: #d9480f;   /* warning status: orange, distinct from reflected gold */
  --red: #c92a2a;
  --ink: #172033;     /* selected controls */
  --selection: #172033;
  --shadow: 0 1px 2px rgba(23, 32, 51, 0.04), 0 4px 14px -6px rgba(23, 32, 51, 0.08);
  --shadow-lg: 0 18px 40px -12px rgba(23, 32, 51, 0.35), 0 4px 10px -4px rgba(23, 32, 51, 0.18);
  --sans: "IBM Plex Sans", "Segoe UI Variable Text", "Segoe UI", Roboto, Arial, sans-serif;
  --mono: "IBM Plex Mono", "Cascadia Mono", "Consolas", monospace;
  --nav-h: 76px;
  --r-panel: 18px;
  --r-tile: 12px;
  --r-control: 10px;
}

/* ── Canvas ─────────────────────────────────────────────────────────────── */
html, body, .stApp {
  background-color: var(--bg);
  background-image: radial-gradient(var(--grid-line) 1px, transparent 1.2px);
  background-size: 22px 22px;
  color: var(--text);
  font-family: var(--sans);
  -webkit-font-smoothing: antialiased;
}
.stApp p, .stApp span, .stApp div, .stApp button, .stApp input { font-family: var(--sans); }
.stApp [data-testid="stIconMaterial"], .stApp .material-symbols-rounded { font-family: "Material Symbols Rounded" !important; }
:focus-visible { outline: 2px solid #3d6f91 !important; outline-offset: 2px; }
[data-testid="stAppViewContainer"], [data-testid="stMain"], .main { background: transparent; }
header[data-testid="stHeader"] { display: none; }
#MainMenu, footer, [data-testid="stDecoration"] { visibility: hidden; }
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"] { display: none !important; }
.block-container {
  max-width: 1640px;
  padding: calc(var(--nav-h) + 16px) 20px 130px;
}

/* ── Top navigation ─────────────────────────────────────────────────────── */
.st-key-navbar {
  position: fixed;
  top: 0; left: 0; right: 0;
  height: var(--nav-h);
  z-index: 990;
  padding: 0 16px;
  background: var(--nav-bg);
  border-bottom: 1px solid var(--border);
  backdrop-filter: saturate(1.6) blur(14px);
  -webkit-backdrop-filter: saturate(1.6) blur(14px);
  justify-content: center;
}
.st-key-navbar [data-testid="stHorizontalBlock"] { align-items: center; gap: 10px; flex-wrap: nowrap; }
.gnssr-nav-brand {
  display: flex; align-items: center; gap: 14px;
  height: var(--nav-h);
  white-space: nowrap;
}
.gnssr-logo { width: 52px; height: 52px; display: block; flex-shrink: 0; border-radius: 15px;
  box-shadow: 0 6px 16px -6px rgba(70, 50, 196, 0.55); }
.gnssr-logo .tile { fill: var(--brand); }
.gnssr-logo .ray { fill: none; stroke: #fff; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.gnssr-logo .ray.direct { stroke-dasharray: 1.5 3; opacity: 0.75; }
.gnssr-logo .surface { fill: none; stroke: #c9c2f7; stroke-width: 1.8; stroke-linecap: round; }
.gnssr-logo .sat rect { fill: #fff; }
.gnssr-logo .sat path { stroke: #fff; stroke-width: 1.8; stroke-linecap: round; }
.gnssr-logo .rx { fill: #fff; }
.gnssr-nav-right { display: flex; align-items: center; justify-content: flex-end; gap: 10px; }
.gnssr-health-pill {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 6px 14px 6px 12px;
  border: 1px solid rgba(47, 158, 68, 0.25);
  border-radius: 999px;
  background: rgba(47, 158, 68, 0.08);
  color: var(--ok-text);
  font-size: 14px;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.gnssr-health-pill .dot { position: relative; width: 8px; height: 8px; border-radius: 50%; background: var(--green); }
.gnssr-health-pill.warn { border-color: rgba(217, 72, 15, 0.3); background: rgba(217, 72, 15, 0.08); color: var(--warn-text); }
.gnssr-health-pill.warn .dot { background: var(--amber); }
.gnssr-health-pill.fault { border-color: rgba(201, 42, 42, 0.3); background: rgba(201, 42, 42, 0.08); color: var(--red); }
.gnssr-health-pill.fault .dot { background: var(--red); }
/* Only a problem pulses: motion is reserved for drawing attention. */
.gnssr-health-pill.warn .dot::after, .gnssr-health-pill.fault .dot::after {
  content: ""; position: absolute; inset: 0; border-radius: 50%;
  background: inherit; animation: gnssr-pulse 1.8s ease-out infinite;
}
@keyframes gnssr-pulse { from { transform: scale(1); opacity: 0.7; } to { transform: scale(3.2); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .gnssr-health-pill .dot::after { animation: none; } }
.gnssr-sim-badge {
  padding: 4px 9px;
  border-radius: 999px;
  background: var(--soft);
  color: var(--dim);
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
}
.st-key-navbar div[data-testid="stPopover"] button {
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--dim) !important;
  font-size: 14px;
  text-transform: none;
  letter-spacing: 0;
  min-height: 34px;
}
.st-key-theme_toggle button {
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--dim) !important;
  min-height: 34px;
  padding: 4px 8px !important;
}
.st-key-theme_toggle button span[role="img"] { font-size: 21px !important; }
.st-key-theme_toggle button:hover { color: var(--text) !important; background: var(--panel-hi) !important; }
.st-key-navbar div[data-testid="stPopover"] button:hover { color: var(--text) !important; background: var(--panel-hi) !important; }

/* Tabs live inside the nav bar: a centred segmented track. */
.stTabs [role="tablist"] {
  position: fixed;
  top: calc((var(--nav-h) - 52px) / 2);
  left: 50%;
  transform: translateX(-50%);
  width: max-content;
  max-width: calc(100vw - 720px);
  height: 52px;
  z-index: 995;
  gap: 4px;
  background: var(--soft);
  border: none;
  border-radius: 15px;
  padding: 5px;
  margin: 0;
  overflow-x: auto;
  scrollbar-width: none;
  align-items: stretch;
}
.stTabs [data-testid="stTab"] {
  height: 42px;
  background: transparent;
  border: none;
  border-radius: 11px;
  padding: 0 22px;
  color: var(--dim);
  font-family: var(--sans);
  font-size: 17px;
  font-weight: 500;
  white-space: nowrap;
  transition: background 0.15s, color 0.15s;
}
.stTabs [data-testid="stTab"] p { font-size: 17px; font-weight: 500; }
.stTabs [data-testid="stTab"]:hover { color: var(--text); background: var(--tab-hover); }
.stTabs [aria-selected="true"], .stTabs [aria-selected="true"] p {
  color: var(--brand-ink) !important;
  background: var(--surface) !important;
  box-shadow: 0 1px 2px rgba(23, 32, 51, 0.08), 0 2px 8px -2px rgba(23, 32, 51, 0.12);
}
.stTabs .react-aria-SelectionIndicator, .stTabs [data-baseweb="tab-border"] { display: none; }

/* ── Floating playback bar ──────────────────────────────────────────────── */
.st-key-playbar {
  position: fixed;
  left: 50%;
  bottom: 14px;
  transform: translateX(-50%);
  width: min(980px, calc(100vw - 32px));
  z-index: 990;
  padding: 10px 18px 12px;
  background: rgba(23, 32, 51, 0.94);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 20px;
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  color: var(--console-text);
}
.st-key-playbar [data-testid="stHorizontalBlock"] { align-items: end; gap: 10px; flex-wrap: nowrap; }
.st-key-playbar .stButton > button {
  border-radius: var(--r-control);
  min-height: 38px;
  font-size: 15px;
  padding: 4px 10px;
  white-space: nowrap;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: var(--console-text);
  box-shadow: none;
}
.st-key-playbar .stButton > button:hover { background: var(--console-hi); border-color: rgba(255, 255, 255, 0.3); color: #fff; }
.st-key-playbar .stButton > button[kind="primary"] { background: #fff; border-color: #fff; color: var(--console); }
.st-key-playbar .stButton > button[kind="primary"]:hover { background: #e6ebf3; color: var(--console); }
.st-key-playbar .stButton > button p { font-size: 15px; color: inherit; }
.st-key-playbar .stButton > button:disabled { opacity: 0.4; }
.st-key-playbar div[data-testid="stSlider"] { padding: 0 6px; }
.st-key-playbar div[data-testid="stSlider"] [role="slider"] {
  background: #fff !important; border: none !important;
  box-shadow: 0 0 0 4px rgba(255, 255, 255, 0.16) !important;
}
.st-key-playbar div[data-testid="stSlider"] [data-baseweb="slider"] > div > div:first-child { background: rgba(255, 255, 255, 0.18) !important; }
.gnssr-play-label {
  color: var(--console-dim);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  text-align: center;
  margin-bottom: -6px;
  white-space: nowrap;
}
.gnssr-play-label.left { text-align: left; }
.st-key-playbar [data-testid="stWidgetLabel"] p {
  color: var(--console-dim) !important;
  font-size: 13px !important;
  font-weight: 400 !important;
  letter-spacing: 0 !important;
  text-transform: none !important;
}
.st-key-playbar button[data-variant="segmented_control"] {
  min-height: 34px; font-size: 13px;
  background: transparent; border-color: rgba(255, 255, 255, 0.16); color: var(--console-text);
}
.st-key-playbar button[data-variant="segmented_control"] p { color: var(--console-text); }
.st-key-playbar button[data-variant="segmented_control"] { padding: 4px 11px; min-width: 0; }
.st-key-playbar button[data-variant="segmented_control"][aria-checked="true"],
.st-key-playbar button[data-variant="segmented_control"][kind="segmented_controlActive"] {
  background: #fff !important; border-color: #fff !important; color: var(--console) !important;
}
.st-key-playbar button[data-variant="segmented_control"][aria-checked="true"] p,
.st-key-playbar button[data-variant="segmented_control"][kind="segmented_controlActive"] p { color: var(--console) !important; }
.st-key-playbar [data-testid="stSelectbox"] [role="group"] {
  background: var(--console-hi) !important;
  border-color: rgba(255, 255, 255, 0.16) !important;
  color: var(--console-text) !important;
}
.st-key-playbar [data-testid="stSelectbox"] input { color: var(--console-text) !important; -webkit-text-fill-color: var(--console-text); }
.st-key-playbar [data-testid="stSelectbox"] svg { fill: var(--console-dim); color: var(--console-dim); }

/* ── Tooltip system ─────────────────────────────────────────────────────── */
.gnssr-tooltip {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  margin-left: 4px;
  border: 1px solid var(--border-hi);
  border-radius: 50%;
  background: var(--surface);
  color: var(--muted);
  font-family: var(--sans);
  font-size: 11px;
  font-weight: 600;
  line-height: 1;
  cursor: help;
  flex-shrink: 0;
  vertical-align: 1px;
  text-transform: none;
}
.gnssr-tooltip:hover,
.gnssr-tooltip:focus-visible {
  border-color: var(--text);
  color: var(--text);
  outline: none;
}
.gnssr-tooltip::after {
  content: attr(data-tip);
  position: absolute;
  bottom: calc(100% + 7px);
  left: -6px;
  width: max-content;
  max-width: 260px;
  padding: 8px 10px;
  border-radius: 8px;
  background: #1f2328;
  color: #f9fafb;
  font-family: var(--sans);
  font-size: 12px;
  font-weight: 400;
  line-height: 1.45;
  text-align: left;
  text-transform: none;
  letter-spacing: 0;
  white-space: normal;
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.12s, visibility 0.12s;
  z-index: 9999;
  box-shadow: var(--shadow-lg);
  pointer-events: none;
}
.gnssr-tooltip::before {
  content: "";
  position: absolute;
  bottom: calc(100% + 2px);
  left: 2px;
  border: 5px solid transparent;
  border-top-color: #1f2328;
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.12s, visibility 0.12s;
  z-index: 9999;
  pointer-events: none;
}
.gnssr-tooltip:hover::after,
.gnssr-tooltip:hover::before,
.gnssr-tooltip:focus-visible::after,
.gnssr-tooltip:focus-visible::before { opacity: 1; visibility: visible; }
.gnssr-kpi:last-child .gnssr-tooltip::after,
.gnssr-table th:last-child .gnssr-tooltip::after,
.gnssr-table td:last-child .gnssr-tooltip::after,
.gnssr-panel-head .meta .gnssr-tooltip::after,
.gnssr-metric .gnssr-tooltip::after { left: auto; right: -6px; }
.gnssr-kpi:last-child .gnssr-tooltip::before,
.gnssr-table th:last-child .gnssr-tooltip::before,
.gnssr-table td:last-child .gnssr-tooltip::before,
.gnssr-panel-head .meta .gnssr-tooltip::before,
.gnssr-metric .gnssr-tooltip::before { left: auto; right: 2px; }
.gnssr-rf-node .gnssr-tooltip { width: 14px; height: 14px; margin-left: 2px; }
.gnssr-table-wrap.scroll .gnssr-tooltip::after { top: calc(100% + 7px); bottom: auto; }
.gnssr-table-wrap.scroll .gnssr-tooltip::before {
  top: calc(100% + 2px); bottom: auto;
  border-top-color: transparent; border-bottom-color: #1f2328;
}

/* ── Chips ──────────────────────────────────────────────────────────────── */
.gnssr-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--surface);
  color: var(--dim);
  font-family: var(--sans);
  font-size: 12px;
  white-space: nowrap;
}
.gnssr-chip .led { width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.gnssr-chip.ok { color: var(--green); border-color: rgba(47, 158, 68, 0.35); background: rgba(47, 158, 68, 0.06); }
.gnssr-chip.warn { color: var(--amber); border-color: rgba(217, 72, 15, 0.35); background: rgba(217, 72, 15, 0.06); }
.gnssr-chip.fault { color: var(--red); border-color: rgba(201, 42, 42, 0.35); background: rgba(201, 42, 42, 0.06); }
.gnssr-chip.neutral { color: var(--dim); }
.gnssr-chip.cyan, .gnssr-chip.blue { color: var(--direct); border-color: rgba(61, 111, 145, 0.3); background: rgba(61, 111, 145, 0.06); }
.gnssr-chip.selection { color: var(--text); border-color: var(--text); }

/* Scenario status strip */
.gnssr-scenario-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding: 9px 12px;
  margin: 0 0 12px;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 10px;
  box-shadow: var(--shadow);
}
.gnssr-scenario-bar .label { color: var(--muted); font-size: 12px; font-weight: 500; }
.gnssr-scenario-bar .scenario { color: var(--text); font-size: 13px; font-weight: 600; }
.gnssr-scenario-bar .desc { color: var(--dim); font-size: 13px; }
.gnssr-scenario-bar .chips { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; margin-left: auto; }

/* ── Panels ─────────────────────────────────────────────────────────────── */
.stMain [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:not([class*="st-key-"]):not(:has(.gnssr-tab-subtitle)):has(.gnssr-panel-head) {
  background: var(--panel);
  border: 1px solid var(--brand-outline) !important;
  border-radius: var(--r-panel) !important;
  box-shadow: var(--shadow);
  padding: 14px 18px 16px !important;
  overflow: visible;
}
.stMain [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:not([class*="st-key-"]):not(:has(.gnssr-tab-subtitle)):has(.gnssr-panel-head) > :first-child [data-testid="stHorizontalBlock"] { align-items: center; }
/* Panels side by side share one height. */
.stMain .stTabs [data-testid="stHorizontalBlock"] { align-items: stretch; gap: 16px; }
.stMain .stTabs [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { height: 100%; }
.stMain .stTabs [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:only-child { flex: 1 1 auto; }
.stMain .stTabs [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:only-child > [data-testid="stVerticalBlock"] { height: 100%; }
.stMain .stTabs [data-testid="stVerticalBlock"] { gap: 16px; }
.gnssr-panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding-bottom: 8px;
  margin-bottom: 4px;
}
.gnssr-panel-head .title::before {
  content: "";
  display: inline-block;
  width: 4px;
  height: 18px;
  margin-right: 10px;
  border-radius: 2px;
  background: var(--brand);
  vertical-align: -3px;
}
.gnssr-panel-head .title {
  color: var(--text);
  font-size: 17px;
  font-weight: 600;
  letter-spacing: -0.01em;
}
.gnssr-panel-head .meta {
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--brand-line);
  color: var(--dim);
  font-size: 12px;
  font-weight: 500;
  text-transform: lowercase;
  text-align: right;
  white-space: nowrap;
}
.gnssr-panel-head .meta::first-letter { text-transform: uppercase; }
.gnssr-panel-head .meta:empty { display: none; }

/* Dense metric strip (all tabs) */
.gnssr-kpis {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(128px, 1fr));
  gap: 12px;
  margin: 2px 0 4px;
}
.gnssr-kpi {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 12px 14px;
  background: var(--panel);
  border: 1px solid var(--brand-outline);
  border-radius: var(--r-tile);
  box-shadow: var(--shadow);
  min-width: 0;
}
.gnssr-kpi .label { color: var(--muted); font-size: 13px; white-space: nowrap; }
.gnssr-kpi .value {
  color: var(--text);
  font-size: 22px;
  font-weight: 600;
  letter-spacing: -0.015em;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.gnssr-kpi .value.cyan { color: var(--direct); }
.gnssr-kpi .value.blue { color: var(--text); }
.gnssr-kpi .value.reflected { color: var(--reflected-text); }
.gnssr-kpi .value.ok { color: var(--green); }
.gnssr-kpi .value.warn { color: var(--amber); }
.gnssr-kpi .value.fault { color: var(--red); }

/* ── Signal hero: flow diagram, history chart, metric strip ─────────────── */
.gnssr-flow { max-width: 400px; margin: 0 auto; }
.gnssr-flow svg { width: 100%; height: auto; display: block; }
.gnssr-flow .node rect { fill: var(--panel-hi); stroke: rgba(23, 32, 51, 0.14); stroke-width: 1; }
.gnssr-flow .node text { fill: var(--text); font-family: var(--sans); font-size: 13.5px; font-weight: 500; }
.gnssr-flow .node text + text { font-weight: 400; fill: var(--dim); font-variant-numeric: tabular-nums; }
.gnssr-flow .edge { stroke: var(--dim); stroke-width: 1.3; fill: none; }
.gnssr-flow .edge-label { fill: var(--text); font-family: var(--sans); font-size: 15px; }
.gnssr-flow .edge-dot { fill: var(--muted); }
.gnssr-flow .arrow-head { fill: var(--dim); }
.gnssr-flow .combiner { fill: var(--surface); stroke: var(--dim); stroke-width: 1.3; }
.gnssr-flow .antenna { stroke: var(--text); stroke-width: 1.5; fill: none; }
.gnssr-flow .glyph { stroke: var(--dim); stroke-width: 1.2; fill: none; }
.gnssr-flow .status.ok { fill: var(--green); }
.gnssr-flow .status.warn { fill: var(--amber); }
.gnssr-flow .status.fault { fill: var(--red); }
.gnssr-flow .status.direct { fill: var(--direct); }
.gnssr-flow .status.reflected { fill: var(--reflected); }
.gnssr-flow .caption { fill: var(--muted); font-family: var(--sans); font-size: 12px; }

.gnssr-metrics { display: flex; flex-direction: column; }
.gnssr-metric { padding: 12px 2px 14px; border-bottom: 1px solid var(--border); }
.gnssr-metric:last-child { border-bottom: none; }
.gnssr-metric .label { color: var(--text); font-size: 17px; }
.gnssr-metric .value {
  margin-top: 4px;
  color: var(--text);
  font-size: 38px;
  font-weight: 500;
  line-height: 1.05;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}
.gnssr-metric .value .unit { font-size: 18px; font-weight: 400; margin-left: 4px; letter-spacing: 0; }
.gnssr-metric .value.ok { color: var(--text); }
.gnssr-metric .value.warn { color: var(--amber); }
.gnssr-metric .value.fault { color: var(--red); }
.gnssr-metric .sub { color: var(--dim); font-size: 15px; margin-top: 2px; }
.gnssr-meter {
  position: relative;
  height: 16px;
  margin-top: 10px;
  border-radius: 999px;
  background: var(--track);
  overflow: hidden;
}
.gnssr-meter .fill { height: 100%; background: var(--text); border-radius: 999px; transition: width 0.4s ease; }
.gnssr-meter.warn .fill { background: var(--amber); }
.gnssr-meter.fault .fill { background: var(--red); }
.gnssr-meter .txt { position: absolute; right: 5px; top: 1px; color: #fff; font-size: 10px; font-weight: 600; }
.gnssr-pills { display: flex; align-items: center; gap: 6px; margin-top: 10px; }
.gnssr-pills .pill { width: 22px; height: 9px; border-radius: 6px; background: var(--track); }
.gnssr-pills .pip { width: 9px; height: 9px; border-radius: 50%; background: var(--track); }
.gnssr-pills .on.ok { background: var(--green); }
.gnssr-pills .on.warn { background: var(--amber); }
.gnssr-pills .on.fault { background: var(--red); }
.gnssr-pills .on.neutral { background: #9aa3ad; }

/* ── Diagnostics ────────────────────────────────────────────────────────── */
.gnssr-diag { display: flex; flex-direction: column; gap: 4px; }
.gnssr-diag-row {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  background: var(--panel-hi);
  border: 1px solid var(--border);
  border-radius: 8px;
}
.gnssr-diag-row .name { color: var(--dim); font-size: 13px; }
.gnssr-diag-row .state {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  text-align: right;
}
.gnssr-diag-row .state .led { width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.gnssr-diag-row .state.ok { color: var(--green); }
.gnssr-diag-row .state.warn { color: var(--amber); }
.gnssr-diag-row .state.fault { color: var(--red); }
.gnssr-diag-row .state.neutral { color: var(--dim); }

/* ── Event and flag feeds ───────────────────────────────────────────────── */
.gnssr-events {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: 300px;
  overflow-y: auto;
  padding-right: 3px;
}
.gnssr-event {
  display: grid;
  grid-template-columns: 52px 8px 1fr;
  align-items: start;
  gap: 8px;
  padding: 7px 9px;
  border-left: 3px solid transparent;
  border-radius: 6px;
  background: var(--panel-hi);
  font-size: 13px;
}
.gnssr-events.flags .gnssr-event { grid-template-columns: 110px 8px 1fr; }
.gnssr-event.pinned { grid-template-columns: 100px 8px 1fr; }
.gnssr-event.pinned .t { color: var(--text); font-weight: 600; white-space: normal; line-height: 1.3; }
.gnssr-event .t { color: var(--muted); font-family: var(--mono); font-size: 12px; white-space: nowrap; }
.gnssr-event .led { width: 7px; height: 7px; margin-top: 5px; border-radius: 50%; background: var(--dim); }
.gnssr-event .msg { color: var(--dim); line-height: 1.4; }
.gnssr-event.info { border-left-color: var(--border-hi); }
.gnssr-event.info .led { background: #9aa3ad; }
.gnssr-event.warn { border-left-color: var(--amber); background: rgba(217, 72, 15, 0.05); }
.gnssr-event.warn .led { background: var(--amber); }
.gnssr-event.fault { border-left-color: var(--red); background: rgba(201, 42, 42, 0.05); }
.gnssr-event.fault .led { background: var(--red); }
.gnssr-event .msg strong { color: var(--text); font-weight: 600; }

/* ── Verdict banner ─────────────────────────────────────────────────────── */
.gnssr-verdict-banner {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 16px;
  border: 1px solid var(--border);
  border-left: 4px solid var(--border-hi);
  background: var(--panel);
  border-radius: 10px;
  box-shadow: var(--shadow);
  margin-bottom: 12px;
}
.gnssr-verdict-banner .label { color: var(--muted); font-size: 12px; font-weight: 500; }
.gnssr-verdict-banner .summary { color: var(--text); font-size: 16px; font-weight: 600; }
.gnssr-verdict-banner .detail { color: var(--dim); font-size: 13px; line-height: 1.45; }
.gnssr-verdict-banner.ok { border-left-color: var(--green); }
.gnssr-verdict-banner.ok .summary { color: var(--green); }
.gnssr-verdict-banner.warn { border-left-color: var(--amber); }
.gnssr-verdict-banner.warn .summary { color: var(--amber); }
.gnssr-verdict-banner.fault { border-left-color: var(--red); }
.gnssr-verdict-banner.fault .summary { color: var(--red); }

/* ── RF chain topology (Hardware tab) ───────────────────────────────────── */
.gnssr-rf { display: flex; flex-direction: column; gap: 10px; padding: 6px 1px 2px; }
.gnssr-rf-row { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.gnssr-rf-label {
  width: 84px;
  flex-shrink: 0;
  white-space: nowrap;
  color: var(--muted);
  font-size: 13px;
}
.gnssr-rf-node {
  padding: 6px 9px;
  border: 1px solid var(--border-hi);
  border-radius: 8px;
  background: var(--panel-hi);
  color: var(--text);
  font-size: 13px;
  min-width: 58px;
  text-align: center;
}
.gnssr-rf-node small { display: block; color: var(--muted); font-size: 11px; }
.gnssr-rf-node.active { border-color: var(--direct); color: var(--direct); background: rgba(61, 111, 145, 0.06); }
.gnssr-rf-node.reflected.active { border-color: var(--reflected); color: var(--reflected-text); background: rgba(184, 137, 45, 0.08); }
.gnssr-rf-node.off { opacity: 0.45; }
.gnssr-rf-arrow { color: var(--muted); font-size: 13px; }
.gnssr-rf-shared {
  margin-left: 90px;
  padding: 6px 10px;
  border: 1px dashed var(--border-hi);
  border-radius: 8px;
  color: var(--dim);
  font-size: 13px;
}

/* ── Formula, disclosure, footnotes ─────────────────────────────────────── */
.gnssr-formula {
  padding: 8px 10px;
  border: 1px solid var(--border);
  border-left: 3px solid var(--direct);
  border-radius: 6px;
  background: var(--panel-hi);
  color: var(--dim);
  font-family: var(--mono);
  font-size: 12px;
  line-height: 1.5;
  overflow-x: auto;
}
.gnssr-disclosure {
  padding: 8px 10px;
  border: 1px dashed var(--border-hi);
  border-radius: 8px;
  background: var(--panel-hi);
  color: var(--dim);
  font-size: 12px;
  line-height: 1.5;
}
.gnssr-disclosure .tag { color: var(--text); font-weight: 600; }
.gnssr-side-label { color: var(--muted); font-size: 12px; font-weight: 600; margin: 4px 0; }
.gnssr-side-status { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; margin: 4px 0 8px; }
.gnssr-footnote { color: var(--muted); font-size: 12px; line-height: 1.45; }

/* ── Controls ───────────────────────────────────────────────────────────── */
.stButton > button, .stDownloadButton > button {
  background: var(--surface);
  border: 1px solid var(--border-hi);
  color: var(--text);
  border-radius: 10px;
  font-family: var(--sans);
  font-size: 14px;
  font-weight: 500;
  min-height: 34px;
  padding: 4px 14px;
  box-shadow: var(--shadow);
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: var(--text);
  color: var(--text);
  background: var(--panel-hi);
}
.stButton > button[kind="primary"] {
  background: var(--chip-bg);
  border-color: var(--border-hi);
  color: var(--text);
}
.stButton > button[kind="primary"]:hover { background: #d9dce1; }
.stButton > button:disabled { opacity: 0.45; }
.stButton > button p, .stDownloadButton > button p { font-size: 14px; }

div[data-baseweb="select"] > div,
div[data-testid="stNumberInput"] input {
  background: var(--surface) !important;
  border-color: var(--border-hi) !important;
  color: var(--text) !important;
  border-radius: 10px !important;
  font-size: 14px !important;
}
div[data-baseweb="popover"] div[role="listbox"] { background: var(--surface) !important; border: 1px solid var(--border) !important; }
div[data-baseweb="popover"] li { color: var(--text) !important; font-size: 14px !important; }
div[data-baseweb="popover"] li:hover { background: var(--panel-hi) !important; }

[data-testid="stWidgetLabel"] p {
  color: var(--dim) !important;
  font-size: 13px !important;
  font-weight: 500 !important;
}
button[data-variant="segmented_control"] {
  background: var(--surface);
  border-color: var(--border-hi);
  color: var(--text);
  font-size: 13px;
  min-height: 32px;
}
button[data-variant="segmented_control"][aria-checked="true"],
button[data-variant="segmented_control"][kind="segmented_controlActive"] {
  background: var(--ink) !important;
  border-color: var(--ink) !important;
  color: #fff !important;
}
button[data-variant="segmented_control"][aria-checked="true"] p,
button[data-variant="segmented_control"][kind="segmented_controlActive"] p { color: #fff !important; }
div[data-testid="stPopover"] button {
  background: var(--surface);
  border: 1px solid var(--border-hi);
  color: var(--text);
  font-size: 14px;
  min-height: 34px;
  border-radius: 10px;
}
div[data-testid="stPopoverBody"] { border-radius: 12px; box-shadow: var(--shadow-lg); }
div[data-testid="stSlider"] [role="slider"] {
  background: var(--muted) !important;
  border: 2px solid var(--surface) !important;
  box-shadow: 0 0 0 1px var(--muted);
  width: 18px !important;
  height: 18px !important;
}
.st-key-playbar [data-testid="stSliderThumbValue"], .st-key-playbar [data-testid="stSliderTickBar"] { display: none; }

/* ── Tables ─────────────────────────────────────────────────────────────── */
.gnssr-table-wrap {
  margin: 2px 0 6px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--surface);
  overflow: visible;
}
.gnssr-table-wrap.scroll { overflow: auto; scrollbar-width: thin; }
.gnssr-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
.gnssr-table thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  padding: 7px 10px;
  background: var(--panel-hi);
  border-bottom: 1px solid var(--border);
  color: var(--dim);
  font-size: 12px;
  font-weight: 600;
  text-align: left;
  white-space: nowrap;
}
.gnssr-table tbody td {
  padding: 7px 10px;
  border-top: 1px solid var(--border);
  color: var(--text);
  font-family: var(--mono);
  font-size: 12px;
  text-align: left;
  white-space: nowrap;
}
.gnssr-table tbody td:first-child { color: var(--dim); font-family: var(--sans); font-size: 13px; }
.gnssr-table tbody tr:hover { background: var(--panel-hi); }

/* ── Glossary ───────────────────────────────────────────────────────────── */
.gnssr-glossary { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px 22px; padding: 4px 1px 2px; }
.gnssr-glossary-group { min-width: 0; }
.gnssr-glossary-heading {
  margin-bottom: 6px;
  padding-bottom: 5px;
  border-bottom: 1px solid var(--border);
  color: var(--text);
  font-size: 14px;
  font-weight: 600;
}
.gnssr-glossary dl { margin: 0; }
.gnssr-glossary-item { margin: 0 0 8px; }
.gnssr-glossary-item dt { color: var(--text); font-family: var(--mono); font-size: 12px; font-weight: 600; }
.gnssr-glossary-item dd { margin: 2px 0 0; color: var(--dim); font-size: 13px; line-height: 1.45; }

/* ── Misc Streamlit elements ────────────────────────────────────────────── */
.stDataFrame { border: 1px solid var(--border) !important; border-radius: 8px !important; }
.gnssr-tab-subtitle { color: var(--dim); font-size: 14px; line-height: 1.4; margin: 0 0 12px; }
.stCodeBlock, .stCodeBlock pre {
  background: var(--panel-hi) !important;
  border: 1px solid var(--border) !important;
  border-radius: 8px !important;
  color: var(--text) !important;
  font-family: var(--mono) !important;
  font-size: 12px !important;
  line-height: 1.5;
}
.stCaption, [data-testid="stCaptionContainer"] { color: var(--muted) !important; font-size: 12px !important; line-height: 1.45; }
.stAlert { border-radius: 10px; font-size: 13px; }
.stExpander { border: 1px solid var(--border) !important; border-radius: 10px !important; background: var(--surface) !important; }
.stExpander summary { color: var(--text) !important; font-size: 14px !important; }
hr, .stDivider { border-color: var(--border) !important; }

/* Plotly: no mode bar, and keep live charts visible while they redraw. */
.js-plotly-plot .plotly .modebar { display: none !important; }
[data-testid="stElementContainer"]:has(.stPlotlyChart)[data-stale="true"] {
  opacity: 1 !important;
  animation: none !important;
  transition: none !important;
}
.stPlotlyChart .js-plotly-plot,
.stPlotlyChart .js-plotly-plot .plot-container,
.stPlotlyChart .js-plotly-plot .svg-container { visibility: visible !important; }

::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--scroll); border-radius: 4px; }

@media (max-width: 1600px) { .gnssr-sim-badge { display: none; } }
@media (max-width: 1360px) {
  .stTabs [role="tablist"] { max-width: calc(100vw - 620px); }
  .stTabs [data-testid="stTab"] { padding: 0 16px; }
  .stTabs [data-testid="stTab"], .stTabs [data-testid="stTab"] p { font-size: 16px; }
  .gnssr-sim-badge { display: none; }
}
/* Below this the tabs drop to their own row under the nav bar. */
@media (max-width: 1180px) {
  .block-container { padding-top: calc(var(--nav-h) + 76px); }
  .stTabs [role="tablist"] {
    top: calc(var(--nav-h) + 8px);
    max-width: calc(100vw - 24px);
    background: var(--nav-bg);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    box-shadow: var(--shadow);
  }
}
@media (max-width: 980px) {
  .gnssr-glossary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  /* Stack column layouts so panels keep a readable width. */
  .block-container [data-testid="stHorizontalBlock"] { flex-wrap: wrap; }
  .block-container [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { min-width: min(100%, 420px); flex: 1 1 420px; }
  .st-key-navbar [data-testid="stHorizontalBlock"] { flex-wrap: nowrap; }
  .st-key-navbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { min-width: 0; flex: 1 1 auto; }
  .st-key-navbar div[data-testid="stPopover"] button p { font-size: 0 !important; }
  .st-key-navbar div[data-testid="stPopover"] button p span[role="img"] { font-size: 20px !important; }
  /* Playback bar on two rows: transport + frame, then window + scenario. */
  .block-container { padding-bottom: 190px; }
  .st-key-playbar [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; row-gap: 8px; }
  .st-key-playbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { min-width: 0 !important; }
  .st-key-playbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(-n+3) { flex: 0 0 auto !important; width: auto !important; }
  .st-key-playbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4) { flex: 1 1 220px !important; }
  .st-key-playbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(n+5) { flex: 1 1 40% !important; }
}
/* Phones and narrow panes: the playback bar sits in the page instead of floating over it. */
@media (max-width: 760px) {
  .block-container { padding: calc(var(--nav-h) + 76px) 12px 40px; }
  .stTabs [data-testid="stTab"] { padding: 0 12px; }
  .stTabs [data-testid="stTab"], .stTabs [data-testid="stTab"] p { font-size: 15px; }
  .gnssr-logo { width: 44px; height: 44px; }
  .st-key-navbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) { display: none; }
  .st-key-playbar {
    position: static; transform: none; width: auto;
    margin: 8px 0 12px;
  }
  .st-key-playbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(n+4) { flex-basis: 100% !important; }
  .gnssr-scenario-bar .desc { display: none; }
  .gnssr-rf-shared { margin-left: 0; }
  .gnssr-glossary { grid-template-columns: 1fr; }
}
@media (max-width: 520px) {
  .gnssr-health-pill { font-size: 12px; padding: 4px 10px; }
}
"""


# Dark mode swaps the colour tokens; every rule above reads them, so layout and
# component styles stay identical between modes. Channel and status colours are
# lifted so they keep their contrast on the dark panels.
DARK_CSS = """
:root {
  color-scheme: dark;
  --bg: #0e131d;
  --grid-line: #222a3a;
  --panel: #161c29;
  --panel-hi: #1c2333;
  --surface: #202839;
  --border: rgba(255, 255, 255, 0.08);
  --border-hi: rgba(255, 255, 255, 0.16);
  --text: #e7ebf3;
  --dim: #b1b9c9;
  --muted: #8d97ab;
  --direct: #74a9d1;
  --reflected: #d8a94c;
  --reflected-text: #e3b961;
  --blue: #74a9d1;
  --cyan: #74a9d1;
  --violet: #e3b961;
  --green: #4fc56d;
  --amber: #f2803f;
  --red: #f26060;
  --ink: #e7ebf3;
  --selection: #e7ebf3;
  --brand: #8d80f6;
  --brand-ink: #b9b0ff;
  --brand-tint: #221e44;
  --brand-line: #352f69;
  --brand-outline: #3b3478;
  --chip-bg: #2a3346;
  --track: #2a3346;
  --soft: rgba(255, 255, 255, 0.06);
  --nav-bg: rgba(14, 19, 29, 0.82);
  --tab-hover: rgba(255, 255, 255, 0.06);
  --ok-text: #6fd889;
  --warn-text: #ff9a5c;
  --scroll: #343e53;
  --console: #0a0e16;
  --console-hi: #1b2333;
  --shadow: 0 1px 2px rgba(0, 0, 0, 0.35), 0 6px 18px -8px rgba(0, 0, 0, 0.6);
  --shadow-lg: 0 18px 40px -12px rgba(0, 0, 0, 0.75), 0 4px 10px -4px rgba(0, 0, 0, 0.5);
}
/* Streamlit widgets read their colours from the light config theme. */
.stApp input, .stApp textarea { color: var(--text) !important; -webkit-text-fill-color: var(--text); }
[data-testid="stSelectbox"] [role="group"], [data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] button {
  background: var(--surface) !important; border-color: var(--border-hi) !important; color: var(--text) !important;
}
[data-testid="stPopoverBody"], [role="listbox"], [role="dialog"] {
  background: var(--panel) !important; color: var(--text) !important; border-color: var(--border) !important;
}
[role="option"] { color: var(--text) !important; }
[role="option"]:hover, [role="option"][data-focused="true"] { background: var(--panel-hi) !important; }
.stMarkdown, .stMarkdown p, [data-testid="stMarkdownContainer"] { color: var(--text); }
.stButton > button[kind="primary"] { color: var(--text); }
button[data-variant="segmented_control"][aria-checked="true"],
button[data-variant="segmented_control"][aria-checked="true"] p { color: #0e131d !important; }
/* Playback bar flips to a white control strip on the dark page. */
.st-key-playbar {
  background: rgba(255, 255, 255, 0.97);
  border-color: rgba(255, 255, 255, 0.7);
  color: #172033;
  box-shadow: 0 18px 40px -12px rgba(0, 0, 0, 0.8), 0 0 0 1px rgba(255, 255, 255, 0.1);
}
.st-key-playbar .gnssr-play-label,
.st-key-playbar [data-testid="stWidgetLabel"] p { color: #475467 !important; }
.st-key-playbar .stButton > button {
  background: #fff; border-color: rgba(23, 32, 51, 0.18); color: #172033;
}
.st-key-playbar .stButton > button p { color: #172033; }
.st-key-playbar .stButton > button:hover { background: #f1f3f7; border-color: rgba(23, 32, 51, 0.35); color: #172033; }
.st-key-playbar .stButton > button[kind="primary"],
.st-key-playbar .stButton > button[kind="primary"]:hover { background: #172033; border-color: #172033; color: #fff; }
.st-key-playbar .stButton > button[kind="primary"] p { color: #fff; }
.st-key-playbar div[data-testid="stSlider"] [role="slider"] {
  background: #172033 !important; box-shadow: 0 0 0 4px rgba(23, 32, 51, 0.14) !important;
}
.st-key-playbar div[data-testid="stSlider"] [data-baseweb="slider"] > div > div:first-child { background: rgba(23, 32, 51, 0.15) !important; }
.st-key-playbar button[data-variant="segmented_control"] {
  background: #fff; border-color: rgba(23, 32, 51, 0.18); color: #172033;
}
.st-key-playbar button[data-variant="segmented_control"] p { color: #172033; }
.st-key-playbar button[data-variant="segmented_control"][aria-checked="true"] {
  background: #172033 !important; border-color: #172033 !important;
}
.st-key-playbar button[data-variant="segmented_control"][aria-checked="true"] p { color: #fff !important; }
.st-key-playbar [data-testid="stSelectbox"] [role="group"] {
  background: #fff !important; border-color: rgba(23, 32, 51, 0.18) !important;
}
.stApp .st-key-playbar [data-testid="stSelectbox"] input { color: #172033 !important; -webkit-text-fill-color: #172033; }
.st-key-playbar [data-testid="stSelectbox"] svg { fill: #667085; color: #667085; }
.gnssr-tooltip::after { background: #e7ebf3; color: #111827; }
.gnssr-tooltip::before { border-top-color: #e7ebf3; }
.gnssr-table-wrap.scroll .gnssr-tooltip::before { border-top-color: transparent; border-bottom-color: #e7ebf3; }
.gnssr-meter .txt { color: #0e131d; }
.stAlert { background: var(--panel-hi) !important; color: var(--text) !important; }
"""


def inject_theme(dark: bool = False) -> None:
    """Inject the shared workbench theme, with the dark tokens when asked."""
    css = THEME_CSS + (DARK_CSS if dark else "")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
