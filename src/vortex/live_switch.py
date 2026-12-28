"""The Live Speed side of the Speed page: the switch, and asking every second."""

__all__ = ["LIVE_SWITCH_JS"]

LIVE_SWITCH_JS: str = r"""
function showLive(body) {
  liveOn = body.on;
  if (body.models) liveModels = body.models;
  el("viewname").textContent = liveOn ? "Live speed on real work" : "Best picks";
  el("liveswitch").setAttribute("aria-checked", String(liveOn));
  el("liveview").style.display = liveOn ? "block" : "none";
  el("testview").style.display = liveOn ? "none" : "block";
  if (liveOn) drawLive();
}
var liveAsked = 0;
function askLive(options) {
  var turn = ++liveAsked;
  return fetch("/api/live-speed", options).then(function (r) {
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  }).then(function (body) { if (turn === liveAsked) showLive(body); });
}
function pollLive() { if (!document.hidden) askLive().catch(function () { /* poll() says it */ }); }
el("liveswitch").addEventListener("click", function () {
  askLive({ method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ on: !liveOn }) }).then(pollLive).catch(function (err) {
    el("error").textContent = "The switch did not work: " + err.message;
    el("error").style.display = "block";
  });
});
setInterval(pollLive, 1000);
pollLive();
"""