"""The engine-update columns and buttons of the Engine wrappers table."""

__all__ = ["ENGINE_BUTTONS", "ENGINE_CSS", "ENGINE_HEAD"]

ENGINE_CSS: str = """\
#enginewrappers .words { white-space: normal; min-width: 16ch; max-width: 30ch; }
#enginewrappers .tick { width: 36px; text-align: center; }
#enginewrappers .newer, #enginewrappers .updated { color: var(--ok); }
#enginewrappers .waiting { color: var(--warn); }
#enginewrappers .failed { color: var(--danger); }
"""

ENGINE_HEAD: str = """\
          <th id="enginelatest" hidden>Latest</th>
          <th id="enginetick" class="tick" hidden><input type="checkbox" id="engineall" aria-label="Select all newer versions" disabled></th>
          <th id="enginestatus" hidden>Status</th>
"""

ENGINE_BUTTONS: str = """\
      <button id="enginescan">Scan for updates</button>
      <button id="engineupdate" hidden disabled>Update</button>
      <button id="enginecancel" hidden>Stop waiting</button>
      <span id="enginenote"></span>
"""