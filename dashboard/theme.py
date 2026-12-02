"""Dark aerospace monitoring theme for the Streamlit dashboard."""

from __future__ import annotations

import streamlit as st

THEME_CSS = """
:root {
  --bg: #040910;
  --panel: #09131e;
  --panel-hi: #0e1a2c;
  --border: #1a2a3e;
  --border-hi: #263b55;
  --text: #e8f0fa;
  --dim: #94a3b8;
  --muted: #6b7c96;
  --cyan: #22d3ee;
  --blue: #60a5fa;
  --green: #34d399;
  --amber: #fbbf24;
  --red: #f87171;
  --selection: #22d3ee;
  --sans: "Inter", "Segoe UI", Roboto, Arial, sans-serif;
  --mono: "JetBrains Mono", "Cascadia Mono", "Consolas", monospace;
}

/* Tooltip system */
.gnssr-tooltip {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 12px;
  height: 12px;
  margin-left: 3px;
  border: 1px solid var(--border-hi);
  border-radius: 50%;
  background: var(--panel-hi);
  color: var(--dim);
  font-family: var(--sans);
  font-size: 7px;
  font-weight: 700;
  line-height: 1;
  cursor: help;
  flex-shrink: 0;
  vertical-align: 1px;
}
.gnssr-tooltip:hover,
.gnssr-tooltip:focus-visible {
  border-color: var(--cyan);
  color: var(--cyan);
  background: rgba(34, 211, 238, 0.12);
  outline: none;
}
.gnssr-tooltip::after {
  content: attr(data-tip);
  position: absolute;
  bottom: calc(100% + 7px);
  left: -6px;
  width: max-content;
  max-width: 250px;
  padding: 7px 9px;
  border: 1px solid var(--border-hi);
  border-radius: 4px;
  background: #0b1725;
  color: var(--text);
  font-family: var(--sans);
  font-size: 10px;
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
  box-shadow: 0 6px 18px rgba(0,0,0,0.55);
  pointer-events: none;
}
.gnssr-tooltip::before {
  content: "";
  position: absolute;
  bottom: calc(100% + 2px);
  left: 0;
  border: 5px solid transparent;
  border-top-color: var(--border-hi);
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.12s, visibility 0.12s;
  z-index: 9999;
  pointer-events: none;
}
.gnssr-tooltip:hover::after,
.gnssr-tooltip:hover::before,
.gnssr-tooltip:focus-visible::after,
.gnssr-tooltip:focus-visible::before {
  opacity: 1;
  visibility: visible;
}
.gnssr-kpi:last-child .gnssr-tooltip::after,
.gnssr-table th:last-child .gnssr-tooltip::after,
.gnssr-table td:last-child .gnssr-tooltip::after,
.gnssr-panel-head .meta .gnssr-tooltip::after {
  left: auto;
  right: -6px;
}
.gnssr-kpi:last-child .gnssr-tooltip::before,
.gnssr-table th:last-child .gnssr-tooltip::before,
.gnssr-table td:last-child .gnssr-tooltip::before,
.gnssr-panel-head .meta .gnssr-tooltip::before {
  left: auto;
  right: 0;
}
.gnssr-rf-node .gnssr-tooltip {
  width: 10px;
  height: 10px;
  font-size: 6px;
  margin-left: 2px;
}
.gnssr-table-wrap.scroll .gnssr-tooltip::after {
  top: calc(100% + 7px);
  bottom: auto;
}
.gnssr-table-wrap.scroll .gnssr-tooltip::before {
  top: calc(100% + 2px);
  bottom: auto;
  border-top-color: transparent;
  border-bottom-color: var(--border-hi);
}

html, body, .stApp {
  background: var(--bg);
  color: var(--text);
  font-family: var(--sans);
}
header[data-testid="stHeader"] { display: none; }
#MainMenu, footer, [data-testid="stDecoration"] { visibility: hidden; }
.block-container {
  max-width: 1580px;
  padding: 14px 22px 30px;
}
[data-testid="stAppViewContainer"] > .main { background: var(--bg); }

/* Instrument toolbar */
.st-key-topbar { margin: 0 0 10px; }
.st-key-topbar [data-testid="stVerticalBlock"] { gap: 0.35rem; }
.st-key-topbar [data-testid="stHorizontalBlock"] { gap: 0.45rem; align-items: end; }
.gnssr-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 9px 16px;
}
.gnssr-brand {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 190px;
}
.gnssr-brand .name {
  color: var(--cyan);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.10em;
  text-transform: uppercase;
}
.gnssr-brand .sub {
  color: var(--muted);
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.gnssr-status-row {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}
.gnssr-topmeta {
  display: flex;
  align-items: center;
  gap: 9px;
  flex-wrap: wrap;
  font-family: var(--mono);
  font-size: 10px;
  color: var(--dim);
}
.gnssr-topmeta .time { color: var(--text); font-size: 13px; letter-spacing: 0.02em; }
.gnssr-topmeta .frame { color: var(--muted); font-size: 9px; }
.gnssr-source {
  padding: 2px 7px;
  border: 1px solid rgba(96, 165, 250, 0.32);
  border-radius: 3px;
  background: rgba(96, 165, 250, 0.10);
  color: #93c5fd;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.08em;
}
.gnssr-mode {
  padding: 2px 7px;
  border: 1px solid var(--border-hi);
  border-radius: 3px;
  background: var(--panel-hi);
  color: var(--dim);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.08em;
}
.gnssr-mode.active { color: var(--cyan); border-color: rgba(34, 211, 238, 0.42); }
.gnssr-mode.cal { color: var(--blue); border-color: rgba(96, 165, 250, 0.40); }
.gnssr-mode.noise { color: var(--blue); border-color: rgba(96, 165, 250, 0.40); }

/* Compact chips */
.gnssr-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 7px;
  border: 1px solid var(--border);
  border-radius: 3px;
  background: rgba(16, 26, 45, 0.55);
  color: var(--dim);
  font-family: var(--mono);
  font-size: 9px;
  letter-spacing: 0.03em;
  white-space: nowrap;
}
.gnssr-chip .led {
  width: 5px; height: 5px; border-radius: 50%;
  background: currentColor; box-shadow: 0 0 6px currentColor;
}
.gnssr-chip.ok { color: var(--green); border-color: rgba(52, 211, 153, 0.34); background: rgba(52, 211, 153, 0.08); }
.gnssr-chip.warn { color: var(--amber); border-color: rgba(251, 191, 36, 0.34); background: rgba(251, 191, 36, 0.08); }
.gnssr-chip.fault { color: var(--red); border-color: rgba(248, 113, 113, 0.34); background: rgba(248, 113, 113, 0.08); }
.gnssr-chip.neutral { color: var(--dim); }
.gnssr-chip.cyan { color: var(--cyan); border-color: rgba(34, 211, 238, 0.32); background: rgba(34, 211, 238, 0.08); }
.gnssr-chip.blue { color: var(--blue); border-color: rgba(96, 165, 250, 0.32); background: rgba(96, 165, 250, 0.08); }
.gnssr-chip.selection { color: var(--selection); border-color: var(--selection); background: rgba(34, 211, 238, 0.12); }

/* Scenario status strip */
.gnssr-scenario-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding: 7px 10px;
  margin: 0 0 10px;
  background: rgba(16, 26, 45, 0.48);
  border: 1px solid var(--border);
  border-left: 3px solid var(--cyan);
  border-radius: 4px;
}
.gnssr-scenario-bar .label {
  color: var(--muted);
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
.gnssr-scenario-bar .scenario {
  color: var(--text);
  font-size: 11px;
  font-weight: 600;
}
.gnssr-scenario-bar .desc {
  color: var(--dim);
  font-size: 10px;
}
.gnssr-scenario-bar .chips {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
  margin-left: auto;
}
.gnssr-scenario-bar .gnssr-chip.selection {
  color: var(--selection);
  border-color: var(--selection);
  background: rgba(34, 211, 238, 0.12);
}

/* Panel frame and headers */
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--panel);
  border: 1px solid var(--border) !important;
  border-radius: 5px !important;
}
div[data-testid="stVerticalBlockBorderWrapper"] > div {
  padding: 9px 11px !important;
}
.gnssr-panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding-bottom: 6px;
  margin-bottom: 3px;
  border-bottom: 1px solid var(--border);
}
.gnssr-panel-head .title {
  color: var(--text);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
.gnssr-panel-head .title::before {
  content: "";
  display: inline-block;
  width: 3px; height: 11px;
  margin-right: 7px;
  vertical-align: -2px;
  background: var(--cyan);
}
.gnssr-panel-head.cyan .title::before { background: var(--cyan); }
.gnssr-panel-head.blue .title::before { background: var(--blue); }
.gnssr-panel-head.green .title::before { background: var(--green); }
.gnssr-panel-head.amber .title::before { background: var(--amber); }
.gnssr-panel-head.red .title::before { background: var(--red); }
.gnssr-panel-head .meta {
  color: var(--dim);
  font-family: var(--mono);
  font-size: 9px;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  text-align: right;
}

/* Dense metric strip */
.gnssr-kpis {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(108px, 1fr));
  gap: 5px;
  margin: 1px 0 10px;
}
.gnssr-kpi {
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 5px 8px;
  background: var(--panel-hi);
  border: 1px solid var(--border);
  border-radius: 3px;
  min-width: 0;
}
.gnssr-kpi .label {
  color: var(--dim);
  font-size: 8.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  white-space: nowrap;
}
.gnssr-kpi .value {
  color: var(--text);
  font-family: var(--mono);
  font-size: 13px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.gnssr-kpi .value.cyan { color: var(--cyan); }
.gnssr-kpi .value.blue { color: var(--blue); }
.gnssr-kpi .value.ok { color: var(--green); }
.gnssr-kpi .value.warn { color: var(--amber); }
.gnssr-kpi .value.fault { color: var(--red); }

/* Diagnostic rows */
.gnssr-diag {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.gnssr-diag-row {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: 8px;
  padding: 5px 7px;
  background: rgba(16, 26, 45, 0.45);
  border: 1px solid var(--border);
  border-radius: 3px;
}
.gnssr-diag-row .name {
  color: var(--dim);
  font-size: 9px;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}
.gnssr-diag-row .state {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-family: var(--mono);
  font-size: 8px;
  font-weight: 700;
  text-align: right;
}
.gnssr-diag-row .state .led {
  width: 5px; height: 5px; border-radius: 50%;
  background: currentColor; box-shadow: 0 0 6px currentColor;
}
.gnssr-diag-row .state.ok { color: var(--green); }
.gnssr-diag-row .state.warn { color: var(--amber); }
.gnssr-diag-row .state.fault { color: var(--red); }
.gnssr-diag-row .state.neutral { color: var(--dim); }

/* Event and flag feeds */
.gnssr-events {
  display: flex;
  flex-direction: column;
  gap: 3px;
  max-height: 280px;
  overflow-y: auto;
  padding-right: 3px;
}
.gnssr-event {
  display: grid;
  grid-template-columns: 46px 8px 1fr;
  align-items: start;
  gap: 7px;
  padding: 5px 6px;
  border-left: 2px solid transparent;
  background: rgba(16, 26, 45, 0.32);
  font-size: 10px;
}
.gnssr-events.flags .gnssr-event { grid-template-columns: 92px 8px 1fr; }
.gnssr-event .t {
  color: var(--muted);
  font-family: var(--mono);
  font-size: 8px;
  white-space: nowrap;
}
.gnssr-event .led {
  width: 5px; height: 5px; margin-top: 4px;
  border-radius: 50%; background: var(--dim);
}
.gnssr-event .msg { color: var(--dim); line-height: 1.35; }
.gnssr-event.info { border-left-color: var(--blue); }
.gnssr-event.info .led { background: var(--blue); }
.gnssr-event.warn { border-left-color: var(--amber); background: rgba(251, 191, 36, 0.05); }
.gnssr-event.warn .led { background: var(--amber); }
.gnssr-event.fault { border-left-color: var(--red); background: rgba(248, 113, 113, 0.06); }
.gnssr-event.fault .led { background: var(--red); }
.gnssr-event .msg strong { color: var(--text); font-weight: 600; }

/* Classifier verdict */
.gnssr-verdict-banner {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 14px;
  border: 1px solid var(--border);
  border-left: 4px solid var(--cyan);
  background: rgba(16, 26, 45, 0.55);
  border-radius: 4px;
  margin-bottom: 10px;
}
.gnssr-verdict-banner .label {
  color: var(--muted);
  font-size: 7px;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
}
.gnssr-verdict-banner .summary {
  color: var(--text);
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.02em;
}
.gnssr-verdict-banner .detail {
  color: var(--dim);
  font-size: 10px;
  line-height: 1.4;
}
.gnssr-verdict-banner.ok { border-left-color: var(--green); }
.gnssr-verdict-banner.ok .summary { color: var(--green); }
.gnssr-verdict-banner.warn { border-left-color: var(--amber); }
.gnssr-verdict-banner.warn .summary { color: var(--amber); }
.gnssr-verdict-banner.fault { border-left-color: var(--red); }
.gnssr-verdict-banner.fault .summary { color: var(--red); }

/* RF chain topology */
.gnssr-rf {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 5px 1px 2px;
}
.gnssr-rf-row {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}
.gnssr-rf-label {
  width: 62px;
  color: var(--muted);
  font-family: var(--mono);
  font-size: 7px;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}
.gnssr-rf-node {
  padding: 5px 7px;
  border: 1px solid var(--border-hi);
  border-radius: 3px;
  background: var(--panel-hi);
  color: var(--text);
  font-family: var(--mono);
  font-size: 8px;
  min-width: 52px;
  text-align: center;
}
.gnssr-rf-node small {
  display: block;
  color: var(--muted);
  font-size: 7px;
  letter-spacing: 0.04em;
}
.gnssr-rf-node.active { border-color: var(--cyan); color: var(--cyan); }
.gnssr-rf-node.reflected.active { border-color: var(--amber); color: var(--amber); }
.gnssr-rf-node.off { opacity: 0.45; }
.gnssr-rf-arrow { color: var(--border-hi); font-size: 11px; }
.gnssr-rf-shared {
  margin-left: 66px;
  padding: 5px 8px;
  border: 1px dashed var(--border-hi);
  border-radius: 3px;
  color: var(--dim);
  font-family: var(--mono);
  font-size: 8px;
}

/* Formula and disclosure */
.gnssr-formula {
  padding: 6px 8px;
  border: 1px solid var(--border);
  border-left: 2px solid var(--cyan);
  background: #05080e;
  color: var(--dim);
  font-family: var(--mono);
  font-size: 9px;
  line-height: 1.45;
  overflow-x: auto;
}
.gnssr-disclosure {
  padding: 7px 8px;
  border: 1px solid var(--border);
  border-left: 2px solid var(--blue);
  background: rgba(96, 165, 250, 0.05);
  color: var(--muted);
  font-family: var(--mono);
  font-size: 8px;
  line-height: 1.5;
  letter-spacing: 0.03em;
}
.gnssr-disclosure .tag { color: var(--blue); font-weight: 700; }
.gnssr-side-label {
  color: var(--muted);
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  margin: 2px 0 4px;
}
.gnssr-side-status {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
  margin: 4px 0 7px;
}
.gnssr-footnote {
  color: var(--muted);
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.03em;
  line-height: 1.45;
}

/* Controls */
.stButton > button, .stDownloadButton > button {
  background: var(--panel-hi);
  border: 1px solid var(--border-hi);
  color: var(--text);
  border-radius: 3px;
  font-family: var(--sans);
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  min-height: 28px;
  padding: 3px 10px;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: var(--cyan);
  color: var(--cyan);
  background: rgba(34, 211, 238, 0.07);
}
.stButton > button[kind="primary"] {
  background: var(--cyan);
  border-color: var(--cyan);
  color: #041014;
}
.stButton > button:disabled { opacity: 0.32; }
.stButton > button p, .stDownloadButton > button p { font-size: 9px; }

div[data-baseweb="select"] > div,
div[data-testid="stNumberInput"] input {
  background: var(--panel-hi) !important;
  border-color: var(--border) !important;
  color: var(--text) !important;
  border-radius: 3px !important;
  font-family: var(--mono) !important;
  font-size: 10px !important;
}
div[data-baseweb="popover"] div[role="listbox"] {
  background: var(--panel) !important;
  border: 1px solid var(--border) !important;
}
div[data-baseweb="popover"] li { color: var(--text) !important; font-size: 10px !important; }
div[data-baseweb="popover"] li:hover { background: rgba(34, 211, 238, 0.1) !important; }

div[data-testid="stWidgetLabel"] p {
  color: var(--muted) !important;
  font-size: 8px !important;
  font-weight: 700 !important;
  letter-spacing: 0.07em !important;
  text-transform: uppercase !important;
}
div[data-testid="stSegmentedControl"] button {
  background: var(--panel-hi);
  border-color: var(--border);
  color: var(--dim);
  font-family: var(--mono);
  font-size: 8px;
  border-radius: 3px;
  min-height: 28px;
}
div[data-testid="stSegmentedControl"] button[aria-pressed="true"] {
  background: rgba(34, 211, 238, 0.12);
  border-color: var(--cyan);
  color: var(--cyan);
}
div[data-testid="stPopover"] button {
  background: var(--panel-hi);
  border: 1px solid var(--border-hi);
  color: var(--text);
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  min-height: 28px;
}
div[data-testid="stPopover"] button:hover { border-color: var(--cyan); color: var(--cyan); }

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
  gap: 0;
  background: var(--panel-hi);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 2px;
  margin-bottom: 10px;
  overflow-x: auto;
}
.stTabs [data-baseweb="tab"] {
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  border-radius: 3px;
  padding: 7px 14px;
  color: var(--dim);
  font-family: var(--sans);
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  white-space: nowrap;
}
.stTabs [data-baseweb="tab"]:hover { color: var(--text); background: rgba(255, 255, 255, 0.03); }
.stTabs [aria-selected="true"] {
  color: var(--cyan) !important;
  background: rgba(34, 211, 238, 0.07) !important;
  border-bottom-color: var(--cyan) !important;
}
.stTabs [data-baseweb="tab-highlight"] { display: none; }

/* Instrument tables (custom HTML, not Streamlit's canvas grid) */
.gnssr-table-wrap {
  margin: 2px 0 6px;
  border: 1px solid var(--border);
  border-radius: 3px;
  background: rgba(4, 9, 16, 0.35);
  overflow: visible;
}
.gnssr-table-wrap.scroll {
  overflow: auto;
  scrollbar-width: thin;
}
.gnssr-table {
  width: 100%;
  border-collapse: collapse;
  font-family: var(--mono);
  font-size: 9.5px;
  font-variant-numeric: tabular-nums;
}
.gnssr-table thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  padding: 5px 8px;
  background: var(--panel-hi);
  border-bottom: 1px solid var(--border);
  color: var(--dim);
  font-family: var(--sans);
  font-size: 7.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-align: left;
  text-transform: uppercase;
  white-space: nowrap;
}
.gnssr-table tbody td {
  padding: 5px 8px;
  border-top: 1px solid rgba(38, 59, 85, 0.42);
  color: var(--text);
  text-align: left;
  white-space: nowrap;
}
.gnssr-table tbody td:first-child {
  color: var(--dim);
}
.gnssr-table tbody tr:nth-child(even) {
  background: rgba(148, 163, 184, 0.025);
}
.gnssr-table tbody tr:hover {
  background: rgba(34, 211, 238, 0.05);
}
.gnssr-table tbody tr:hover td:first-child {
  color: var(--text);
}

/* Glossary */
.gnssr-glossary {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px 18px;
  padding: 4px 1px 2px;
}
.gnssr-glossary-group {
  min-width: 0;
}
.gnssr-glossary-heading {
  margin-bottom: 5px;
  padding-bottom: 4px;
  border-bottom: 1px solid var(--border);
  color: var(--cyan);
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
}
.gnssr-glossary dl {
  margin: 0;
}
.gnssr-glossary-item {
  margin: 0 0 7px;
}
.gnssr-glossary-item dt {
  color: var(--text);
  font-family: var(--mono);
  font-size: 9px;
  font-weight: 700;
}
.gnssr-glossary-item dd {
  margin: 1px 0 0;
  color: var(--dim);
  font-size: 10px;
  line-height: 1.4;
}

/* Keep native dataframes readable as a fallback. */
.stDataFrame {
  border: 1px solid var(--border) !important;
  border-radius: 3px !important;
}
.stDataFrame [data-testid="stDataFrameResizable"] { background: var(--panel) !important; }
.stDataFrame td, .stDataFrame th {
  font-family: var(--mono) !important;
  font-size: 9px !important;
  border-color: var(--border) !important;
  color: var(--text) !important;
}

/* Tab subtitles */
.gnssr-tab-subtitle {
  color: #a9b8cb;
  font-size: 10.5px;
  line-height: 1.4;
  margin-top: -6px;
  margin-bottom: 9px;
  font-weight: 400;
  letter-spacing: 0.01em;
  text-transform: none;
}

.stCodeBlock, .stCodeBlock pre {
  background: #05080e !important;
  border: 1px solid var(--border) !important;
  border-radius: 3px !important;
  color: var(--text) !important;
  font-family: var(--mono) !important;
  font-size: 9px !important;
  line-height: 1.5;
}
.stCaption, [data-testid="stCaptionContainer"] {
  color: #a9b8cb !important;
  font-size: 10px !important;
  line-height: 1.45;
}
.stAlert { border-radius: 3px; border: none; padding: 7px 10px; font-size: 10px; }
.stAlert[data-baseweb="notification"] { border-left: 3px solid var(--border-hi); }
.stAlert[kind="success"] { background: rgba(52, 211, 153, 0.08); border-left-color: var(--green); }
.stAlert[kind="warning"] { background: rgba(251, 191, 36, 0.08); border-left-color: var(--amber); }
.stAlert[kind="error"] { background: rgba(248, 113, 113, 0.08); border-left-color: var(--red); }
.stAlert[kind="info"] { background: rgba(34, 211, 238, 0.08); border-left-color: var(--cyan); }

.stExpander {
  border: 1px solid var(--border) !important;
  border-radius: 3px !important;
  background: var(--panel-hi) !important;
}
.stExpander summary { color: var(--dim) !important; font-size: 10px !important; }
.stExpander [data-testid="stExpanderDetails"] { background: var(--panel) !important; }

hr, .stDivider { border-color: var(--border) !important; }

/* Sidebar */
[data-testid="stSidebar"] {
  background: var(--panel);
  border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] > div { padding-top: 12px; }
[data-testid="stSidebar"] .block-container { padding: 0 12px; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
  font-size: 8px !important;
  color: var(--dim) !important;
}
[data-testid="stSidebar"] .stButton > button { width: 100%; }
[data-testid="stSidebar"] .stDownloadButton > button { width: 100%; }
[data-testid="stSidebar"] .stCaption { font-size: 8px !important; }
.gnssr-side-brand {
  padding: 2px 0 10px;
  margin-bottom: 8px;
  border-bottom: 1px solid var(--border);
}
.gnssr-side-brand .mark {
  color: var(--cyan);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.10em;
  text-transform: uppercase;
}
.gnssr-side-brand .sub {
  margin-top: 2px;
  color: var(--muted);
  font-family: var(--mono);
  font-size: 7px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

/* Plotly and scrollbars */
.js-plotly-plot .plotly .modebar { display: none !important; }

/* Live playback: Streamlit marks the previous chart as stale on every rerun
   and fades it to 33% while the replacement mounts. Keep the live chart fully
   visible so the Plotly update reads as a line extension, not a black frame.
   The visibility rule counters Streamlit's pre-measurement hidden state. */
[data-testid="stElementContainer"]:has(.stPlotlyChart)[data-stale="true"] {
  opacity: 1 !important;
  animation: none !important;
  transition: none !important;
}
.stPlotlyChart .js-plotly-plot,
.stPlotlyChart .js-plotly-plot .plot-container,
.stPlotlyChart .js-plotly-plot .svg-container {
  visibility: visible !important;
}

::-webkit-scrollbar { width: 7px; height: 7px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: var(--border-hi); }

@media (max-width: 1180px) {
  .gnssr-brand { min-width: 100%; }
  .gnssr-topmeta { margin-left: 0; }
}
@media (max-width: 980px) {
  .gnssr-glossary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 760px) {
  .block-container { padding: 10px 12px 24px; }
  .gnssr-scenario-bar .desc { display: none; }
  .gnssr-rf-shared { margin-left: 0; }
  .gnssr-glossary { grid-template-columns: 1fr; }
}
"""


def inject_theme() -> None:
    """Inject the shared dark monitoring theme."""
    st.markdown(f"<style>{THEME_CSS}</style>", unsafe_allow_html=True)
