/* ============ 3. ROBUSTNESS ============ */
const NODE_S = [{ group: 'Random' }, { v: 'random', label: 'Random failures', hint: 'bad luck' },
  { group: 'Targeted attack' }, { v: 'out_strength', label: 'Biggest exporters first' }, { v: 'in_strength', label: 'Biggest importers first', hint: 'also removes their demand' },
  { v: 'betweenness', label: 'Key intermediaries first' }, { v: 'pagerank_out', label: 'Most influential suppliers first' },
  { v: 'eigenvector', label: 'Best-connected suppliers first (eigenvector)', hint: 'hubs linked to other hubs' }];
const EDGE_S = [{ group: 'Random' }, { v: 'random', label: 'Random routes', hint: 'bad luck' },
  { group: 'Targeted' }, { v: 'heaviest', label: 'Busiest routes first' }, { v: 'lightest', label: 'Smallest routes first' }];
const lblFor = (mode, v) => (mode === 'node' ? NODE_S : EDGE_S).find(x => x.v === v)?.label || v;
const RMET = { unmet: ['Unmet demand', 'Share of all remaining countries’ oil demand that can no longer be supplied. Lower is better.'],
  affected: ['Countries short', 'Share of countries missing more than 10% of the oil they need.'],
  retained: ['Volume delivered', 'Total oil still delivered compared with the original network. Higher is better.'],
  local: ['Hit directly', 'Share of demand that goes unmet among the importers that bought straight from the removed countries or routes (surviving importers only). Compare with “Unmet demand”, which counts the whole network.'],
  lwcc: ['Connected core', 'Share of countries still linked into one connected trading block.'] };
const RB = { mode: 'node', strats: new Set(['random', 'out_strength']), years: new Set() };
let ROB, SENS, robMetric = 'unmet', sensYear = null;
const modeList = () => RB.mode === 'node' ? NODE_S : EDGE_S;

function initRobust() {
  YEARS.forEach(y => RB.years.add(String(y)));
  renderRobControls();
  $('#rob-mode').onclick = e => { const b = e.target.closest('button'); if (!b) return; setMode(b.dataset.v); };
  $$('.preset').forEach(b => b.onclick = () => preset(b.dataset.preset));
  $('#rob-form').onsubmit = e => { e.preventDefault(); runRobust(); };
}
function setMode(m, strats) {
  RB.mode = m; $$('#rob-mode button').forEach(b => b.classList.toggle('on', b.dataset.v === m));
  RB.strats = new Set(strats || (m === 'node' ? ['random', 'out_strength'] : ['random', 'heaviest']));
  $('#rob-max').value = m === 'node' ? 20 : 50; $('#adapt-wrap').style.display = m === 'node' ? '' : 'none'; renderRobControls();
}
function renderRobControls() {
  chips('#rob-strats', modeList(), RB.strats);
  chips('#rob-years', YEARS.map(y => ({ v: y, label: y, sw: yc(y) })), RB.years);
}
function preset(p) {
  if (p === 'attack') setMode('node', ['random', 'out_strength']);
  if (p === 'full') setMode('node', ['random', 'out_strength', 'betweenness', 'pagerank_out', 'eigenvector']);
  if (p === 'routes') setMode('edge', ['random', 'heaviest']);
  YEARS.forEach(y => RB.years.add(String(y))); renderRobControls(); runRobust();
}
function runRobust() {
  return withBusy($('#rob-go'), async () => {
    const years = [...RB.years].map(Number).sort(), strategies = [...RB.strats];
    if (!years.length || !strategies.length) throw new Error('Pick at least one removal order and one year.');
    const adv = { surge: $('#rob-surge').value / 100, newlinks: $('#rob-new').checked };
    SENS = null; $('#rob-sens').hidden = true;
    ROB = await api('robustness', { mode: RB.mode, years, strategies, steps: +$('#rob-steps').value, max_frac: $('#rob-max').value / 100, runs: +$('#rob-runs').value,
      adaptive: RB.mode === 'node' && $('#rob-adaptive').checked, ...adv });
    ROB.mode = RB.mode; $('#rob-out').hidden = false; renderRob();
    SENS = await api('sensitivity', { years, mode: RB.mode, ...adv, top: 15 });
    SENS.mode = RB.mode; renderSens();
    $('#rob-out').scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
}
const trapz = (x, y) => y.reduce((a, v, i) => i ? a + (x[i] - x[i - 1]) * (v + y[i - 1]) / 2 : 0, 0);
const score = c => trapz(c.x, c.unmet.map(u => 100 - u)) / (c.x.at(-1) * 100);
const tipping = c => { const i = c.unmet.findIndex(u => u >= 10); return i < 0 ? null : c.x[i]; };

const robLbls = (R, strats) => Object.fromEntries(strats.map(x => [x, lblFor(ROB.mode, x)]));

function renderRob() {
  const R = ROB.results, ys = Object.keys(R).sort(), strats = Object.keys(R[ys[0]]), unit = ROB.mode === 'node' ? 'countries' : 'trade routes', LBL = robLbls(R, strats);
  if (!RMET[robMetric]) robMetric = 'unmet';
  seg('#rob-metric', Object.entries(RMET).map(([k, v]) => ({ v: k, label: v[0] })), robMetric, v => { robMetric = v; renderRobChart(); });
  renderRobChart();
  // insights
  const first = ys[0], last = ys.at(-1);
  $('#rob-insights').innerHTML = strats.map(s => {
    const a = score(R[first][s]), b = score(R[last][s]);
    const tp = y => { const t = tipping(R[y][s]); return t == null ? `never within ${fmt(R[y][s].x.at(-1), 0)}%` : `${fmt(t, 1)}%`; };
    let cls = 'flat', head = `Score ${fmt(b, 2)} in ${last}`, body = `10% of demand goes unmet after removing ${tp(last)} of ${unit}.`;
    if (ys.length > 1) {
      const d = b - a; cls = d < -.02 ? 'bad' : d > .02 ? 'good' : 'flat';
      head = d < -.02 ? `More fragile in ${last} than in ${first}` : d > .02 ? `More robust in ${last} than in ${first}` : `About as robust in ${last} as in ${first}`;
      body = `Score ${fmt(a, 2)} → ${fmt(b, 2)}. A 10% shortfall arrives after removing ${tp(first)} of ${unit} in ${first}, versus ${tp(last)} in ${last}.`;
    }
    return `<div class="insight ${cls}"><b>${LBL[s]}: ${head}</b><p>${body}</p></div>`;
  }).join('');
  // scorecard
  $('#rob-table').innerHTML = `<table><tr><th>Removal order</th>${ys.map(y => `<th>${y}</th>`).join('')}</tr>` + strats.map(s =>
    `<tr><td>${LBL[s]}</td>${ys.map(y => { const c = R[y][s], sc = score(c), t = tipping(c);
      return `<td><div class="score"><b>${fmt(sc, 2)}</b><span class="t"><i style="width:${sc * 100}%;background:${sc > .8 ? '#7bd389' : sc > .5 ? '#f2a33a' : '#ef6b5b'}"></i></span></div><small class="muted">${t == null ? 'no 10% shortfall' : '10% short at ' + fmt(t, 1) + '%'}</small></td>`; }).join('')}</tr>`).join('') + '</table>';
  renderEras(R, ys, strats, LBL, unit);
}
function renderRobChart() {
  const R = ROB.results, ys = Object.keys(R).sort(), strats = Object.keys(R[ys[0]]), LBL = robLbls(R, strats);
  $('#rob-metric-desc').textContent = RMET[robMetric][1];
  $('#rob-legend').innerHTML = ys.map(y => `<span><i class="dot" style="background:${yc(y)}"></i>${y}</span>`).join('') +
    strats.map((s, i) => `<span><svg width="34" height="8"><line x1="0" x2="34" y1="4" y2="4" stroke="#8d9dab" stroke-width="2.5" stroke-dasharray="${DASH[i % 5].join(' ')}"/></svg> ${LBL[s]}</span>`).join('');
  const ds = []; for (const y of ys) strats.forEach((s, i) => ds.push({ label: `${y} · ${LBL[s]}`, borderColor: yc(y), borderDash: DASH[i % 5], borderWidth: 2.2, pointRadius: 0, tension: .15,
    data: R[y][s].x.map((x, k) => ({ x, y: R[y][s][robMetric][k] })) }));
  draw('rob-chart', { type: 'line', data: { datasets: ds }, options: { interaction: { mode: 'nearest', intersect: false }, plugins: { legend: { display: false } },
    scales: { x: { type: 'linear', title: { display: true, text: `% of ${ROB.mode === 'node' ? 'countries' : 'trade routes'} removed` } }, y: { min: 0, max: 100, title: { display: true, text: RMET[robMetric][0] + ' (%)' } } } } });
}

/* ---- eras: before the fighting / after / overall ---- */
const robDelta = d => { const c = d < -.02 ? 'bad' : d > .02 ? 'good' : 'flat'; return `<span class="rdelta ${c}">${d > 0 ? '▲' : d < 0 ? '▼' : '='} ${d > 0 ? '+' : ''}${fmt(d, 2)}</span>`; };
const robTip = c => { const t = tipping(c); return t == null ? 'no 10% shortfall' : fmt(t, 1) + '%'; };
function renderEras(R, ys, strats, LBL, unit) {
  const has = y => !!R[String(y)];
  const pairs = [...ERAS, OVERALL].filter(e => has(e.years[0]) && has(e.years[1]));
  const sc = (y, s) => score(R[String(y)][s]);
  $('#rob-eras-table').innerHTML = `<table><tr><th rowspan="2">Removal order</th>${ys.map(y => `<th rowspan="2">${y}</th>`).join('')}${pairs.map(e => `<th>${esc(e.label)}</th>`).join('')}</tr>` +
    `<tr>${pairs.map(e => `<th class="sub">${e.years[0]} → ${e.years[1]}</th>`).join('')}</tr>` +
    strats.map(s => `<tr><td>${LBL[s]}</td>${ys.map(y => `<td><b>${fmt(score(R[y][s]), 2)}</b><br><small class="muted">10% short: ${robTip(R[y][s])}</small></td>`).join('')}` +
      pairs.map(e => { const [a, b] = e.years;
        return `<td>${robDelta(sc(b, s) - sc(a, s))}<br><small class="muted">10% short at ${robTip(R[String(a)][s])} → ${robTip(R[String(b)][s])}</small></td>`; }).join('') + '</tr>').join('') + '</table>';
  const mean = e => strats.reduce((t, s) => t + sc(e.years[1], s) - sc(e.years[0], s), 0) / strats.length;
  const word = d => d < -.02 ? ['bad', 'less robust'] : d > .02 ? ['good', 'more robust'] : ['flat', 'about as robust'];
  const card = e => {
    const d = mean(e), [cls, w] = word(d), [a, b] = e.years;
    const worst = strats.map(s => [s, sc(b, s) - sc(a, s)]).sort((x, y) => x[1] - y[1])[0];
    const detail = strats.length > 1 ? ` The weakest result was “${LBL[worst[0]]}” (${worst[1] > 0 ? '+' : ''}${fmt(worst[1], 2)}).` : '';
    const lead = e.id === 'pre' ? 'Before the fighting' : e.id === 'post' ? 'After the fighting began' : 'Over the four years';
    return `<div class="insight ${cls}"><b>${lead} (${a} → ${b}): ${w} in ${b}</b><p>Average score change ${d > 0 ? '+' : ''}${fmt(d, 2)} across ${strats.length === 1 ? 'the removal order' : strats.length + ' removal orders'} when removing ${unit}.${detail}</p></div>`;
  };
  let html = pairs.filter(e => e.id !== OVERALL.id).map(card).join('');
  const ov = pairs.find(e => e.id === OVERALL.id), pre = pairs.find(e => e.id === 'pre'), post = pairs.find(e => e.id === 'post');
  if (ov) {
    const d = mean(ov), [cls, w] = word(d);
    let txt = `Between ${ov.years[0]} and ${ov.years[1]} the network became ${w} (${d > 0 ? '+' : ''}${fmt(d, 2)}).`;
    if (pre && post) {
      const dp = mean(pre), dq = mean(post);
      txt += Math.abs(dp - dq) <= .02 ? ' The change was spread about evenly before and after the fighting began.' :
        Math.abs(dq) > Math.abs(dp) ? ` Most of the change came after the fighting began (${dq > 0 ? '+' : ''}${fmt(dq, 2)} vs ${dp > 0 ? '+' : ''}${fmt(dp, 2)} before).` :
        ` Most of the change came before the fighting (${dp > 0 ? '+' : ''}${fmt(dp, 2)} vs ${dq > 0 ? '+' : ''}${fmt(dq, 2)} after).`;
    }
    html += `<div class="insight verdict ${cls}"><b>Overall verdict</b><p>${txt}</p></div>`;
  }
  const missing = [2021, 2022, 2023, 2024].filter(y => !has(y));
  if (missing.length) html += `<p class="hint">Not every comparison is shown: ${missing.join(', ')} ${missing.length > 1 ? 'were' : 'was'} not run. Select all four years to see both eras and the overall change.</p>`;
  if (!pairs.length) html = `<p class="hint">Select both years of a pair (2021 &amp; 2022, 2023 &amp; 2024, or 2021 &amp; 2024) to compare eras.</p>`;
  $('#rob-eras-verdicts').innerHTML = html;
}

/* ---- single removals (sensitivity) ---- */
function renderSens() {
  const R = SENS.results, ys = Object.keys(R).sort();
  $('#rob-sens').hidden = false;
  $('#rob-sens-title').textContent = SENS.mode === 'node' ? 'Single removals: which country hurts most, and who is hit nearby?' : 'Single removals: which trade route hurts most?';
  $('#rob-sens-desc').textContent = SENS.mode === 'node'
    ? 'Each exporter is removed on its own (with its own demand) and the network re-routes. “Global” counts every remaining country; “nearby” counts only the importers that bought directly from the removed country.'
    : 'The busiest routes are cut one at a time and the network re-routes. “Global” counts every country; the importer columns show how the receiving country fares.';
  if (!ys.includes(sensYear)) sensYear = ys.at(-1);
  seg('#rob-sens-year', ys.map(y => ({ v: y, label: y })), sensYear, v => { sensYear = v; renderSensYear(); });
  renderSensYear();
  const node = SENS.mode === 'node';
  $('#rob-cmp-wrap').hidden = !node;
  if (node) renderSensCompare(ys);
}
const pc = v => fmt(v, 1) + '%';
function renderSensYear() {
  const d = SENS.results[sensYear], node = SENS.mode === 'node';
  if (node) {
    const ex = d.exporters;
    $('#rob-sens-table').innerHTML = `<table><tr><th>Country removed</th><th>Share of flow</th><th>Global unmet</th><th>Nearby unmet<small> (direct customers)</small></th><th>Indirect spillover</th><th>Most-hit customers</th></tr>` +
      ex.map(e => `<tr><td><b>${esc(e.name)}</b></td><td>${pc(e.share)}</td><td><b>${pc(e.unmet)}</b><br><small class="muted">${pc(e.affected)} of countries short</small></td>` +
        `<td><b>${pc(e.local_unmet)}</b><br><small class="muted">${e.customers} customers, ${e.local_short} short</small></td><td>${pc(e.others_unmet)}</td>` +
        `<td>${(e.top_hit || []).slice(0, 3).map(h => `<span class="hit">${esc(h.name)} <small class="muted">${pc(h.direct_pct)} lost → ${pc(h.residual_pct)} left short</small></span>`).join('') || '<small class="muted">none</small>'}</td></tr>`).join('') + '</table>';
    $('#rob-sens-legend').innerHTML = '<span><i class="dot" style="background:#ef6b5b"></i>Global unmet</span><span><i class="dot" style="background:#f2a33a"></i>Unmet among direct customers</span><span><i class="dot" style="background:#45c0d0"></i>Spillover to non-customers</span>';
    draw('rob-sens-chart', { type: 'bar', data: { labels: ex.map(e => e.name), datasets: [
      { label: 'Global unmet (%)', data: ex.map(e => e.unmet), backgroundColor: '#ef6b5b' },
      { label: 'Unmet among direct customers (%)', data: ex.map(e => e.local_unmet), backgroundColor: '#f2a33a' },
      { label: 'Spillover to non-customers (%)', data: ex.map(e => e.others_unmet), backgroundColor: '#45c0d0' }] },
      options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, title: { display: true, text: '% of demand unmet' } }, x: { ticks: { maxRotation: 60, minRotation: 30 } } } } });
    const im = d.importers || [];
    $('#rob-sens-imp').innerHTML = im.length ? `<h3>Most exposed importers in ${esc(sensYear)}</h3><table><tr><th>Importer</th><th>Typical shortfall<small> (when a big exporter drops out)</small></th><th>Worst case</th></tr>` +
      im.map(m => `<tr><td><b>${esc(m.name)}</b></td><td>${pc(m.mean_unmet)}</td><td>${pc(m.worst_unmet)}<br><small class="muted">if ${esc(m.worst_exporter)} is removed</small></td></tr>`).join('') + '</table>' : '';
  } else {
    const rt = d.routes;
    $('#rob-sens-table').innerHTML = `<table><tr><th>Route cut</th><th>Flow</th><th>Global unmet</th><th>Importer: share carried by route</th><th>Importer: still short</th><th>Exporter: share of exports</th></tr>` +
      rt.map(r => `<tr><td><b>${esc(r.exporter)} → ${esc(r.importer)}</b></td><td>${vol(r.w)} ${esc(UNIT.label)}</td><td><b>${pc(r.unmet)}</b></td><td>${pc(r.importer_direct_pct)}</td><td>${pc(r.importer_residual_pct)}</td><td>${pc(r.exporter_loss_pct)}</td></tr>`).join('') + '</table>';
    $('#rob-sens-legend').innerHTML = '<span><i class="dot" style="background:#ef6b5b"></i>Global unmet</span><span><i class="dot" style="background:#f2a33a"></i>Importer still short after re-routing</span>';
    draw('rob-sens-chart', { type: 'bar', data: { labels: rt.map(r => `${r.exporter} → ${r.importer}`), datasets: [
      { label: 'Global unmet (%)', data: rt.map(r => r.unmet), backgroundColor: '#ef6b5b' },
      { label: 'Importer still short (%)', data: rt.map(r => r.importer_residual_pct), backgroundColor: '#f2a33a' }] },
      options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, title: { display: true, text: '% unmet' } }, x: { ticks: { maxRotation: 60, minRotation: 30 } } } } });
    $('#rob-sens-imp').innerHTML = '';
  }
}
function renderSensCompare(ys) {
  const R = SENS.results, rank = {}, name = {}, val = {};
  for (const y of ys) R[y].exporters.forEach((e, i) => { (rank[e.code] ||= {})[y] = i + 1; (val[e.code] ||= {})[y] = e.unmet; name[e.code] = e.name; });
  const codes = [...new Set(ys.flatMap(y => R[y].exporters.slice(0, 8).map(e => e.code)))];
  codes.sort((a, b) => Math.max(...ys.map(y => val[a][y] ?? 0)) < Math.max(...ys.map(y => val[b][y] ?? 0)) ? 1 : -1);
  draw('rob-cmp-chart', { type: 'bar', data: { labels: codes.map(c => name[c]), datasets: ys.map(y => ({ label: y, data: codes.map(c => val[c][y] ?? null), backgroundColor: yc(y) })) },
    options: { plugins: { legend: { position: 'bottom' } }, scales: { y: { beginAtZero: true, title: { display: true, text: 'Global unmet when removed (%)' } }, x: { ticks: { maxRotation: 60, minRotation: 30 } } } } });
  const OUT = 16, rk = (c, y) => rank[c]?.[y] ?? OUT, pos = (c, y) => rank[c]?.[y] ? '#' + rank[c][y] : 'outside the top 15';
  const has = y => !!R[String(y)];
  const lines = [...ERAS, OVERALL].filter(e => has(e.years[0]) && has(e.years[1])).map(e => {
    const [a, b] = e.years.map(String);
    const ch = Object.keys(rank).filter(c => rank[c][a] || rank[c][b]).map(c => [c, rk(c, a) - rk(c, b)]).filter(x => x[1] !== 0);
    const up = ch.filter(x => x[1] > 0).sort((x, y) => y[1] - x[1]).slice(0, 3), dn = ch.filter(x => x[1] < 0).sort((x, y) => x[1] - y[1]).slice(0, 2);
    const f = (list, verb) => list.length ? `${verb}: ` + list.map(([c]) => `${esc(name[c])} (${pos(c, a)} → ${pos(c, b)})`).join(', ') : '';
    const parts = [f(up, 'more critical'), f(dn, 'less critical')].filter(Boolean);
    return `<li><b>${esc(e.label)} (${a} → ${b})</b> ${parts.join('; ') || 'no change in the ranking'}</li>`;
  });
  $('#rob-rank-note').innerHTML = lines.length ? `<h3>Who became more critical?</h3><ul>${lines.join('')}</ul><p class="hint">Rank is by global unmet demand when that country is removed alone (1 = most damaging). Countries outside the top 15 count as rank 16.</p>`
    : '<p class="hint">Run at least two years of a pair (2021 &amp; 2022, 2023 &amp; 2024, or 2021 &amp; 2024) to see who became more critical.</p>';
}
