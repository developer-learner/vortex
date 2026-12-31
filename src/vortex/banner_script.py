"""What the banner does on every page: Stop and Restart, and what it says."""

from .banner_state import BANNER_STATE_JS

__all__ = ["BANNER_SCRIPT"]

BANNER_SCRIPT: str = """<script data-banner>
(function () {
""" + BANNER_STATE_JS + """
  document.getElementById("stopvortex").addEventListener("click", function () {
    setError("");
    if (!confirm("Stop Vortex? This unloads all loaded models, freeing their RAM, and shuts down the server.")) return;
    fetch("/api/shutdown", { method: "POST" })
      .then(function (r) {
        if (!r.ok) throw new Error("shutdown " + r.status);
        showState();
      })
      .catch(function (e) { setError("Shutdown failed: " + e.message); });
  });

  document.getElementById("restartvortex").addEventListener("click", function () {
    var btn = this;
    setError("");
    if (!confirm("Restart Vortex? This unloads all loaded models, freeing their RAM, then starts a clean server.")) return;
    btn.disabled = true;
    fetch("/api/restart", { method: "POST" })
      .then(function (r) {
        if (r.status === 409) {
          return r.json().catch(function () { return {}; }).then(function (body) {
            var detail = (body && body.detail) || {};
            if (!detail.operation) throw new Error(detail.message || "a load or unload is in progress");
            if (!confirm("A load or unload is in progress. Force restart Vortex anyway? This aborts the stuck operation and unloads all loaded models.")) throw new Error("a load or unload is in progress");
            return fetch("/api/restart?force=true", { method: "POST" }).then(function (r2) {
              if (!r2.ok) throw new Error("restart " + r2.status);
              waitForRestart(btn, 0, false);
            });
          });
        }
        if (!r.ok) throw new Error("restart " + r.status);
        waitForRestart(btn, 0, false);
      })
      .catch(function (e) { btn.disabled = false; setError("Restart failed: " + e.message); });
  });
  function waitForRestart(btn, tries, wentDown) {
    if (tries > 90) { btn.disabled = false; setError("Restart failed: Vortex did not come back; check the daemon's logs"); return; }
    setTimeout(function () {
      fetch("/api/status")
        .then(function (r) {
          if (r.ok && (wentDown || tries >= 10)) { location.reload(); return; }
          waitForRestart(btn, tries + 1, wentDown);
        })
        .catch(function () { waitForRestart(btn, tries + 1, true); });
    }, 500);
  }
})();
</script>
"""