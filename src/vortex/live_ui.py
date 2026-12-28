"""The Live Speed side of the Speed page: its look, the switch and the table."""

__all__ = ["LIVE_CSS", "LIVE_SWITCH", "LIVE_VIEW"]

LIVE_CSS: str = """
.view { display: flex; align-items: center; gap: 14px; margin-bottom: 14px; }
.view h2 { margin: 0; }
.tg { margin-left: auto; display: flex; align-items: center; gap: 14px; border: 0; padding: 0;
  font-size: 16px; color: var(--dim); }
.tg:hover:not(:disabled) { color: var(--dim); }
.tg i { width: 52px; height: 28px; border-radius: 14px; background: var(--line); position: relative; }
.tg i::after { content: ""; position: absolute; left: 3px; top: 3px; width: 22px; height: 22px;
  border-radius: 50%; background: var(--fg); transition: left 0.15s; }
.tg[aria-checked=true] i { background: var(--ok); }
.tg[aria-checked=true] i::after { left: 27px; }
.tg[aria-checked=false] .t, .tg[aria-checked=true] .l { color: var(--fg); font-weight: 600; }
#livehead th { cursor: pointer; user-select: none; }
#liverows b { font-size: 16px; font-weight: 600; }
#liverows .now b { font-size: 20px; color: var(--ok); min-width: 44px; }
#liverows .now .fill { background: var(--ok); }
"""

LIVE_SWITCH: str = """  <div class="view">
    <h2 id="viewname">Best picks</h2>
    <button class="tg" id="liveswitch" role="switch" aria-checked="false" aria-label="Live Speed">
      <span class="t">Test Speed</span><i></i><span class="l">Live Speed</span>
    </button>
  </div>
"""

LIVE_VIEW: str = """  <div id="liveview" style="display:none">
  <table>
    <thead id="livehead"></thead>
    <tbody id="liverows"></tbody>
  </table>
  <div class="method">
    Tokens a second on real work that goes through Vortex, with the model doing one job; below it,
    the number of answers. "Sharing" = each job when several run at once; "First word" = average
    wait; both all time. "~" = partly estimated, because the engine gave no count.<br>
    Average = tokens ÷ time spent writing. Idle time, time on Test Speed, and answers only partly
    measured are left out.
  </div>
  </div>
"""