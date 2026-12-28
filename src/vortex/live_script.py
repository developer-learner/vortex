"""The Live Speed side of the Speed page: its script (uses the page's esc, dash and models)."""

__all__ = ["LIVE_JS"]

LIVE_JS: str = r"""
var liveOn = false, liveModels = [], liveSort = "", liveDir = -1;
var LIVE_COLS = [["display_name", "Model"], ["quant", "Quant · runtime"], ["ram_gb", "RAM"],
  ["now", "Now"], ["today", "Today"], ["week", "7 days"], ["all_time", "All time"],
  ["sharing", "Sharing"], ["first_word_s", "First word"]];

function el(id) { return document.getElementById(id); }
function liveValue(m, col) {
  var v = m[col];
  return v && v.tps != null ? v.tps : col === "display_name" ? v || m.public_id : v;
}
function whole(n) { return n >= 10 ? String(Math.round(n)) : String(n); }
function average(a) {
  if (!a) return "<td>" + dash() + "</td>";
  return "<td><b>" + (a.about ? "~" : "") + whole(a.tps) + '</b><span class="model-id">' +
    a.answers.toLocaleString("en-US") + (a.answers === 1 ? " answer" : " answers") + "</span></td>";
}
function nowCell(m) {
  if (!m.jobs) return '<td class="now"><span class="dash">' + (m.loaded ? "idle" : "not loaded") + "</span></td>";
  var usual = m.jobs > 1 ? m.sharing : m.all_time;
  var top = 1.3 * Math.max(m.now || 0, usual ? usual.tps : 0);
  return '<td class="now"><div class="bar"><b>' + (m.now == null ? "…" : whole(m.now)) +
    '</b><div class="track"><div class="fill" style="width:' + (top ? Math.round(100 * (m.now || 0) / top) : 0) +
    '%"></div></div></div><span class="model-id">answering ' + m.jobs + (m.jobs === 1 ? " job" : " jobs, each") + "</span></td>";
}
function liveRow(m) {
  return '<tr><td class="model">' + esc(m.display_name || m.public_id) + '<span class="model-id">' + esc(m.public_id) +
    "</span></td><td>" + esc(m.quant || "—") + ' <span class="dash">· ' + esc(m.runtime) + "</span></td><td>" +
    (m.ram_gb == null ? dash() : m.ram_gb + " GiB") + "</td>" + nowCell(m) + average(m.today) + average(m.week) +
    average(m.all_time) + average(m.sharing) + "<td>" + (m.first_word_s == null ? dash() : m.first_word_s + " s") + "</td></tr>";
}
"""