/* Routiflex website: small progressive enhancements. No tracking, no third parties.
   Every page works without this file; it adds the mobile menu, the gallery viewer,
   guide search and the Adjust time demo. */
(function () {
  'use strict';

  // ---------- mobile menu ----------
  var btn = document.querySelector('.menu-btn');
  var nav = document.getElementById('site-nav');
  if (btn && nav) {
    var label = btn.querySelector('.menu-label');
    var setOpen = function (open) {
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      nav.classList.toggle('is-open', open);
      if (label) label.textContent = open ? 'Close' : 'Menu';
    };
    btn.addEventListener('click', function () {
      setOpen(btn.getAttribute('aria-expanded') !== 'true');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && btn.getAttribute('aria-expanded') === 'true') {
        setOpen(false);
        btn.focus();
      }
    });
    window.matchMedia('(min-width: 1021px)').addEventListener('change', function (m) {
      if (m.matches) setOpen(false);
    });
  }

  // ---------- Adjust time demo ----------
  // Mirrors the app's planner policy (packages/routiflex_engine, planRemaining):
  // essentials are always kept, at full length if that fits, otherwise short by
  // priority; flexible steps are added by priority at their shortest length; spare
  // time restores full length by priority. The steps are the "Before work" starter.
  var demo = document.querySelector('[data-demo]');
  if (demo) {
    var steps = [
      { t: 'Wash and get dressed', s: 'Quick wash and dress', full: 10, min: 6, ess: true, pr: 2, order: 0 },
      { t: 'Glass of water', full: 2, min: 2, ess: false, pr: 2, order: 1 },
      { t: 'Breakfast', s: 'Something quick to eat', full: 15, min: 5, ess: false, pr: 2, order: 2 },
      { t: 'Pack your bag', full: 5, min: 5, ess: true, pr: 2, order: 3 },
      { t: 'Look over the day', s: 'Check the first meeting', full: 5, min: 2, ess: false, pr: 3, order: 4 },
      { t: 'Stretch', s: 'Short stretch', full: 10, min: 3, ess: false, pr: 4, order: 5 }
    ];
    var byImportance = steps.slice().sort(function (a, b) {
      if (a.ess !== b.ess) return a.ess ? -1 : 1;
      if (a.pr !== b.pr) return a.pr - b.pr;
      return a.order - b.order;
    });
    var range = demo.querySelector('input[type="range"]');
    var out = demo.querySelector('output');
    var list = demo.querySelector('.demo-steps');
    var total = demo.querySelector('.demo-total');

    var plan = function (budget) {
      var kept = {};
      var used = 0;
      var essMin = 0;
      steps.forEach(function (s) { if (s.ess) essMin += s.min; });
      if (essMin > budget) return { warn: essMin - budget, essMin: essMin };
      var keepMin = function (s) { kept[s.order] = s.min < s.full ? 'short' : 'full'; used += s.min; };
      var restore = function (cands) {
        cands.forEach(function (s) {
          if (kept[s.order] !== 'short') return;
          if (used + s.full - s.min <= budget) { kept[s.order] = 'full'; used += s.full - s.min; }
        });
      };
      byImportance.forEach(function (s) { if (s.ess) keepMin(s); });
      restore(byImportance.filter(function (s) { return s.ess; }));
      byImportance.forEach(function (s) {
        if (s.order in kept) return;
        if (used + s.min <= budget) keepMin(s);
      });
      restore(byImportance);
      return { kept: kept, used: used };
    };

    var render = function () {
      var budget = parseInt(range.value, 10);
      out.textContent = budget + ' min';
      range.setAttribute('aria-valuetext', budget + ' minutes available');
      var r = plan(budget);
      var html = '';
      steps.forEach(function (s) {
        var mode = r.kept ? r.kept[s.order] : (s.ess ? 'short' : undefined);
        var cls = mode === 'short' ? 'is-short' : (mode === 'full' ? '' : 'is-out');
        var name = mode === 'short' && s.s ? s.s : s.t;
        var mins = mode === 'short' ? s.min : (mode === 'full' ? s.full : s.full);
        var why;
        if (r.warn) why = s.ess ? 'Essential: needs at least ' + s.min + ' min' : 'Not planned';
        else if (mode === 'full') why = s.ess ? 'Essential, full length' : 'Fits in full';
        else if (mode === 'short') why = s.full === s.min ? 'Kept' : 'Shortened to fit, ' + s.full + ' to ' + s.min + ' min';
        else why = 'Left out: there is no time for it';
        html += '<li class="' + cls + '"><strong>' + name + (s.ess ? '<span class="ess">Essential</span>' : '') +
          '</strong><span class="d-min">' + mins + ' min</span><span class="d-why">' + why + '</span></li>';
      });
      list.innerHTML = html;
      if (r.warn) {
        total.className = 'demo-total is-warn';
        total.textContent = 'Even the essentials need ' + r.essMin + ' minutes. You have ' + budget +
          '. Routiflex says so before anything is saved, and offers a later finish, editing the plan, or stopping for today.';
      } else {
        total.className = 'demo-total';
        var full = steps.reduce(function (t, s) { return t + s.full; }, 0);
        total.textContent = budget >= full
          ? 'Everything fits: ' + r.used + ' of ' + budget + ' minutes planned.'
          : r.used + ' of ' + budget + ' minutes planned. Nothing changes until you tap Accept changes, and Undo puts the plan back.';
      }
    };
    range.addEventListener('input', render);
    demo.querySelectorAll('[data-set]').forEach(function (b) {
      b.addEventListener('click', function () {
        range.value = b.getAttribute('data-set');
        render();
      });
    });
    render();
  }

  // ---------- gallery ----------
  var gal = document.querySelector('[data-gallery]');
  if (gal) {
    var tools = document.querySelector('.gallery-tools');
    var count = document.querySelector('[data-count]');
    var items = Array.prototype.slice.call(gal.querySelectorAll('.g-item'));
    var cat = 'all';
    var dev = null;
    var apply = function () {
      var n = 0;
      items.forEach(function (it) {
        var show = (cat === 'all' || it.dataset.cat === cat) && (!dev || it.dataset.device === dev);
        it.hidden = !show;
        if (show) n++;
      });
      count.textContent = n;
    };
    tools.addEventListener('click', function (e) {
      var b = e.target.closest('button');
      if (!b) return;
      if (b.dataset.filter) {
        cat = b.dataset.filter;
        tools.querySelectorAll('[data-filter]').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      } else if (b.dataset.device) {
        dev = dev === b.dataset.device ? null : b.dataset.device;
        tools.querySelectorAll('[data-device]').forEach(function (x) { x.setAttribute('aria-pressed', x.dataset.device === dev ? 'true' : 'false'); });
      }
      apply();
    });

    var box = document.querySelector('.lightbox');
    if (box && typeof box.showModal === 'function') {
      var img = box.querySelector('img');
      var cap = box.querySelector('.lb-cap');
      var links = items.map(function (it) { return it.querySelector('.g-link'); });
      var cur = 0;
      var opener = null;
      var visible = function () { return links.filter(function (l) { return !l.parentNode.hidden; }); };
      var show = function (link) {
        var v = visible();
        cur = v.indexOf(link);
        var thumb = link.querySelector('img');
        img.src = link.getAttribute('href');
        img.alt = thumb.alt;
        img.width = thumb.width;
        img.height = thumb.height;
        cap.textContent = '';
        var t = document.createElement('span');
        t.textContent = link.dataset.caption;
        if (link.dataset.lang) { t.lang = link.dataset.lang; t.dir = link.dataset.dir; }
        cap.appendChild(t);
        cap.appendChild(document.createTextNode(' (' + (cur + 1) + ' of ' + v.length + ')'));
      };
      var step = function (d) {
        var v = visible();
        show(v[(cur + d + v.length) % v.length]);
      };
      gal.addEventListener('click', function (e) {
        var link = e.target.closest('.g-link');
        if (!link) return;
        e.preventDefault();
        opener = link;
        show(link);
        box.showModal();
        box.querySelector('.lb-close').focus();
      });
      box.querySelector('.lb-prev').addEventListener('click', function () { step(-1); });
      box.querySelector('.lb-next').addEventListener('click', function () { step(1); });
      box.querySelector('.lb-close').addEventListener('click', function () { box.close(); });
      box.addEventListener('close', function () { if (opener) opener.focus(); });
      box.addEventListener('click', function (e) { if (e.target === box || e.target.classList.contains('lb-inner')) box.close(); });
      box.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight') { step(1); e.preventDefault(); }
        if (e.key === 'ArrowLeft') { step(-1); e.preventDefault(); }
      });
      var tx = null;
      box.addEventListener('touchstart', function (e) { tx = e.touches[0].clientX; }, { passive: true });
      box.addEventListener('touchend', function (e) {
        if (tx === null) return;
        var dx = e.changedTouches[0].clientX - tx;
        if (Math.abs(dx) > 50) step(dx < 0 ? 1 : -1);
        tx = null;
      });
    }
  }

  // ---------- guide search ----------
  var q = document.getElementById('guide-q');
  if (q) {
    var results = document.getElementById('guide-results');
    var form = q.closest('form');
    var index = null;
    var escapeHtml = function (s) {
      return s.replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
    };
    var load = function () {
      if (index) return Promise.resolve(index);
      return fetch('/assets/search-index.json').then(function (r) { return r.json(); }).then(function (d) { index = d; return d; });
    };
    var mark = function (text, words) {
      var h = escapeHtml(text);
      words.forEach(function (w) {
        if (w.length < 2) return;
        h = h.replace(new RegExp('(' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'ig'), '<mark>$1</mark>');
      });
      return h;
    };
    var search = function () {
      var term = q.value.trim().toLowerCase();
      if (history.replaceState) history.replaceState(null, '', term ? '?q=' + encodeURIComponent(term) : location.pathname);
      if (term.length < 2) { results.innerHTML = ''; return; }
      load().then(function (idx) {
        var words = term.split(/\s+/).filter(Boolean);
        var scored = [];
        idx.forEach(function (p) {
          var t = p.t.toLowerCase(), h = p.h.join(' ').toLowerCase(), s = p.s.toLowerCase(), x = p.x.toLowerCase();
          var score = 0;
          var all = words.every(function (w) {
            var hit = false;
            if (t.indexOf(w) >= 0) { score += 10; hit = true; }
            if (h.indexOf(w) >= 0) { score += 5; hit = true; }
            if (s.indexOf(w) >= 0) { score += 3; hit = true; }
            if (x.indexOf(w) >= 0) { score += 1; hit = true; }
            return hit;
          });
          if (all) {
            var at = x.indexOf(words[0]);
            var snip = at >= 0 ? p.x.substring(Math.max(0, at - 70), at + 130) : p.s;
            scored.push({ p: p, score: score, snip: (at > 70 ? '… ' : '') + snip + ' …' });
          }
        });
        scored.sort(function (a, b) { return b.score - a.score; });
        if (!scored.length) {
          results.innerHTML = '<p>No guide page matches “' + escapeHtml(term) + '”. Try a shorter word, or see <a href="/help/">Help and support</a>.</p>';
          return;
        }
        results.innerHTML = '<p class="hint">' + scored.length + (scored.length === 1 ? ' page' : ' pages') + ' found</p><ol>' +
          scored.slice(0, 12).map(function (r) {
            return '<li><a href="' + r.p.u + '"><strong>' + mark(r.p.t, words) + '</strong><small>' + escapeHtml(r.p.c) +
              '</small><br><span>' + mark(r.snip, words) + '</span></a></li>';
          }).join('') + '</ol>';
      }).catch(function () {
        results.innerHTML = '<p>Search could not load. Every guide page is listed below.</p>';
      });
    };
    var t = null;
    q.addEventListener('input', function () { clearTimeout(t); t = setTimeout(search, 120); });
    if (form) form.addEventListener('submit', function (e) { e.preventDefault(); search(); });
    var pre = new URLSearchParams(location.search).get('q');
    if (pre) { q.value = pre; search(); }
  }

  // Keep the current guide page visible in the sidebar.
  var curLink = document.querySelector('.guide-side-col [aria-current="page"]');
  if (curLink && curLink.scrollIntoView) {
    var side = curLink.closest('.guide-side');
    if (side && curLink.offsetTop > side.clientHeight - 80) side.scrollTop = curLink.offsetTop - 120;
  }
})();
