"""JavaScript rendering helpers for the model cells page."""

from .ui_model_style import COPY_ICONS

MODEL_CELLS_JS: str = "\n  var COPY_ICONS = '" + COPY_ICONS + "';\n" + r"""  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  var DASH = '<span class="dim">—</span>';

  function shownState(m) {
    if (m.state === 'ready') {
      return m.in_memory === false ? 'dropped' : 'loaded';
    }
    if (m.state === 'loading' || m.state === 'unloading') {
      return m.state;
    }
    return 'idle';
  }

  function nameCell(m, phase) {
    var state = shownState(m);
    var tag = state === 'dropped' ? '<span class="dropped-tag" title="The model server freed this memory. It reloads on the next message if there is room.">dropped</span>' : '';
    return '<div class="name"><span class="status-dot ' + state + (phase ? ' blink' : '') + '"' + phase + ' role="img" aria-label="' + state + '" title="' + state + '"></span><div>' + esc(m.display_name || m.public_id) + ' ' + tag + '<span class="model-id">' + esc(m.public_id) + '</span></div></div>';
  }

  function endpointCell(m) {
    if (m.state !== 'ready' || !m.port) {
      return DASH;
    }
    var url = esc(m.chat_endpoint || ('http://localhost:' + m.port + '/v1/chat/completions'));
    return '<button type="button" class="port" data-copy="' + url + '" title="Copy endpoint: ' + url + '" aria-label="Copy endpoint: ' + url + '">' + m.port + COPY_ICONS + '</button>';
  }

  function dayLabel(year, month, day) {
    return day + ' ' + MONTHS[month - 1] + ' ’' + String(year).slice(-2);
  }

  function usedLabel(seconds, now) {
    var minutes = Math.max(0, Math.floor((now - seconds) / 60));
    if (minutes < 1) {
      return 'just now';
    }
    if (minutes < 60) {
      return minutes + 'm ago';
    }
    if (minutes < 1440) {
      return Math.floor(minutes / 60) + 'h ago';
    }
    if (minutes <= 43200) {
      return Math.floor(minutes / 1440) + 'd ago';
    }
    var date = new Date(seconds * 1000);
    return dayLabel(date.getFullYear(), date.getMonth() + 1, date.getDate());
  }

  function usedCell(m) {
    if (m.last_used == null) {
      return DASH;
    }
    return usedLabel(m.last_used, Date.now() / 1000);
  }

  function addedCell(m) {
    if (!m.added_on) {
      return DASH;
    }
    var parts = m.added_on.split('-');
    var label = dayLabel(Number(parts[0]), Number(parts[1]), Number(parts[2]));
    if (m.added_approx) {
      return '<span class="dim" title="Approximate date">~</span>' + label;
    }
    return label;
  }

"""