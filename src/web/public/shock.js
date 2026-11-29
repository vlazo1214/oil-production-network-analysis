/* ============ 4. SHOCK ============ */
const SCY = new Set(), SCSEL = new Map();   // chosen years; chosen exporters (code → name, insertion ordered)
const SCEV = new Set();                     // chosen real-world event ids
let SC, scYear, scBt, scRealBase, SCG = [], EVS = [];     // EVS: event catalogue from /api/events, chronological; scBt: comparison year of the backtest panel
let scDefaultSel = true;                     // manual selection is still the untouched Russia preset
const SC_METRICS = [   // rows of the era comparison; hb = higher is better
  { k: 'Demand still unmet worldwide', get: d => d.residual_unmet, hb: false },
  { k: () => 'Unmet among ' + scCust(), get: d => d.local?.unmet_pct ?? 0, hb: false },
  { k: 'Unmet among all other importers', get: d => d.others?.unmet_pct ?? 0, hb: false },
  { k: 'Lost oil replaced by other exporters', get: d => d.recovered_pct ?? 0, hb: true },
  { k: 'Oil still delivered overall', get: d => d.retained ?? 0, hb: true }];
const scList = a => a.length <= 2 ? a.join(' and ') : a.length === 3 ? `${a[0]}, ${a[1]} and ${a[2]}` : `${a[0]}, ${a[1]} and ${a.length - 2} others`;
const scAll = a => a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a.at(-1)}`;
const scDelta = (a, b, hb) => { const d = b - a; if (Math.abs(d) < .05) return '<span class="dpp flat">no change</span>';
  return `<span class="dpp ${(d > 0) === hb ? 'good' : 'bad'}">${d > 0 ? '▲' : '▼'} ${fmt(Math.abs(d), 1)} ${Math.abs(d) < 1.05 && Math.abs(d) >= .95 ? 'pt' : 'pts'}</span>`; };
const scTrend = d => d > .3 ? 'bad' : d < -.3 ? 'good' : 'flat';
const scSigned = d => (d > 0 ? '+' : d < 0 ? '−' : '') + fmt(Math.abs(d), 1);
const SC_MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const scDate = s => { const [y, m, d] = String(s || '').split('-').map(Number); return !y ? '' : !m ? String(y) : !d ? `${SC_MON[m - 1]} ${y}` : `${d} ${SC_MON[m - 1]} ${y}`; };
const EV_KIND = { war: 'War', sanction: 'Sanction', disruption: 'Disruption', market: 'Market' };

/* wording shared by the results: who the shock hits, in words */
const scCust = () => SC?.evs.length ? 'buyers on the affected routes' : 'customers of the cut countries';
const scEvWho = evs => evs.length > 3 ? `${evs.length} real events from ${scDate(evs[0].date)} to ${scDate(evs.at(-1).date)}` : scAll(evs.map(e => `“${e.title}”`));
const scManual = () => { const n = SC.sel.map(c => c.name), v = n.length === 1 ? 'loses' : 'lose';
  return n.length ? `${scList(n)} ${SC.red >= .995 ? `${v} all exports` : `${v} ${fmt(SC.red * 100, 0)}% of exports`}` : ''; };
const scClause = net => [SC.evs.length ? `${scEvWho(SC.evs)} ${SC.evs.length === 1 ? 'hits' : 'hit'} ${net}` : '', scManual()].filter(Boolean).join(' and ');
const renderScYears = () => chips('#sc-years', YEARS.map(y => ({ v: y, label: y, sw: yc(y) })), SCY);
const scRenumber = () => $$('#sc-form .step').filter(s => !s.hidden).forEach((s, i) => { s.querySelector('h3 b').textContent = i + 1; });

function initScenario() {
  YEARS.forEach(y => SCY.add(String(y)));
  renderScYears(); scRenumber();
  const first = COUNTRIES.find(c => c.code === FOCUS.russia) || COUNTRIES[0];
  if (first) SCSEL.set(first.code, first.name);
  renderScSel();
  $('#sc-red').oninput = e => $('#sc-red-v').textContent = e.target.value + '%';
  $$('#sc-form [data-red]').forEach(b => b.onclick = () => { $('#sc-red').value = b.dataset.red; $('#sc-red-v').textContent = b.dataset.red + '%'; });
  $('#sc-pick').onchange = scAddPicked; $('#sc-add').onclick = scAddPicked;
  $('#sc-clear').onclick = () => { scDefaultSel = false; SCSEL.clear(); renderScSel(); };
  $('#sc-sel').onclick = e => { const b = e.target.closest('button[data-code]'); if (b) { scDefaultSel = false; SCSEL.delete(+b.dataset.code); renderScSel(); } };
  $('#sc-groups').onclick = e => { const b = e.target.closest('button[data-g]'), g = b && SCG.find(x => x.id === b.dataset.g); if (!g) return;
    scDefaultSel = false; SCSEL.clear(); g.members.forEach(m => SCSEL.set(m.code, m.name)); renderScSel(); };
  $('#sc-form').onsubmit = e => { e.preventDefault(); runShock(); };
  $('#sc-sort').onchange = () => SC && renderShockBars();
  api('groups').then(g => { SCG = (Array.isArray(g) ? g : []).filter(x => x.members?.length > 1); renderScSel(); }).catch(() => { SCG = []; });
  $('#sc-ev').onchange = e => { const i = e.target.closest('input[data-ev]'); if (!i) return;
    if (i.checked) scEvAdd([i.dataset.ev]); else { SCEV.delete(i.dataset.ev); scSyncEv(); } };
  $('#sc-ev').onclick = e => { const b = e.target.closest('button[data-upto]'), t = b && EVS.find(x => x.id === b.dataset.upto); if (!t) return;
    scEvAdd(EVS.filter(x => x.simulatable && x.date <= t.date).map(x => x.id)); };
  $('#sc-ev-sel').onclick = e => { const b = e.target.closest('button[data-ev]'); if (b) { SCEV.delete(b.dataset.ev); scSyncEv(); } };
  $('#sc-ev-clear').onclick = () => { SCEV.clear(); scSyncEv(); };
  api('events').then(ev => { EVS = (Array.isArray(ev) ? ev : []).slice().sort((a, b) => String(a.date).localeCompare(String(b.date))); })
    .catch(() => { EVS = []; }).then(() => {
      $('#sc-ev-step').hidden = !EVS.length; scRenumber();
      if (EVS.length) { renderScEvents(); scSyncEv(); } });
}
function scAddPicked() {
  const inp = $('#sc-pick'), q = inp.value.trim().toLowerCase(); if (!q) return;
  const c = COUNTRIES.find(x => x.name.toLowerCase() === q);
  $('#sc-pick-msg').textContent = c ? '' : `No country called “${inp.value.trim()}”: pick one from the suggestions.`;
  if (!c) return;
  scDefaultSel = false; SCSEL.set(c.code, c.name); inp.value = ''; renderScSel();
}
function renderScSel() {
  const codes = [...SCSEL.keys()];
  $('#sc-sel').innerHTML = codes.length ? [...SCSEL].map(([code, name]) => `<button type="button" class="chip sel" data-code="${code}" title="Remove ${esc(name)}">${esc(name)}<span aria-hidden="true">✕</span></button>`).join('')
    : `<span class="muted">${SCEV.size ? 'Nobody chosen: only the real events above are applied.' : 'Nobody chosen yet: search for a country or pick a group.'}</span>`;
  $('#sc-clear').hidden = !codes.length;
  $('#sc-groups-wrap').hidden = !SCG.length;
  $('#sc-groups').innerHTML = SCG.map(g => { const on = g.members.length === codes.length && g.members.every(m => SCSEL.has(m.code));
    return `<button type="button" class="chip ${on ? 'on' : ''}" data-g="${esc(g.id)}" aria-pressed="${on}">${esc(g.label)}<small>${g.members.length} countries</small></button>`; }).join('');
  const note = $('#sc-man-note'), both = SCEV.size > 0 && codes.length > 0;
  note.hidden = !both;
  note.textContent = both ? `On top of the chosen events, ${scList([...SCSEL.values()])} will also lose the share of all exports set below. Clear the countries to replay only the real events.` : '';
}

/* ---------- real-world events: chronological timeline of what actually happened ---------- */
function scEvHit(e) {   // who an event hits, in words (one HTML line per exporter, plus offline importers)
  const by = new Map();
  (e.cuts || []).forEach(c => { const k = `${c.exporter.code}|${c.reduction}`;
    if (!by.has(k)) by.set(k, { name: c.exporter.name, red: c.reduction, imps: new Set() });
    const g = by.get(k); if (!c.importers) g.imps = null; else if (g.imps) c.importers.forEach(i => g.imps.add(i.name)); });
  const lines = [...by.values()].map(g => { const imps = g.imps && [...g.imps], many = imps && imps.length > 6;
    const to = !imps ? 'every destination' : many ? `${imps.length} importers` : scAll(imps);
    const how = g.red >= .995 ? 'all of this trade stops' : `${fmt(g.red * 100, 0)}% of this trade stops`;
    return `<b>${esc(g.name)} → ${esc(to)}</b>: ${how}${many ? `<small>${esc(scAll(imps))}</small>` : ''}`; });
  if (e.offline?.length) { const n = e.offline.map(o => o.name); lines.push(`<b>${esc(scAll(n))}</b> ${n.length === 1 ? 'stops' : 'stop'} importing crude`); }
  return lines;
}
function scEvObserved(e) {   // one sentence on what the real trade data recorded on the event's routes
  const o = e.observed || {}, ys = Object.keys(o).sort(), a = ys[0], b = ys.at(-1);
  if (!ys.length) return '';
  return a === b ? `In the trade data these flows carried ${vol(o[a])} ${UNIT.label} in ${a}.`
    : `In the trade data these flows went from ${vol(o[a])} ${UNIT.label} in ${a} to ${vol(o[b])} ${UNIT.label} in ${b}.`;
}
function renderScEvents() {
  $('#sc-ev').innerHTML = EVS.map(e => {
    const sim = !!e.simulatable, k = EV_KIND[e.kind] ? e.kind : 'other', src = e.sources || [], facts = e.details || [], obs = sim ? scEvObserved(e) : '';
    const when = `<time datetime="${esc(e.date)}">${scDate(e.date)}</time>${e.announced && e.announced !== e.date ? `<small>announced ${scDate(e.announced)}</small>` : ''}`;
    const title = sim ? `<label class="ev-title"><input type="checkbox" data-ev="${esc(e.id)}"><span>${esc(e.title)}</span></label>` : `<b class="ev-title">${esc(e.title)}</b>`;
    const model = sim ? `<div class="ev-model"><span class="lbl">In the simulation</span><ul>${scEvHit(e).map(l => `<li>${l}</li>`).join('')}</ul>
      ${obs ? `<p>${obs}</p>` : ''}${e.test_year ? `<p class="hint">Best tested on the ${e.test_year} network, before it took effect.</p>` : ''}</div>` : '';
    return `<li class="ev k-${k}${sim ? ' sim' : ''}">
      <div class="ev-when">${when}<span class="ev-kind">${esc(EV_KIND[e.kind] || e.kind || 'Event')}</span>${sim ? '' : '<span class="ev-ctx" title="Shown for context: not simulated">context</span>'}</div>
      ${title}<p class="ev-sum">${esc(e.summary || '')}</p>
      <details class="ev-more"><summary>What happened${src.length ? ' · sources' : ''}</summary>
        ${facts.length ? `<ul class="ev-facts">${facts.map(f => `<li>${esc(f)}</li>`).join('')}</ul>` : ''}${model}
        ${src.length ? `<p class="ev-src"><span class="lbl">Sources</span> ${src.map(s => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.label)}</a>`).join(' · ')}</p>` : ''}
      </details>
      ${sim ? `<button type="button" class="link" data-upto="${esc(e.id)}">Select all up to here</button>` : ''}</li>`; }).join('');
}
function scEvAdd(ids) {   // select events and make sure each one's suggested test year is part of the run
  if (scDefaultSel) { SCSEL.clear(); scDefaultSel = false; }   // replaying real events: drop the untouched Russia preset
  let grew = false;
  ids.forEach(id => { SCEV.add(id); const y = EVS.find(e => e.id === id)?.test_year;
    if (y != null && !SCY.has(String(y))) { SCY.add(String(y)); grew = true; } });
  if (grew) renderScYears();
  scSyncEv();
}
function scSyncEv() {
  $$('#sc-ev input[data-ev]').forEach(i => { i.checked = SCEV.has(i.dataset.ev); i.closest('li').classList.toggle('on', i.checked); });
  const evs = EVS.filter(e => SCEV.has(e.id));
  $('#sc-ev-sel').innerHTML = evs.length ? evs.map(e => `<button type="button" class="chip sel" data-ev="${esc(e.id)}" title="Remove ${esc(e.title)}">${esc(e.title)}<small>${scDate(e.date)}</small><span aria-hidden="true">✕</span></button>`).join('')
    : '<span class="muted">No events chosen: the shock uses only the countries cut in the next step.</span>';
  $('#sc-ev-clear').hidden = !evs.length;
  renderScSel();
}

function runShock() {
  return withBusy($('#sc-form .go'), async () => {
    const years = [...SCY].map(Number).sort(), sel = [...SCSEL].map(([code, name]) => ({ code, name })), evs = EVS.filter(e => SCEV.has(e.id));
    if (!sel.length && !evs.length) throw new Error('Choose at least one real event or one exporting country to cut: tick an event, search for a country or pick a group.');
    if (!years.length) throw new Error('Pick at least one year.');
    const red = $('#sc-red').value / 100, surge = $('#sc-surge').value / 100, newlinks = $('#sc-new').checked;
    const [res, sens] = await Promise.all([
      api('scenario', { years, countries: sel.map(c => ({ code: c.code, reduction: red })), events: evs.map(e => e.id), surge, newlinks }),
      api('sensitivity', { years, mode: 'node', surge, newlinks, top: 15, focus_k: 10 }).catch(e => ({ error: e.message }))]);
    SC = { sel, red, evs, res: res.results, sens: sens.results || null, sensErr: sens.error || '' };
    const ys = Object.keys(SC.res).sort(); scYear = ys.at(-1); scBt = scRealBase = null;
    $('#sc-out').hidden = false;
    seg('#sc-year', ys.map(y => ({ v: y, label: y })), scYear, y => { scYear = y; renderShockYear(); });
    renderShock(); $('#sc-out').scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
}

/* ---------- headline: per-year cards, eras, cross-year charts ---------- */
function renderShock() {
  const R = SC.res, ys = Object.keys(R).sort();
  const applied = new Set(ys.flatMap(y => R[y].events || [])), ran = applied.size ? SC.evs.filter(e => applied.has(e.id)) : SC.evs, manual = scManual();
  $('#sc-ev-run').hidden = !ran.length;
  $('#sc-ev-run').innerHTML = ran.length ? `<span class="lbl">Events in this run</span>${ran.map(e => `${scDate(e.date)} · ${esc(e.title)}`).join('; ')}${manual ? `; plus ${esc(manual)}` : ''}.` : '';
  $('#sc-cards').innerHTML = ys.map(y => { const d = R[y], cut = d.cut || [], lo = d.local || {}, ot = d.others || {};
    if (!cut.length && !(d.events || []).length) return `<div class="stat"><div class="k">${y}</div><div class="v good">no change</div><div class="d">None of the chosen countries exported in ${y}, so there is nothing to lose.</div></div>`;
    const share = cut.length ? cut.reduce((s, c) => s + c.export_share, 0) : d.removed_share ?? 0, who = scList(cut.map(c => c.name)), bad = d.residual_unmet > 5;
    let what = `${esc(who)} supplied ${fmt(share, 1)}% of all flow.`;
    if (SC.evs.length) { const full = cut.filter(c => !c.partial).map(c => c.name);
      what = `If ${esc(scEvWho(SC.evs))} ${SC.evs.length === 1 ? 'hits' : 'hit'} the ${y} network${full.length ? ` and ${esc(scList(full))} ${full.length === 1 ? 'is' : 'are'} cut` : ''}, the affected routes carried ${fmt(share, 1)}% of world flow.`; }
    return `<div class="stat"><div class="k">${y}</div><div class="v ${bad ? 'bad' : 'good'}">${fmt(d.direct_unmet, 1)}% → ${fmt(d.residual_unmet, 1)}%</div>
      <div class="d">global demand unmet, before → after the market adjusts. ${what}</div>
      <div class="split"><div><span>${SC.evs.length ? `${fmt(lo.customers ?? 0, 0)} buyers on the affected routes` : `Their ${fmt(lo.customers ?? 0, 0)} customers`}</span><b class="${(lo.unmet_pct ?? 0) > 5 ? 'bad' : 'good'}">${fmt(lo.unmet_pct ?? 0, 1)}% unmet</b><small>${fmt(lo.short ?? 0, 0)} short by over 10%</small></div>
      <div><span>The other ${fmt(ot.countries ?? 0, 0)} importers</span><b class="${(ot.unmet_pct ?? 0) > 2 ? 'bad' : 'good'}">${fmt(ot.unmet_pct ?? 0, 1)}% unmet</b><small>${fmt(ot.short ?? 0, 0)} short by over 10%</small></div></div>
      <div class="d">Other exporters replaced <b>${fmt(d.recovered_pct ?? 0, 0)}%</b> of the lost oil.</div></div>`; }).join('');
  renderScEras(R, ys);
  draw('sc-chart', { type: 'bar', data: { labels: ys, datasets: [
    { label: 'Before the market adjusts', backgroundColor: '#ef6b5b', borderRadius: 3, data: ys.map(y => R[y].direct_unmet) },
    { label: 'After the market adjusts', backgroundColor: '#45c0d0', borderRadius: 3, data: ys.map(y => R[y].residual_unmet) }] },
    options: { scales: { y: { title: { display: true, text: '% of global demand unmet' }, beginAtZero: true } } } });
  draw('sc-chart-lr', { type: 'bar', data: { labels: ys, datasets: [
    { label: SC.evs.length ? 'Buyers on the affected routes' : 'Customers of the cut countries', backgroundColor: '#f2a33a', borderRadius: 3, data: ys.map(y => R[y].local?.unmet_pct ?? 0) },
    { label: 'All other importers', backgroundColor: '#b79cf2', borderRadius: 3, data: ys.map(y => R[y].others?.unmet_pct ?? 0) }] },
    options: { scales: { y: { title: { display: true, text: '% of demand still unmet after adjusting' }, beginAtZero: true } } } });
  renderShockYear(); renderScReal();
}

/* ---------- eras: before the fighting, after it, and over the whole period ---------- */
function renderScEras(R, ys) {
  const clause = scClause('the network'), cust = scCust();
  let pairs = [...ERAS, OVERALL].map(e => ({ id: e.id, label: e.label, a: String(e.years[0]), b: String(e.years[1]) })).filter(p => R[p.a] && R[p.b]);
  if (!pairs.some(p => p.id === 'all') && ys.length > 1 && !pairs.some(p => p.a === ys[0] && p.b === ys.at(-1)))
    pairs.push({ id: 'all', label: 'First to last year chosen', a: ys[0], b: ys.at(-1) });
  if (!pairs.length) { $('#sc-eras').innerHTML = '<p class="hint">Pick at least two years (for example 2021 and 2022, 2023 and 2024, or 2021 and 2024) to compare how exposed the world was before and after the fighting.</p>'; return; }
  const delta = p => R[p.b].residual_unmet - R[p.a].residual_unmet;
  const verdict = p => { const d = delta(p), ra = R[p.a], rb = R[p.b], t = scTrend(d);
    const head = t === 'bad' ? `More exposed in ${p.b} than in ${p.a}` : t === 'good' ? `Less exposed in ${p.b} than in ${p.a}` : `About as exposed in ${p.b} as in ${p.a}`;
    return { t, head, body: `${fmt(ra.residual_unmet, 1)}% of world demand stays unmet in ${p.a} versus ${fmt(rb.residual_unmet, 1)}% in ${p.b}. ${cust[0].toUpperCase() + cust.slice(1)}: ${fmt(ra.local?.unmet_pct ?? 0, 1)}% → ${fmt(rb.local?.unmet_pct ?? 0, 1)}% unmet. Other exporters replaced ${fmt(ra.recovered_pct ?? 0, 0)}% of the lost oil in ${p.a} and ${fmt(rb.recovered_pct ?? 0, 0)}% in ${p.b}.` }; };
  const pre = pairs.find(p => p.id === 'pre'), post = pairs.find(p => p.id === 'post'), all = pairs.find(p => p.id === 'all');
  // overall verdict
  let head, body, cls;
  if (all) { const v = verdict(all), d = delta(all); cls = v.t;
    head = `If ${clause}, the world is ${d > .3 ? `more exposed in ${all.b} than in ${all.a}` : d < -.3 ? `less exposed in ${all.b} than in ${all.a}` : `about as exposed in ${all.b} as in ${all.a}`}`;
    body = `Over ${all.id === 'all' && all.label === 'Overall' ? 'the four years' : `${all.a}–${all.b}`}, unmet demand moved ${scSigned(d)} points (${fmt(R[all.a].residual_unmet, 1)}% → ${fmt(R[all.b].residual_unmet, 1)}%).`;
    if (pre && post) { const dp = delta(pre), dq = delta(post); body += ` Before the fighting (${pre.a}→${pre.b}) it moved ${scSigned(dp)} points; after it began (${post.a}→${post.b}), ${scSigned(dq)} points${Math.abs(dq - dp) > .3 ? dq > dp ? ': the exposure grew faster once the fighting began.' : ': the exposure grew more slowly (or shrank faster) once the fighting began.' : ': a similar trend in both periods.'}`; } }
  else { const p = pre || post; cls = verdict(p).t; head = `If ${clause}: ${verdict(p).head.toLowerCase()}`; body = `Only the ${p.id === 'pre' ? 'before-the-fighting' : 'after-the-fighting'} years were chosen; add the other period or 2021 and 2024 for the overall change.`; }
  const card = p => { const v = verdict(p), a = R[p.a], b = R[p.b];
    return `<div class="era ${v.t}"><h3>${esc(p.label)} <small>${p.a} → ${p.b}</small></h3><b class="vd">${esc(v.head)}</b><p>${v.body}</p>
      <table><tr><th></th><th>${p.a}</th><th>${p.b}</th><th>Change</th></tr>${SC_METRICS.map(m => { const x = m.get(a), y = m.get(b);
        return `<tr><td>${typeof m.k === 'function' ? m.k() : m.k}</td><td>${fmt(x, 1)}%</td><td>${fmt(y, 1)}%</td><td>${scDelta(x, y, m.hb)}</td></tr>`; }).join('')}</table></div>`; };
  $('#sc-eras').innerHTML = `<div class="insight ${cls}"><b>${esc(head)}</b><p>${body}</p></div><div class="eras">${pairs.map(card).join('')}</div>`;
}

/* ---------- per-year panels: importers, who fills the gap, spillover, sensitivity ---------- */
function renderShockYear() {
  $$('#scenario .sc-yr').forEach(e => e.textContent = scYear);
  renderShockBars(); renderScSens();
}

/* ---------- prediction vs. reality: the shock replayed against a later year's real network ---------- */
function renderScReal() {
  const el = $('#sc-real'), froms = Object.keys(SC.res).filter(y => Object.keys(SC.res[y].backtest || {}).length).sort();
  charts['sc-real-imp']?.destroy(); delete charts['sc-real-imp'];
  el.hidden = false;
  const lead = `<h2>Prediction vs. what actually happened</h2>
    <p class="hint">The data is yearly, so “what actually happened” is the real trade network of a later year compared with the year the shock is applied to; real-time tracking is not possible with this data. Real numbers also contain changes in demand, prices and other events, so differences are not model errors alone.</p>`;
  if (!froms.length) { el.innerHTML = lead + '<p class="hint">No later year exists to compare against. Run the shock for an earlier year as well to see the comparison.</p>'; return; }
  if (!froms.includes(scRealBase)) scRealBase = froms.includes(String(SC.evs[0]?.test_year)) ? String(SC.evs[0].test_year) : froms[0];
  const by = scRealBase, bts = SC.res[by].backtest, later = Object.keys(bts).sort();
  const head = lead + `<div class="toolbar tight"><div class="field"><span class="lbl">Shock applied to</span><div class="seg" id="sc-real-from"></div></div></div>`;
  if (!later.includes(scBt)) scBt = later.at(-1);
  const b = bts[scBt], c = b.cut, p = b.predicted, a = b.actual, ag = b.agreement || {};
  const note = SC.evs.length ? 'The real data already contains the chosen events, so the right-hand side shows how those routes really fared.'
    : 'The real world did not actually cut these exporters, so reality shows what happened to the same routes anyway.';
  const verdict = (x, y, hb) => { const d = y - x; return Math.abs(d) < .05 ? 'matches' : (d > 0) === hb ? 'model too pessimistic' : 'model too optimistic'; };
  const ROWS = [['direct_unmet', 'Unmet demand before the market adjusts', false], ['residual_unmet', 'Unmet demand after the market adjusts', false],
    ['customers_unmet', `Unmet demand of ${scCust()}`, false], ['others_unmet', 'Unmet demand of all other importers', false],
    ['retained', 'Oil still delivered overall', true], ['recovered_pct', 'Lost oil replaced by other exporters', true]];
  const col = (title, key, extra) => `<div class="rc-col"><h3>${title}</h3>${extra}${ROWS.map(([k, label, hb]) => `<div class="rc-row"><span>${label}</span><b>${fmt(b[key][k], 1)}%</b>${key === 'actual' ? `<span class="rc-d">${scDelta(p[k], a[k], hb)}<small>${verdict(p[k], a[k], hb)}</small></span>` : ''}</div>`).join('')}</div>`;
  const exp = c.per_exporter || [], imps = b.importers || [], sups = b.suppliers || [];
  const corr = ag.importer_corr == null ? 'There are too few customers to compare predicted and real shortfalls' : `Predicted and real shortfalls correlate at r = ${fmt(ag.importer_corr, 2)}`,
    mae = ag.importer_mae == null ? '' : `, differing by ${fmt(ag.importer_mae, 1)} percentage points on average (weighted by demand)`,
    ov = ag.supplier_top ? `; ${ag.supplier_overlap} of the model’s ${ag.supplier_top} biggest gap-fillers were among the 5 exporters that really grew most` : '';
  el.innerHTML = head + `<div class="toolbar tight"><div class="field"><span class="lbl">Compare ${by} with</span><div class="seg" id="sc-real-to"></div></div></div>
    <p class="hint">${note} Total world flow was ${scSigned(b.volume_change_pct)}% in ${scBt} compared with ${by}.</p>
    <div class="rc-cols">
      ${col('Model predicted', 'predicted', `<div class="rc-cut"><span>Volume lost on the shocked routes</span><b>${fmt(c.modelled_loss_pct, 1)}%</b><small>${vol(c.modelled_loss)} of ${vol(c.baseline)} ${UNIT.label}</small></div>`)}
      ${col('Reality', 'actual', `<div class="rc-cut"><span>Volume really lost on the same routes</span><b>${fmt(c.actual_loss_pct, 1)}%</b><small>${vol(c.actual)} of ${vol(c.baseline)} ${UNIT.label} remained in ${scBt}</small></div>`)}
    </div>
    <p class="insight rc-agree">${corr}${mae}${ov}.</p>
    ${exp.length ? `<h3 class="sub">Cut exporters: modelled vs. real loss</h3><div class="scroll"><table><tr><th>Exporter</th><th>Base volume (${UNIT.label})</th><th>Modelled loss</th><th>Real loss</th><th>Real volume in ${scBt} (${UNIT.label})</th></tr>${exp.map(e => `<tr><td>${esc(e.name)}</td><td>${vol(e.baseline)}</td><td>${fmt(e.modelled_loss_pct, 1)}%</td><td>${fmt(e.actual_loss_pct, 1)}%</td><td>${vol(e.actual)}</td></tr>`).join('')}</table></div>` : ''}
    ${imps.length ? `<h3 class="sub">Importers: predicted vs. real shortfall</h3><p class="hint">● marks importers that bought directly from the cut countries. Real shortfall is demand that ${scBt} imports did not cover.</p><div class="chart tall"><canvas id="sc-real-imp"></canvas></div>` : ''}
    <h3 class="sub">Who filled the gap: predicted vs. real</h3>
    ${sups.length ? `<div class="scroll"><table><tr><th>Exporter</th><th>Model: extra (${UNIT.label})</th><th>Model rank</th><th>Reality: extra (${UNIT.label})</th><th>Real rank</th></tr>${sups.map(s => `<tr class="${s.predicted_rank && s.actual_rank ? 'rc-hit' : ''}"><td>${esc(s.name)}${s.predicted_rank && s.actual_rank ? ' ✓' : ''}</td><td>${vol(s.predicted_extra)} <small>${scSigned(s.predicted_extra_pct)}%</small></td><td>${s.predicted_rank ? '#' + s.predicted_rank : '–'}</td><td>${vol(s.actual_extra)} <small>${scSigned(s.actual_extra_pct)}%</small></td><td>${s.actual_rank ? '#' + s.actual_rank : '–'}</td></tr>`).join('')}</table></div><p class="hint">✓ = named by the model and among the real top 5 gainers. Ranks cover the top 5 of each list; “–” means not in it.</p>` : '<p class="hint">Neither the model nor the real data shows an exporter outside the cut group gaining volume.</p>'}`;
  seg('#sc-real-from', froms.map(y => ({ v: y, label: y })), by, y => { scRealBase = y; scBt = null; renderScReal(); });
  seg('#sc-real-to', later.map(y => ({ v: y, label: y })), scBt, y => { scBt = y; renderScReal(); });
  if (imps.length) draw('sc-real-imp', { type: 'bar', data: { labels: imps.map(i => i.customer ? i.name + ' ●' : i.name), datasets: [
    { label: 'Predicted shortfall', backgroundColor: '#45c0d0', borderRadius: 3, data: imps.map(i => i.predicted_pct) },
    { label: `Real shortfall in ${scBt}`, backgroundColor: '#f2a33a', borderRadius: 3, data: imps.map(i => i.actual_pct) }] },
    options: { indexAxis: 'y', scales: { x: { beginAtZero: true, max: 100, title: { display: true, text: '% of the importer’s base-year demand' } } } } });
}
function renderShockBars() {
  const d = SC.res[scYear]; if (!d) return;
  const top = [...d.countries].sort((a, b) => b[$('#sc-sort').value] - a[$('#sc-sort').value]).slice(0, 15);
  draw('sc-chart2', { type: 'bar', data: { labels: top.map(c => c.customer ? c.name + ' ●' : c.name), datasets: [
    { label: 'Share of demand lost at first', backgroundColor: '#ef6b5b', borderRadius: 3, data: top.map(c => c.direct_pct) },
    { label: 'Still unmet after the market adjusts', backgroundColor: '#45c0d0', borderRadius: 3, data: top.map(c => c.residual_pct) }] },
    options: { indexAxis: 'y', scales: { x: { max: 100, title: { display: true, text: '% of the importer’s demand' } } } } });
  $('#sc-sup').innerHTML = d.suppliers.length ? `<table><tr><th>Exporter (${scYear})</th><th>Extra volume (${UNIT.label})</th><th>Increase over usual exports</th></tr>` +
    d.suppliers.map(s => `<tr><td>${esc(s.name)}</td><td>${vol(s.extra)}</td><td>${fmt(s.extra_pct, 1)}%</td></tr>`).join('') + '</table>' : '<p class="hint">No exporter increased its volume under these settings.</p>';
  const sp = d.spillover || [];
  $('#sc-spill').innerHTML = sp.length ? `<table><tr><th>Importer (${scYear})</th><th>Demand (${UNIT.label})</th><th>Still unmet after adjusting</th></tr>` +
    sp.map(s => `<tr><td>${esc(s.name)}</td><td>${vol(s.demand)}</td><td>${fmt(s.residual_pct, 1)}%</td></tr>`).join('') + '</table>' : '<p class="hint">No importer outside the cut countries’ customer base is short of oil in this year.</p>';
}

/* ---------- sensitivity: who is most exposed when big exporters disappear ---------- */
function renderScSens() {
  const S = SC.sens, d = S && S[scYear], imps = d?.importers || [], ok = !!imps.length;
  $('#sc-sens-body').hidden = !ok;
  $('#sc-sens-msg').hidden = ok;
  if (!ok) { charts['sc-sens-chart']?.destroy(); charts['sc-sens-cmp']?.destroy();
    $('#sc-sens-msg').textContent = SC.sensErr ? 'The sensitivity analysis could not be computed: ' + SC.sensErr : 'No sensitivity results are available for this year.'; return; }
  draw('sc-sens-chart', { type: 'bar', data: { labels: imps.map(c => c.name), datasets: [
    { label: 'Average shortfall over the 10 biggest exporters removed one at a time', backgroundColor: '#f2a33a', borderRadius: 3, data: imps.map(c => c.mean_unmet) },
    { label: 'Worst single case', backgroundColor: '#ef6b5b', borderRadius: 3, data: imps.map(c => c.worst_unmet) }] },
    options: { indexAxis: 'y', scales: { x: { beginAtZero: true, max: 100, title: { display: true, text: '% of the importer’s demand left unmet' } } } } });
  $('#sc-sens-table').innerHTML = `<table><tr><th>Importer (${scYear})</th><th>Demand (${UNIT.label})</th><th>Average shortfall</th><th>Worst case</th><th>…caused by losing</th></tr>` +
    imps.map(c => `<tr><td>${esc(c.name)}</td><td>${vol(c.demand)}</td><td>${fmt(c.mean_unmet, 1)}%</td><td>${fmt(c.worst_unmet, 1)}%</td><td>${esc(c.worst_exporter)}</td></tr>`).join('') + '</table>';
  renderScSensCmp();
}
function renderScSensCmp() {
  const S = SC.sens, ys = Object.keys(S).filter(y => S[y]?.importers?.length).sort(), rows = {};
  ys.forEach(y => S[y].importers.forEach(c => { (rows[c.code] ||= { name: c.name, by: {} }).by[y] = c.mean_unmet; }));
  const list = Object.entries(rows).map(([code, r]) => ({ code, ...r, peak: Math.max(...Object.values(r.by)) })).sort((a, b) => b.peak - a.peak).slice(0, 12);
  draw('sc-sens-cmp', { type: 'bar', data: { labels: list.map(r => r.name), datasets: ys.map(y => ({ label: y, backgroundColor: yc(y), borderRadius: 2, data: list.map(r => r.by[y] ?? null) })) },
    options: { scales: { y: { beginAtZero: true, title: { display: true, text: 'Average shortfall (%)' } } } } });
  // who became more / less sensitive in each era (countries ranked in both years only)
  const pairs = [...ERAS, OVERALL].map(e => ({ label: e.label, a: String(e.years[0]), b: String(e.years[1]) })).filter(p => ys.includes(p.a) && ys.includes(p.b));
  $('#sc-sens-eras').innerHTML = pairs.length ? '<ul>' + pairs.map(p => {
    const diffs = Object.values(rows).filter(r => r.by[p.a] != null && r.by[p.b] != null).map(r => ({ name: r.name, d: r.by[p.b] - r.by[p.a] })).sort((x, y) => y.d - x.d);
    const up = diffs[0], dn = diffs.at(-1), parts = [];
    if (up && up.d > .3) parts.push(`more sensitive: <b>${esc(up.name)}</b> (${scSigned(up.d)} pts)`);
    if (dn && dn.d < -.3) parts.push(`less sensitive: <b>${esc(dn.name)}</b> (${scSigned(dn.d)} pts)`);
    return `<li><b>${esc(p.label)} (${p.a}→${p.b}):</b> ${parts.length ? parts.join(' · ') : 'no clear change among the most exposed importers'}</li>`; }).join('') + '</ul>'
    : '<p class="hint">Run at least two years (such as 2021 and 2022) to see who became more or less sensitive.</p>';
}
