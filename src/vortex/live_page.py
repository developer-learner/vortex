"""The Live Speed side of the Speed page: drawing and sorting the table."""

__all__ = ["LIVE_PAGE_JS"]

LIVE_PAGE_JS: str = r"""
function drawLive() {
  var col = liveSort || "all_time";
  var list = liveModels.slice().sort(function (a, b) {
    if (!liveSort && (a.jobs > 0 || a.loaded) !== (b.jobs > 0 || b.loaded)) return a.jobs > 0 || a.loaded ? -1 : 1;
    var x = liveValue(a, col), y = liveValue(b, col);
    if (x == null || y == null) return x == null ? (y == null ? 0 : 1) : -1;
    return liveDir * (typeof x === "number" ? x - y : String(x).localeCompare(String(y), undefined, { numeric: true }));
  });
  el("livehead").innerHTML = "<tr>" + LIVE_COLS.map(function (c) {
    return '<th data-live="' + c[0] + '">' + c[1] +
      (c[0] === liveSort ? '<span class="arrow">' + (liveDir === 1 ? "▲" : "▼") + "</span>" : "") + "</th>";
  }).join("") + "</tr>";
  el("liverows").innerHTML = list.map(liveRow).join("") ||
    '<tr><td colspan="9" class="dash">Nothing measured yet. Speeds appear when a model answers.</td></tr>';
}
el("livehead").addEventListener("click", function (e) {
  var k = e.target.closest("th").getAttribute("data-live");
  liveDir = liveSort === k ? -liveDir : k === "display_name" || k === "quant" || k === "first_word_s" ? 1 : -1;
  liveSort = k;
  drawLive();
});
"""