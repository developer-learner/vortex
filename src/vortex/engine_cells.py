"""What an engine shows in the Engine wrappers table: version, latest, tick box, status."""

__all__ = ["ENGINE_CELLS_JS"]

ENGINE_CELLS_JS: str = r"""  function engineOf(w) {
    var name = w.name === "llama-server" ? "llama.cpp" : w.name;
    return engineView.engines.filter(function(e) { return e.name === name; })[0];
  }

  function listedEngines() {
    return wrapperList.map(engineOf).filter(Boolean);
  }

  function canChoose() {
    return engineChoosing && listedEngines().some(function(e) { return e.newer; });
  }

  function engineStatus(e) {
    if (e.status === "queued") return "next in line";
    if (e.status === "waiting") return "<span class=\"waiting\">waiting: " + esc(e.message) + ". Unload it to go on.</span>";
    if (e.status === "updating") return "updating…";
    if (e.status === "updated") return "<span class=\"updated\">updated</span>";
    if (e.status === "failed") return "<span class=\"failed\">failed: " + esc(e.message) + "</span>";
    return e.newer ? "newer version" : "up to date";
  }

  function engineCells(w) {
    var e = engineOf(w), box = "";
    if (!engineShown) return "<td class=\"words\">" + nm(w.version) + "</td>";
    if (e && canChoose()) {
      box = "<input type=\"checkbox\" data-engine=\"" + esc(e.name) + "\" aria-label=\"Update " + esc(e.title) + "\""
        + (e.newer && engineTicks[e.name] ? " checked" : "")
        + (e.newer && engineView.activity === "" ? "" : " disabled") + ">";
    }
    return "<td class=\"words\">" + (e ? esc(e.current) : nm(w.version)) + "</td>"
      + "<td" + (e && e.newer ? " class=\"newer\"" : "") + ">" + (e ? esc(e.latest) : nm(null)) + "</td>"
      + (canChoose() ? "<td class=\"tick\">" + box + "</td>" : "")
      + "<td class=\"words\">" + (e ? engineStatus(e) : "") + "</td>";
  }
"""