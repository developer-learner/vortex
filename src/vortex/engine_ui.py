"""Static HTML and CSS for the engine updates UI section."""

__all__ = ["ENGINE_CSS", "ENGINE_SECTION"]

ENGINE_CSS: str = """\
#engineupdates .bar { display: flex; align-items: center; gap: 10px; margin-top: 10px; }
#engineupdates .tick { width: 36px; text-align: center; }
#engineupdates .newer, #engineupdates .updated { color: var(--ok); }
#engineupdates .waiting { color: var(--warn); }
#engineupdates .failed { color: var(--danger); }
"""

ENGINE_SECTION: str = """\
  <section id="engineupdates">
    <h2>Engine updates</h2>
    <table>
      <thead>
        <tr>
          <th>Engine</th>
          <th>Current</th>
          <th>Latest</th>
          <th id="enginetick" class="tick" hidden><input type="checkbox" id="engineall" aria-label="Select all newer versions" disabled></th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody id="enginerows">
        <tr class="empty"><td colspan="4">press Scan to look for newer versions</td></tr>
      </tbody>
    </table>
    <div class="bar">
      <button id="enginescan">Scan</button>
      <button id="engineupdate" hidden disabled>Update selected</button>
      <button id="enginecancel" hidden>Stop waiting</button>
      <span id="enginenote"></span>
    </div>
  </section>
"""