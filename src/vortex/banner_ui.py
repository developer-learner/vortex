"""The banner at the top of every Vortex page: the same on each, so nothing moves."""

from .banner_script import BANNER_SCRIPT
from .tab_icon import ICON_LINK

__all__ = ["BANNER_CSS", "banner"]

_ICON: str = ICON_LINK.split('href="')[1].split('"')[0]

BANNER_CSS: str = """html { scrollbar-gutter: stable; }
header { position: sticky; top: 0; z-index: 5; background: var(--bg);
  border-bottom: 1px solid var(--line); }
.bn { max-width: 1600px; min-height: 56px; margin: 0 auto; padding: 0 20px;
  display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; }
.bn img { width: 26px; height: 26px; border-radius: 6px; }
.bn h1 { margin: 0 22px 0 0; font-size: 17px; font-weight: 600; }
.bn nav { display: flex; gap: 4px; }
.bn nav a { padding: 16px; line-height: 22px; border-bottom: 2px solid transparent;
  color: var(--dim); font-size: 14px; text-decoration: none; }
.bn nav a:hover, .bn nav a[aria-current] { color: var(--fg); }
.bn nav a[aria-current] { border-color: var(--accent); }
.bn .state { margin: 0 12px 0 auto; color: var(--dim); font-size: 12px; }
.bn .state::before { content: ""; display: inline-block; width: 8px; height: 8px;
  margin-right: 8px; border-radius: 50%; background: var(--dim); }
.bn .state.up::before { background: var(--ok); }
.bn .state.off::before { background: var(--danger); }
.bn button { padding: 5px 12px; }
@media (max-width: 640px) { .bn { padding-bottom: 8px; } .bn .state { display: none; } }
#bannererror { display: none; padding: 10px 20px; border-top: 1px solid var(--danger);
  color: var(--danger); font-size: 13px; text-align: center; }
"""


def banner(page: str) -> str:
    """The banner with the tab of `page` ("/" or "/speed") marked as the open one."""
    tabs = ""
    for path, name in (("/", "Models"), ("/speed", "Speed")):
        mark = ' aria-current="page"' if path == page else ""
        tabs += f'<a href="{path}"{mark}>{name}</a>'
    return f"""<header>
  <div class="bn">
    <img src="{_ICON}" alt="">
    <h1>Vortex</h1>
    <nav>{tabs}</nav>
    <span class="state" id="bannerstate">…</span>
    <button id="restartvortex" title="Restart Vortex">↻ Restart</button>
    <button id="stopvortex" title="Stop Vortex">✕ Stop</button>
  </div>
  <div id="bannererror" role="alert"></div>
</header>
{BANNER_SCRIPT}"""