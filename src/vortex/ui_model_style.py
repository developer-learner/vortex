"""Styling and icon constants for the model cells UI."""

MODEL_CELLS_CSS: str = r"""main { max-width: 1600px; }
#modelhead th, #rows td { padding: 8px 7px; }
#modelhead th { white-space: nowrap; letter-spacing: 0.03em; }
#rows td { font-size: 13px; }
#rows td.model { min-width: 190px; }
#rows .badge + .badge { margin-left: 4px; }
.name { display: flex; align-items: baseline; }
.name .status-dot { flex: none; margin-right: 10px; }
.status-dot.idle { background: transparent; box-shadow: inset 0 0 0 1px var(--dim); }
.dropped-tag { margin-left: 8px; padding: 0 6px; border: 1px solid var(--warn); border-radius: 4px; color: var(--warn); font-size: 11px; white-space: nowrap; }
button.port { display: inline-flex; align-items: center; justify-content: center; gap: 6px; min-width: 74px; }
button.port svg { width: 12px; height: 12px; flex: none; }
button.port .done, button.port.copied .copy { display: none; }
button.port.copied .done { display: inline; }
button.port.copied { border-color: var(--ok); color: var(--ok); }
"""

COPY_ICONS: str = (
    '<svg class="copy" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="5.5" y="5.5" width="8" height="8" rx="1.5"/><path d="M10.5 3.5v-1h-8v8h1"/></svg>'
    '<svg class="done" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 8.5l3.5 3.5L13 4.5"/></svg>'
)