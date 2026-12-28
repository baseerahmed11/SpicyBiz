// SpicyBiz page: reads data.json (written by tracker.py) and fills the tiles and the table.
(function () {
  var money = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
  var $ = function (id) { return document.getElementById(id); };
  var all = [];

  function fmtMoney(v) { return v == null ? '–' : money.format(v); }
  function fmtMultiple(v) { return v == null ? '–' : v.toFixed(1) + '×'; }

  function fmtPct(v) { return Math.round(v * 100) + '%'; }
  function fmtMiles(v) { return v == null ? '–' : v.toFixed(0) + ' mi'; }

  function cell(text, cls) {
    var td = document.createElement('td');
    if (cls) td.className = cls;
    td.textContent = text;
    return td;
  }

  function place(l) { return (l.city || l.area) + (l.in_range === 'ask' ? ' (city not given)' : ''); }

  function link(l) {
    if (!/^https:/.test(l.url || '')) return document.createTextNode(l.name);
    var a = document.createElement('a');
    a.href = l.url; a.target = '_blank'; a.rel = 'noopener'; a.textContent = l.name;
    return a;
  }

  function financing(l) {
    return { SBA: 'SBA', owner: 'Owner', bank: 'Bank (possible)' }[l.financing] || 'Not stated';
  }

  function para(parent, label, text) {
    if (!text) return;
    var p = document.createElement('p'), b = document.createElement('strong');
    b.textContent = label + ': ';
    p.appendChild(b); p.appendChild(document.createTextNode(text)); parent.appendChild(p);
  }

  function renderPicks(data) {
    var s = data.scoring;
    if (!s) return;
    $('assumptions').textContent = 'Assumes you pay all cash, with no loan. A hired manager costs ' + money.format(s.manager_pay) +
      ' a year. Profit is before income tax, as stated by the seller.';
    data.top_picks.forEach(function (id, i) {
      var l = all.filter(function (x) { return x.id === id; })[0];
      var card = document.createElement('article');
      card.className = 'sc-card';
      var h = document.createElement('h3');
      h.textContent = (i + 1) + '. '; h.appendChild(link(l)); card.appendChild(h);
      var where = document.createElement('p');
      where.className = 'sc-note';
      where.textContent = place(l) + ' · score ' + l.score + (l.listed_on ? ' · listed ' + l.listed_on : '');
      card.appendChild(where);
      para(card, 'Price', fmtMoney(l.asking_price) + ' cash');
      para(card, 'Expected yearly profit, you run it', fmtMoney(l.cash_flow) + ' (' + fmtPct(l.return_owner_run) + ' of your cash back each year)');
      para(card, 'Expected yearly profit, with a manager', fmtMoney(l.profit_with_manager) + ' (' + fmtPct(l.return_with_manager) + ')');
      para(card, 'Years in business', l.years_in_business || 'Not stated');
      para(card, 'SBA or owner financing', l.financing_note || 'Not stated, so ask');
      para(card, 'Watch out', l.watch);
      para(card, 'Ask the owner', l.ask);
      para(card, 'Contact', l.contact);
      $('picks').appendChild(card);
    });
  }

  function fillSelect(select, values) {
    values.forEach(function (v) {
      var o = document.createElement('option');
      o.value = v; o.textContent = v;
      select.appendChild(o);
    });
  }

  function render() {
    var state = $('f-state').value, type = $('f-type').value;
    var band = $('f-distance').value.split('-').map(Number);
    var q = $('f-search').value.trim().toLowerCase();
    var rows = all.filter(function (l) {
      if (state && l.state !== state) return false;
      if (band.length === 2 && (l.distance_miles == null || l.distance_miles < band[0] || l.distance_miles > band[1])) return false;
      if (type && l.verdict !== type) return false;
      var fin = $('f-fin').value;
      if (fin && (l.financing || 'none') !== fin) return false;
      if (q && (l.name + ' ' + place(l) + ' ' + l.category).toLowerCase().indexOf(q) === -1) return false;
      return true;
    });
    var body = $('rows');
    body.textContent = '';
    if (!rows.length) {
      var tr = document.createElement('tr');
      var td = cell('No listings match these filters.');
      td.colSpan = 9; tr.appendChild(td); body.appendChild(tr);
      return;
    }
    rows.forEach(function (l) {
      var tr = document.createElement('tr');
      var name = cell('');
      name.appendChild(link(l));
      var cat = document.createElement('div');
      cat.className = 'sc-note'; cat.textContent = [l.category].concat(l.flags || []).join(' · ');
      name.appendChild(cat);
      tr.appendChild(name);
      var where = cell(place(l));
      if (l.distance_miles != null) {
        var dist = document.createElement('div');
        dist.className = 'sc-note';
        dist.textContent = fmtMiles(l.distance_miles) + (l.distance_from ? ' from ' + l.distance_from : '');
        where.appendChild(dist);
      }
      tr.appendChild(where);
      var chip = document.createElement('span');
      chip.className = 'sc-chip ' + (l.verdict === 'worth meeting' ? 'sc-chip--spice' : 'sc-chip--neutral');
      chip.textContent = l.verdict;
      name.appendChild(chip);
      tr.appendChild(cell(l.years_in_business || 'Not stated'));
      tr.appendChild(cell(financing(l)));
      tr.appendChild(cell(fmtMoney(l.asking_price), 'sc-num'));
      tr.appendChild(cell(fmtMoney(l.cash_flow), 'sc-num'));
      tr.appendChild(cell(fmtMoney(l.profit_with_manager), 'sc-num'));
      tr.appendChild(cell(l.multiple == null ? '–' : l.multiple.toFixed(1), 'sc-num'));
      tr.appendChild(cell(l.score == null ? '–' : l.score, 'sc-num'));
      body.appendChild(tr);
    });
  }

  function load(file) {
    return fetch(file, { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
  }

  // On your own computer, prefer the private build (see config.local.json in the README).
  var local = ['localhost', '127.0.0.1'].indexOf(location.hostname) !== -1;
  (local ? load('data.local.json').catch(function () { return load('data.json'); }) : load('data.json'))
    .then(function (data) {
      all = data.listings || [];
      $('region-name').textContent = data.region.name;
      $('generated').textContent = 'Built ' + data.generated_on;
      $('sample-note').hidden = !data.sample_data;
      $('t-count').textContent = data.summary.count;
      $('t-median').textContent = fmtMoney(data.summary.median_asking);
      $('t-multiple').textContent = fmtMultiple(data.summary.median_multiple);
      fillSelect($('f-state'), Array.from(new Set(all.map(function (l) { return l.state; }))).sort());
      fillSelect($('f-type'), Array.from(new Set(all.map(function (l) { return l.verdict; }))).sort());
      ['f-state', 'f-distance', 'f-fin', 'f-type', 'f-search'].forEach(function (id) { $(id).addEventListener('input', render); });
      renderPicks(data);
      render();
    })
    .catch(function () {
      $('rows').innerHTML = '<tr><td colspan="9">Could not load data.json. Run <code>python3 tracker.py</code>, then serve the docs folder.</td></tr>';
    });
})();
