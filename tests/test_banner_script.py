"""Restart and Stop work the same on every page and ask first (AC-133)."""

from __future__ import annotations

from tests.banner_run import run, with_node
from vortex.banner_script import BANNER_SCRIPT

SCRIPT = BANNER_SCRIPT.split("<script data-banner>")[1].split("</script>")[0]


def test_both_buttons_are_wired() -> None:
    assert "/api/restart" in SCRIPT and "/api/shutdown" in SCRIPT and SCRIPT.count("confirm(") == 2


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
