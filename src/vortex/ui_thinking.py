
THINKING_CSS = r"""
.tk { display: inline-flex; align-items: center; gap: 6px; padding: 3px 0; border: none; background: none; font-size: 12px; color: var(--dim); }
.tk i { width: 28px; height: 16px; border-radius: 8px; position: relative; flex-shrink: 0; background: var(--line); box-shadow: inset 0 0 0 1px var(--dim); }
.tk i::after { content: ''; position: absolute; left: 3px; top: 3px; width: 10px; height: 10px; border-radius: 50%; background: var(--dim); transition: left 0.15s; }
.tk span { min-width: 20px; text-align: left; }
.tk[aria-checked=true] { color: var(--fg); }
.tk[aria-checked=true] i { background: var(--ok); box-shadow: none; }
.tk[aria-checked=true] i::after { left: 15px; background: var(--fg); }
.tk:hover:not(:disabled) { color: var(--accent); }
.tk:hover:not(:disabled) i { outline: 1px solid var(--accent); outline-offset: 1px; }
.tk:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; border-radius: 4px; }
.tk:disabled { opacity: 0.4; cursor: not-allowed; }
""".strip() + "\n"

THINKING_JS = r"""
  var thinkingPending = {};
  function thinkingCell(m) {
    var id = m.public_id;
    var pending = thinkingPending[id];
    var checked, disabled;
    if (pending !== undefined) {
      checked = pending;
      disabled = true;
    } else {
      checked = m.thinking !== false;
      disabled = false;
    }
    return '<button type="button" class="tk" role="switch" data-act="thinking" data-id="' + esc(id) + '" aria-checked="' + (checked ? 'true' : 'false') + '" aria-label="Thinking for ' + esc(id) + '"' + (disabled ? ' disabled' : '') + '><i></i><span>' + (checked ? 'On' : 'Off') + '</span></button>';
  }
  function setThinking(id, on) {
    thinkingPending[id] = on;
    renderRows(lastModels);
    fetch('/api/models/' + encodeURIComponent(id) + '/thinking', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ on: on }) })
      .then(function(res) {
        if (res.ok) {
          return res.json().then(function(data) {
            for (var i = 0; i < lastModels.length; i++) {
              if (lastModels[i].public_id === id) {
                lastModels[i].thinking = data.thinking;
                break;
              }
            }
            setError(null);
          });
        } else {
          setError('Thinking was not changed: request failed with status ' + res.status);
        }
      })
      .catch(function() {
        setError('Thinking was not changed: network error');
      })
      .finally(function() {
        delete thinkingPending[id];
        renderRows(lastModels);
      });
  }
""".strip() + "\n"