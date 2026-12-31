"""Restart and Stop work the same on every page and ask first (AC-133, AC-146)."""

from __future__ import annotations

from tests.banner_run import run, with_node
from vortex.banner_script import BANNER_SCRIPT

SCRIPT = BANNER_SCRIPT.split("<script data-banner>")[1].split("</script>")[0]


def test_both_buttons_are_wired() -> None:
    assert "/api/restart" in SCRIPT and "/api/shutdown" in SCRIPT
    assert "/api/restart?force=true" in SCRIPT and SCRIPT.count("confirm(") >= 3


@with_node
def test_stop_and_restart_ask_first() -> None:
    page = run(SCRIPT, "await click('stopvortex'); await click('restartvortex');", says=False)
    assert len(page["asked"]) == 2 and page["sent"] == [] and page["busy"] is False


@with_node
def test_stop_stops_and_a_failure_is_shown() -> None:
    assert run(SCRIPT, "await click('stopvortex');")["sent"] == [["/api/shutdown", "POST"]]
    assert run(SCRIPT, "CODE = 500; await click('stopvortex');")["error"] == "Shutdown failed: shutdown 500"


@with_node
def test_restart_waits_for_the_new_vortex_and_loads_the_page_again() -> None:
    page = run(SCRIPT, "await click('restartvortex'); await step(); out.early = reloads;"
               "DOWN = true; await step(); DOWN = false; await step();")
    assert page["sent"] == [["/api/restart", "POST"]] and page["busy"] is True
    assert page["early"] == 0 and page["reloads"] == 1


@with_node
def test_a_restart_that_fails_says_so() -> None:
    busy = run(SCRIPT, "CODE = 409; await click('restartvortex');")
    assert busy["error"] == "Restart failed: a load or unload is in progress" and busy["busy"] is False
    gone = run(SCRIPT, "await click('restartvortex'); DOWN = true; for (var i = 0; i < 95; i++) await step();")
    assert gone["error"].startswith("Restart failed: Vortex did not come back") and gone["busy"] is False


@with_node
def test_force_restart_on_busy_409_confirms_then_forces() -> None:
    steps = (
        "var realFetch = fetch;"
        "fetch = function (url, options) {"
        "  if (options && url === '/api/restart') {"
        "    sent.push([url, options.method]);"
        "    return Promise.resolve({ok: false, status: 409, json: function () {"
        "      return Promise.resolve({detail: {busy: true, operation: 'op-99', message: 'load in progress'}});"
        "    }});"
        "  }"
        "  return realFetch(url, options);"
        "};"
        "await click('restartvortex'); await settle(); await step();"
        "DOWN = true; await step(); DOWN = false; await step();"
    )
    page = run(SCRIPT, steps, says=True)
    assert len(page["asked"]) == 2
    assert "force" in page["asked"][1].lower()
    assert page["sent"] == [["/api/restart", "POST"], ["/api/restart?force=true", "POST"]]
    assert page["reloads"] == 1


@with_node
def test_force_restart_cancelled_keeps_error_and_reenables() -> None:
    steps = (
        "var replies = [true, false];"
        "confirm = function (words) { asked.push(words); return replies.shift(); };"
        "var realFetch = fetch;"
        "fetch = function (url, options) {"
        "  if (options && url === '/api/restart') {"
        "    sent.push([url, options.method]);"
        "    return Promise.resolve({ok: false, status: 409, json: function () {"
        "      return Promise.resolve({detail: {busy: true, operation: 'op-99', message: 'load in progress'}});"
        "    }});"
        "  }"
        "  return realFetch(url, options);"
        "};"
        "await click('restartvortex'); await settle();"
    )
    page = run(SCRIPT, steps)
    assert len(page["asked"]) == 2
    assert page["sent"] == [["/api/restart", "POST"]]
    assert page["error"] == "Restart failed: a load or unload is in progress"
    assert page["busy"] is False


@with_node
def test_engine_update_409_does_not_offer_force_restart() -> None:
    steps = (
        "var realFetch = fetch;"
        "fetch = function (url, options) {"
        "  if (options && url === '/api/restart') {"
        "    sent.push([url, options.method]);"
        "    return Promise.resolve({ok: false, status: 409, json: function () {"
        "      return Promise.resolve({detail: {busy: true, message: 'oMLX is being updated'}});"
        "    }});"
        "  }"
        "  return realFetch(url, options);"
        "};"
        "await click('restartvortex'); await settle();"
    )
    page = run(SCRIPT, steps, says=True)
    assert len(page["asked"]) == 1
    assert page["sent"] == [["/api/restart", "POST"]]
    assert page["error"] == "Restart failed: oMLX is being updated"
    assert page["busy"] is False
