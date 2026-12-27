"""Static ES5 JavaScript for the engine updates UI section."""

__all__ = ["ENGINE_JS"]

ENGINE_JS: str = r"""  var engineView = {activity: "", scanned: false, error: "", engines: []};
  var engineTicks = {};
  var engineFresh = false, engineChoosing = false;

  function canChoose() {
    return engineChoosing && engineView.engines.some(function(e) { return e.newer; });
  }

  function renderEngines() {
    if (!engineView.engines.length) return;
    var tbody = document.getElementById("enginerows");
    var html = "";
    for (var i = 0; i < engineView.engines.length; i++) {
      var e = engineView.engines[i];
      var ticked = !!engineTicks[e.name];
      var status = "";
      if (e.status === "waiting") {
        status = "<span class=\"waiting\">waiting: " + esc(e.message) + ". Unload it to go on.</span>";
      } else if (e.status === "updating") {
        status = "updating…";
      } else if (e.status === "updated") {
        status = "<span class=\"updated\">updated</span>";
      } else if (e.status === "failed") {
        status = "<span class=\"failed\">failed: " + esc(e.message) + "</span>";
      } else if (e.newer) {
        status = "newer version";
      } else {
        status = "up to date";
      }
      if (e.status === "queued") status = "next in line";
      var latestCls = e.newer ? " class=\"newer\"" : "";
      var cbChecked = (e.newer && ticked) ? " checked" : "";
      var cbDisabled = (e.newer && engineView.activity === "") ? "" : " disabled";
      html += "<tr><td>" + esc(e.title) + "</td>"
        + "<td>" + esc(e.current) + "</td>"
        + "<td" + latestCls + ">" + esc(e.latest) + "</td>"
        + (!canChoose() ? "" : "<td class=\"tick\"><input type=\"checkbox\" data-engine=\"" + esc(e.name) + "\""
        + " aria-label=\"Update " + esc(e.title) + "\""
        + cbChecked + cbDisabled + "></td>")
        + "<td>" + status + "</td></tr>";
    }
    tbody.innerHTML = html;
  }

  function updateEngineControls() {
    var busy = engineView.activity !== "";
    var newerList = [];
    var allTicked = true;
    var anyTicked = false;
    var hasWaiting = false;
    for (var i = 0; i < engineView.engines.length; i++) {
      var e = engineView.engines[i];
      if (e.newer) {
        newerList.push(e);
        if (!engineTicks[e.name]) allTicked = false;
        else anyTicked = true;
      }
      if (e.status === "waiting") hasWaiting = true;
    }
    var nothingNewer = newerList.length === 0;
    document.getElementById("enginetick").hidden = !canChoose();
    document.getElementById("engineupdate").hidden = !canChoose();
    var ea = document.getElementById("engineall");
    ea.disabled = busy || nothingNewer;
    ea.checked = !nothingNewer && allTicked;
    document.getElementById("enginescan").disabled = busy;
    document.getElementById("engineupdate").disabled = busy || !anyTicked;
    document.getElementById("enginecancel").hidden = !hasWaiting;
    var note = document.getElementById("enginenote");
    if (engineView.activity === "scan") {
      note.textContent = "scanning…";
    } else if (engineView.error) {
      note.textContent = "Scan failed: " + engineView.error;
    } else {
      note.textContent = "";
    }
  }

  function showEngineView(view) {
    if (!view.engines) return;
    engineView = view;
    if (view.activity === "scan") engineFresh = true;
    if (engineFresh && view.activity === "") {
      engineFresh = false;
      if (!view.error) {
        engineChoosing = true;
        view.engines.forEach(function(e) { engineTicks[e.name] = e.newer; });
      }
    }
    for (var i = 0; i < view.engines.length; i++) {
      if (view.engines[i].status === "updated") {
        delete engineTicks[view.engines[i].name];
      }
    }
    renderEngines();
    updateEngineControls();
  }

  function askEngines(path, body) {
    var url = "/api/engine-updates" + path;
    var opts = {};
    if (path) {
      opts.method = "POST";
      opts.headers = {"Content-Type": "application/json"};
      opts.body = JSON.stringify(body || {});
    }
    fetch(url, opts)
      .then(function(res) {
        if (!res.ok) {
          return res.json().then(function(d) {
            throw new Error((d.detail && d.detail.message) || res.statusText);
          });
        }
        return res.json();
      })
      .then(function(view) {
        if (path === "/scan") engineFresh = true;
        showEngineView(view);
      })
      .catch(function(e) {
        setError("Engine updates: " + e.message);
      });
  }

  document.getElementById("enginerows").addEventListener("change", function(e) {
    var name = e.target.getAttribute("data-engine");
    if (name) engineTicks[name] = e.target.checked;
    renderEngines();
    updateEngineControls();
  });

  document.getElementById("engineall").addEventListener("change", function(e) {
    for (var i = 0; i < engineView.engines.length; i++) {
      if (engineView.engines[i].newer) {
        engineTicks[engineView.engines[i].name] = e.target.checked;
      }
    }
    renderEngines();
    updateEngineControls();
  });

  document.getElementById("enginescan").addEventListener("click", function() {
    askEngines("/scan");
  });

  document.getElementById("enginecancel").addEventListener("click", function() {
    askEngines("/cancel");
  });

  document.getElementById("engineupdate").addEventListener("click", function() {
    var names = [];
    for (var i = 0; i < engineView.engines.length; i++) {
      var e = engineView.engines[i];
      if (e.newer && engineTicks[e.name]) names.push(e.name);
    }
    askEngines("/run", {engines: names});
  });

  function pollEngines() {
    askEngines("");
  }

  pollEngines();
  setInterval(pollEngines, POLL_MS);

"""