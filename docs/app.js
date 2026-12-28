// SpicyBiz page: reads data.json (written by tracker.py) and fills the tiles and the table.
(function () {
  var money = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
  var $ = function (id) { return document.getElementById(id); };
  var all = [];

  function fmtMoney(v) { return v == null ? '–' : money.format(v); }
  function fmtMultiple(v) { return v == null ? '–' : v.toFixed(1) + '×'; }

  function cell(text, cls) {
    var td = document.createElement('td');
    if (cls) td.className = cls;
    td.textContent = text;
    return td;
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
    var q = $('f-search').value.trim().toLowerCase();
    var rows = all.filter(function (l) {
      if (state && l.state !== state) return false;
      if (type && l.listing_type !== type) return false;
      if (q && (l.name + ' ' + l.city + ' ' + l.category).toLowerCase().indexOf(q) === -1) return false;
      return true;
    });
    var body = $('rows');
    body.textContent = '';
    if (!rows.length) {
      var tr = document.createElement('tr');
      var td = cell('No listings match these filters.');
      td.colSpan = 7; tr.appendChild(td); body.appendChild(tr);
      return;
    }
    rows.forEach(function (l) {
      var tr = document.createElement('tr');
      var name = cell(l.name);
      var cat = document.createElement('div');
      cat.className = 'sc-note'; cat.textContent = l.category;
      name.appendChild(cat);
      tr.appendChild(name);
      tr.appendChild(cell(l.city + ', ' + l.state));
      var typeCell = document.createElement('td');
      var chip = document.createElement('span');
      chip.className = 'sc-chip ' + (l.listing_type === 'takeover' ? 'sc-chip--spice' : 'sc-chip--neutral');
      chip.textContent = l.listing_type;
      typeCell.appendChild(chip);
      tr.appendChild(typeCell);
      tr.appendChild(cell(fmtMoney(l.asking_price), 'sc-num'));
      tr.appendChild(cell(fmtMoney(l.cash_flow), 'sc-num'));
      tr.appendChild(cell(fmtMultiple(l.multiple), 'sc-num'));
      tr.appendChild(cell(l.listed_on));
      body.appendChild(tr);
    });
  }

  fetch('data.json', { cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (data) {
      all = data.listings || [];
      $('region-name').textContent = data.region.name;
      $('generated').textContent = 'Built ' + data.generated_on;
      $('sample-note').hidden = !data.sample_data;
      $('t-count').textContent = data.summary.count;
      $('t-median').textContent = fmtMoney(data.summary.median_asking);
      $('t-multiple').textContent = fmtMultiple(data.summary.median_multiple);
      fillSelect($('f-state'), Array.from(new Set(all.map(function (l) { return l.state; }))).sort());
      fillSelect($('f-type'), Array.from(new Set(all.map(function (l) { return l.listing_type; }))).sort());
      ['f-state', 'f-type', 'f-search'].forEach(function (id) { $(id).addEventListener('input', render); });
      render();
    })
    .catch(function () {
      $('rows').innerHTML = '<tr><td colspan="7">Could not load data.json. Run <code>python3 tracker.py</code>, then serve the docs folder.</td></tr>';
    });
})();
