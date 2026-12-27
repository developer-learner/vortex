"""Engine updates in the Engine wrappers table: scan, tick, select all, update (v88)."""

import json
import re

from vortex.engine_cells import ENGINE_CELLS_JS

from tests.page_run import run
from vortex.engine_script import ENGINE_JS
from vortex.engine_ui import ENGINE_BUTTONS, ENGINE_CSS, ENGINE_HEAD
from vortex.ui import UI_PAGE


def engine(name: str, title: str, newer: bool = True, status: str = "", message: str = "") -> dict:
    return {"name": name, "title": title, "current": "1.4.0", "latest": "1.5.2" if newer else "1.4.0",
            "newer": newer, "status": status, "message": message}


THREE = [engine("omlx", "oMLX"), engine("splash", "Splash"), engine("mtplx", "MTPLX", newer=False)]


def wrapper(name: str, version: str | None) -> dict:
    return {"name": name, "kind": "cli", "installed": True, "binary_path": f"/bin/{name}", "version": version,
            "port": 8000, "port_open": False, "in_catalog": True}


TABLE = [wrapper("omlx", "0.9"), wrapper("splash", "Splash 0.9"), wrapper("mtplx", "0.9"), wrapper("mlx-serve", "0.9"),
         wrapper("llama-server", None), wrapper("ollama", "0.5")]


def shown(engines: list[dict], steps: str = "", activity: str = "", error: str = "", refuse: str = "",
          first: str = 'await press("enginescan");', loaded: bool = True) -> dict | None:
    """Press Scan so that the page gets *engines*, then do *steps*."""
    view = {"activity": activity, "scanned": True, "error": error, "engines": engines}
    return run([], f"""
      var table = {json.dumps(TABLE)};
      var sent = [], view = {json.dumps(view)}, refuse = {json.dumps(refuse)};
      fetch = function (url, options) {{
        if (options && options.method === "POST") sent.push([url, options.body ? JSON.parse(options.body) : null]);
        if (url.indexOf("/api/engine-wrappers") === 0) return Promise.resolve({{ok: true, status: 200, json: function () {{
          return Promise.resolve({{wrappers: table}}); }}}});
        var no = refuse && url.indexOf("/run") > 0;
        return Promise.resolve({{ok: !no, status: no ? 409 : 200, json: function () {{
          return Promise.resolve(no ? {{detail: {{message: refuse}}}} : view); }}}});
      }};
      function tick(name, on) {{ part("wrapperrows").on.change({{target: {{checked: on,
        getAttribute: function (n) {{ return n === "data-engine" ? name : null; }}}}}}); }}
      async function poll() {{ repeats.forEach(function (act) {{ if (act.name === "pollEngines" || act.name === "pollWrappers") act(); }});
        await settle(); await settle(); await settle(); }}
      function all(on) {{ part("engineall").on.change({{target: {{checked: on}}}}); }}
      async function press(id) {{ part(id).on.click({{target: part(id)}}); await settle(); await settle(); await settle(); }}
      if ({json.dumps(loaded)}) repeats.forEach(function (act) {{ if (act.name === "pollWrappers") act(); }});
      await settle(); await settle(); await settle();
      out.start = part("wrapperrows").innerHTML;
      {first}
      {steps}
      out.column = !part("enginetick").hidden; out.button = !part("engineupdate").hidden;
      out.heads = [!part("enginelatest").hidden, !part("enginestatus").hidden];
      out.sent = sent; out.html = part("wrapperrows").innerHTML; out.note = part("enginenote").textContent;
      out.all = [part("engineall").checked, part("engineall").disabled];
      out.off = [part("enginescan").disabled, part("engineupdate").disabled]; out.cancel = !part("enginecancel").hidden;
      out.error = part("uierror").textContent;""")


def rows(html: str) -> list[list[str]]:
    return [[re.sub("<[^>]*>", "", c).strip() for c in re.findall("<td.*?</td>", row)] for row in html.split("<tr>")[1:]]


def updates(html: str) -> dict[str, list[str]]:
    """Version, Latest, (tick) and Status of each row, by name."""
    return {r[0]: r[3:-3] for r in rows(html)}


def boxes(html: str) -> list[tuple[str, bool, bool]]:
    return [(re.search('data-engine="([^"]*)"', b)[1], " checked" in b, " disabled" in b)
            for b in re.findall("<input[^>]*>", html)]


def test_updates_are_part_of_the_engine_wrappers_table() -> None:
    for part in (ENGINE_HEAD, ENGINE_BUTTONS, ENGINE_CELLS_JS, ENGINE_JS, ENGINE_CSS):
        assert part.strip() and UI_PAGE.count(part) == 1
    places = [UI_PAGE.index(text) for text in ('id="enginewrappers"', "<th>Version</th>", ENGINE_HEAD, "<th>Port</th>",
                                              'id="wrapperrows"', 'data-act="discover"', ENGINE_BUTTONS,
                                              'id="discoveredmodels"')]
    assert places == sorted(places) and "Engine updates</h2>" not in UI_PAGE and "<!-- engine" not in UI_PAGE
    assert UI_PAGE.index(ENGINE_JS) < UI_PAGE.index("  pollStatus();\n  pollCatalog();")


def test_before_a_scan_the_table_is_as_it_was() -> None:
    page = shown(THREE)
    if page:
        assert updates(page["start"])["omlx"] == ["0.9"] and updates(page["start"])["llama-server"] == ["—"]
        assert all(len(r) == 7 for r in rows(page["start"])) and "<input" not in page["start"]


def test_a_scan_shows_both_versions_and_ticks_what_is_newer() -> None:
    page = shown(THREE)
    if page:
        assert page["sent"] == [["/api/engine-updates/scan", {}]]
        assert page["column"] is True and page["heads"] == [True, True]
        assert updates(page["html"]) == {
            "omlx": ["1.4.0", "1.5.2", "", "newer version"], "splash": ["1.4.0", "1.5.2", "", "newer version"],
            "mtplx": ["1.4.0", "1.4.0", "", "up to date"], "mlx-serve": ["0.9", "—", "", ""],
            "llama-server": ["—", "—", "", ""], "ollama": ["0.5", "—", "", ""]}
        assert boxes(page["html"]) == [("omlx", True, False), ("splash", True, False), ("mtplx", False, True)]
        assert page["all"] == [True, False] and page["off"] == [False, False] and not page["cancel"]
        assert page["button"] is True


def test_the_tick_boxes_wait_for_a_scan() -> None:
    page = shown([], activity="scan")
    if page:
        assert page["column"] is False and page["button"] is False and boxes(page["html"]) == []


def test_after_a_page_refresh_only_the_version_is_left_until_a_scan() -> None:
    page = shown(THREE, first="await settle(); await poll();")
    if page:
        assert page["sent"] == [] and page["column"] is False and page["button"] is False
        assert updates(page["html"])["omlx"] == ["0.9"] and page["heads"] == [False, False]


def test_with_nothing_newer_there_is_nothing_to_choose() -> None:
    page = shown([engine("mtplx", "MTPLX", newer=False)])
    if page:
        assert page["column"] is False and page["button"] is False and boxes(page["html"]) == []


def test_a_new_scan_ticks_again_and_a_failed_one_changes_no_tick() -> None:
    page = shown(THREE, 'tick("omlx", false); await press("enginescan");')
    if page:
        assert boxes(page["html"])[0] == ("omlx", True, False)
    page = shown(THREE, 'tick("omlx", false); view.error = "no internet"; await press("enginescan");')
    if page:
        assert boxes(page["html"])[0] == ("omlx", False, False) and page["column"] is True


def test_a_scan_seen_running_ticks_when_it_ends() -> None:
    page = shown(THREE, 'view.activity = ""; await poll();', activity="scan", first="await poll();")
    if page:
        assert page["sent"] == [] and [b[1] for b in boxes(page["html"])] == [True, True, False]


def test_only_the_ticked_engine_is_sent() -> None:
    page = shown(THREE, 'tick("omlx", false); out.ready = part("engineupdate").disabled; await press("engineupdate");')
    if page:
        assert page["ready"] is False and page["all"] == [False, False]
        assert page["sent"][1] == ["/api/engine-updates/run", {"engines": ["splash"]}]


def test_select_all_ticks_every_newer_version_and_unticks_them() -> None:
    page = shown(THREE, 'all(false); all(true); out.on = part("wrapperrows").innerHTML; await press("engineupdate"); all(false);')
    if page:
        assert [b[1] for b in boxes(page["on"])] == [True, True, False]
        assert page["sent"][1][1] == {"engines": ["omlx", "splash"]}
        assert [b[1] for b in boxes(page["html"])] == [False, False, False] and page["off"][1] is True
    page = shown(THREE, 'all(false); tick("omlx", true); tick("splash", true);')
    if page:
        assert page["all"] == [True, False]


def test_ticks_stay_when_the_page_refreshes_itself() -> None:
    page = shown(THREE, 'tick("omlx", false); await poll();')
    if page:
        assert boxes(page["html"])[0] == ("omlx", False, False)


def test_progress_and_reasons_are_shown() -> None:
    page = shown([engine("omlx", "oMLX", status="waiting", message="in use by <b>Muse</b>"),
                  engine("splash", "Splash", status="updating"), engine("mlx-serve", "mlx-serve", status="queued"),
                  engine("mtplx", "MTPLX", newer=False, status="updated"),
                  engine("llama.cpp", "llama.cpp", status="failed", message="the disk is full")],
                 'view.activity = "update"; await poll();')
    if page:
        assert "<b>" not in page["html"]
        assert {name: row[3] for name, row in updates(page["html"]).items()} == {
            "omlx": "waiting: in use by &lt;b&gt;Muse&lt;/b&gt;. Unload it to go on.", "splash": "updating…",
            "mlx-serve": "next in line", "mtplx": "updated", "llama-server": "failed: the disk is full", "ollama": ""}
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


def test_when_all_is_updated_the_boxes_go_and_the_result_stays() -> None:
    page = shown(THREE, """view.activity = "update"; await poll();
      view = Object.assign({}, view, {activity: "", engines: view.engines.map(function (e) {
        return Object.assign({}, e, {current: e.latest, newer: false, status: "updated"}); })}); await poll();""")
    if page:
        assert page["column"] is False and page["button"] is False and page["heads"] == [True, True]
        assert updates(page["html"])["omlx"] == ["1.5.2", "1.5.2", "updated"] and boxes(page["html"]) == []
        assert page["sent"][-1][0] == "/api/engine-wrappers/discover"


def test_a_page_opened_during_an_update_shows_how_it_goes() -> None:
    page = shown([engine("omlx", "oMLX", status="updating")], activity="update", first="await poll();")
    if page:
        assert updates(page["html"])["omlx"] == ["1.4.0", "1.5.2", "updating…"] and page["heads"] == [True, True]


def test_the_table_is_not_called_empty_while_it_loads() -> None:
    page = shown(THREE, first='part("wrapperrows").innerHTML = "loading"; repeats.forEach(function (act) {'
                       ' if (act.name === "pollEngines") act(); }); await settle(); await settle(); await settle();'
                       ' out.loading = part("wrapperrows").innerHTML;', loaded=False)
    if page:
        assert page["loading"] == "loading"


def test_an_engine_without_a_row_is_never_updated() -> None:
    page = shown(THREE, """table = table.slice(0, 1); await poll(); await press("engineupdate");""")
    if page:
        assert page["sent"][1][1] == {"engines": ["omlx"]}
