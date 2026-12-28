"""What the banner says on every page: the models loaded, the memory in use, an error."""

__all__ = ["BANNER_STATE_JS"]

BANNER_STATE_JS: str = """  function setError(msg) {
    var box = document.getElementById("bannererror");
    box.textContent = msg;
    box.style.display = msg ? "block" : "none";
  }

  function showState() {
    var el = document.getElementById("bannerstate");
    fetch("/api/status")
      .then(function (r) {
        if (!r.ok) throw new Error("status " + r.status);
        return r.json();
      })
      .then(function (s) {
        var n = s.loaded.length;
        el.className = n ? "state up" : "state";
        el.textContent = (n === 0 ? "no model" : n === 1 ? "1 model" : n + " models") + " loaded · " +
          Math.round(s.ram_used_gb) + " of " + Math.round(s.ram_total_gb) + " GB used";
      })
      .catch(function () {
        el.className = "state off";
        el.textContent = "Vortex is not running";
      });
  }

  showState();
  setInterval(showState, 2000);
"""