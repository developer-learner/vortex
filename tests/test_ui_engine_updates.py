"""The Engine updates panel: scan, tick, select all, update (v80)."""

import json
import re

from tests.page_run import run
from vortex.engine_script import ENGINE_JS
from vortex.engine_ui import ENGINE_CSS, ENGINE_SECTION
from vortex.ui import UI_PAGE


def engine(name: str, title: str, newer: bool = True, status: str = "", message: str = "") -> dict:
    return {"name": name, "title": title, "current": "1.4.0", "latest": "1.5.2" if newer else "1.4.0",
            "newer": newer, "status": status, "message": message}


THREE = [engine("omlx", "oMLX"), engine("splash", "Splash"), engine("mtplx", "MTPLX", newer=False)]


def shown(engines: list[dict], steps: str = "", activity: str = "", error: str = "", refuse: str = "") -> dict | None:
    """Press Scan so that the page gets *engines*, then do *steps*."""
    view = {"activity": activity, "scanned": True, "error": error, "engines": engines}
    return run([], f"""
      var sent = [], view = {json.dumps(view)}, refuse = {json.dumps(refuse)};
      fetch = function (url, options) {{
        if (options && options.method === "POST") sent.push([url, options.body ? JSON.parse(options.body) : null]);
        var no = refuse && url.indexOf("/run") > 0;
        return Promise.resolve({{ok: !no, status: no ? 409 : 200, json: function () {{
          return Promise.resolve(no ? {{detail: {{message: refuse}}}} : view); }}}});
      }};
      function tick(name, on) {{ part("enginerows").on.change({{target: {{checked: on,
        getAttribute: function (n) {{ return n === "data-engine" ? name : null; }}}}}}); }}
      function all(on) {{ part("engineall").on.change({{target: {{checked: on}}}}); }}
      async function press(id) {{ part(id).on.click({{target: part(id)}}); await settle(); await settle(); await settle(); }}
      await press("enginescan");
      {steps}
      out.column = !part("enginetick").hidden;
      out.sent = sent; out.html = part("enginerows").innerHTML; out.note = part("enginenote").textContent;
      out.all = [part("engineall").checked, part("engineall").disabled];
      out.off = [part("enginescan").disabled, part("engineupdate").disabled]; out.cancel = !part("enginecancel").hidden;
      out.error = part("uierror").textContent;""")


def rows(html: str) -> list[list[str]]:
    return [[re.sub("<[^>]*>", "", c).strip() for c in re.findall("<td.*?</td>", row)] for row in html.split("<tr>")[1:]]


def boxes(html: str) -> list[tuple[str, bool, bool]]:
    return [(re.search('data-engine="([^"]*)"', b)[1], " checked" in b, " disabled" in b)
            for b in re.findall("<input[^>]*>", html)]


def test_the_panel_is_on_the_page_above_the_wrappers() -> None:
    for part in (ENGINE_SECTION, ENGINE_JS, ENGINE_CSS):
        assert part.strip() and UI_PAGE.count(part) == 1
    assert UI_PAGE.index('id="engineupdates"') < UI_PAGE.index('id="enginewrappers"')
    assert UI_PAGE.index(ENGINE_JS) < UI_PAGE.index("  pollStatus();\n  pollCatalog();")


def test_a_scan_shows_both_versions_and_ticks_nothing() -> None:
    page = shown(THREE)
    if page:
        assert page["sent"] == [["/api/engine-updates/scan", {}]]
        assert page["column"] is True and [r[3] for r in rows(page["html"])] == ["", "", ""]
        assert [r[:3] + r[4:] for r in rows(page["html"])] == [
            ["oMLX", "1.4.0", "1.5.2", "newer version"], ["Splash", "1.4.0", "1.5.2", "newer version"],
            ["MTPLX", "1.4.0", "1.4.0", "up to date"]]
        assert boxes(page["html"]) == [("omlx", False, False), ("splash", False, False), ("mtplx", False, True)]
        assert page["all"] == [False, False] and page["off"] == [False, True] and not page["cancel"]


def test_the_tick_boxes_wait_for_a_scan() -> None:
    page = shown([], activity="scan")
    if page:
        assert page["column"] is False and boxes(page["html"]) == []


def test_only_the_ticked_engine_is_sent() -> None:
    page = shown(THREE, 'tick("splash", true); out.ready = part("engineupdate").disabled; await press("engineupdate");')
    if page:
        assert page["ready"] is False and page["all"] == [False, False]
        assert page["sent"][1] == ["/api/engine-updates/run", {"engines": ["splash"]}]


def test_select_all_ticks_every_newer_version_and_unticks_them() -> None:
    page = shown(THREE, 'all(true); out.on = part("enginerows").innerHTML; await press("engineupdate"); all(false);')
    if page:
        assert [b[1] for b in boxes(page["on"])] == [True, True, False]
        assert page["sent"][1][1] == {"engines": ["omlx", "splash"]}
        assert [b[1] for b in boxes(page["html"])] == [False, False, False] and page["off"][1] is True
    page = shown(THREE, 'tick("omlx", true); tick("splash", true);')
    if page:
        assert page["all"] == [True, False]


def test_ticks_stay_when_the_page_refreshes_itself() -> None:
    page = shown(THREE, 'tick("omlx", true); await press("enginescan");')
    if page:
        assert boxes(page["html"])[0] == ("omlx", True, False)


def test_progress_and_reasons_are_shown() -> None:
    page = shown([engine("omlx", "oMLX", status="waiting", message="in use by <b>Muse</b>"),
                  engine("splash", "Splash", status="updating"), engine("mlx-serve", "mlx-serve", status="queued"),
                  engine("mtplx", "MTPLX", newer=False, status="updated"),
                  engine("llama.cpp", "llama.cpp", status="failed", message="the disk is full")], activity="update")
    if page:
        assert "<b>" not in page["html"]
        assert [r[4] for r in rows(page["html"])] == [
            "waiting: in use by &lt;b&gt;Muse&lt;/b&gt;. Unload it to go on.", "updating…", "next in line",
            "updated", "failed: the disk is full"]
        assert all(b[2] for b in boxes(page["html"])) and page["all"][1] and page["off"] == [True, True]
        assert page["cancel"] is True


def test_stop_waiting_is_sent() -> None:
    page = shown([engine("omlx", "oMLX", status="waiting", message="in use by Muse")],
                 'await press("enginecancel");', activity="update")
    if page:
        assert page["sent"][1][0] == "/api/engine-updates/cancel"


def test_a_scan_in_progress_and_a_failed_scan_are_told() -> None:
    page = shown([], activity="scan")
    if page:
        assert page["note"] == "scanning…" and page["off"] == [True, True]
    page = shown(THREE, error="no internet")
    if page:
        assert page["note"] == "Scan failed: no internet" and page["off"][0] is False


def test_a_refused_update_shows_the_reason() -> None:
    page = shown(THREE, 'tick("omlx", true); await press("engineupdate");', refuse="a scan is running")
    if page:
        assert "a scan is running" in page["error"]
