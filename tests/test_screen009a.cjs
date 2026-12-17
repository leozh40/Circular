const {parse, screen, summary} = require('../scripts/screen009a.cjs');
const fs = require('node:fs');
const root = __dirname + '/../experiments/009a_expansion/';
const batch = fs.readFileSync(root + 'evidence.tsv', 'utf8');
const expected = JSON.parse(fs.readFileSync(root + 'preview.json', 'utf8'));

function check(condition, message) {
  if (!condition) throw Error(message);
}

function rejects(fn, message) {
  try { fn(); } catch { return; }
  throw Error(message);
}

const rows = parse(batch);
check(rows.length === 83, 'Source count');
const a = rows[0];
const b = {...a, id: 'another', url: 'https://other.test/source', original: 'textile remnants'};
const c = {...b, id: 'third', activity: 'textile reuse'};
const once = screen([a, b, c], []);
const replay = screen([c, a, b, a, c, b], []);
check(JSON.stringify(once.candidates) === JSON.stringify(replay.candidates), 'Replay changed data');
check(replay.counts.repeatedIds === 3 && replay.counts.duplicates === 1, 'Repeated evidence');
check(once.candidates.length === 1 && once.candidates[0].activities.length === 2, 'Multiple targets');
check(once.candidates[0].records.length === 3, 'Source provenance');
rejects(() => screen([a, {...a, activity: 'other'}], []), 'Conflicting id accepted');
rejects(() => parse(batch.replace(a.url, '')), 'Blank source accepted');
rejects(() => parse(batch.replace('\tprocessing\t', '\tsynthetic\t')), 'Unreviewed input accepted');

const other = {...b, project: 'Separate', recipient: 'Second', linked: 'Eurotex Ltd'};
const third = {...other, id: 'last', project: 'Third', recipient: 'Third', linked: ''};
const linked = [a, other, third];
for (const prior of [{supplier: 'Eurotex Limited'}, {project: a.project.toUpperCase()},
                     {url: a.url + '#page=2'}, {alternate_url: a.url + '?xyz'},
                     {references: [{urls: [a.url]}]}, {sources: [a.url]}]) {
  check(screen(linked, [{id: 'old', ...prior}]).counts.overlap === 3, 'Transitive leakage');
}
check(screen(linked, [], [{id: a.id, reasons: ['prior report'], prior_id: 'old'}])
  .counts.overlap === 3, 'Additional flags must block linked records');
check(screen([a], [{id: 'old', supplier: 'unnamed', material: a.material}])
  .counts.questions === 1, 'Shared material alone must not exclude');
const held = screen(rows.filter(r => ['uncertain','shipment','research','planned','fuel','prevention']
  .includes(r.role)), []);
check(held.counts.questions === 0, 'Weak or off-task evidence leaked');
const baseline = Object.fromEntries(expected.coverage.filter(r => r.before)
  .map(r => [r.activity, r.before]));
check(Object.keys(baseline).length === 110 && Object.values(baseline).reduce((a,b)=>a+b,0) === 259,
  'Historical activity coverage changed');
check(summary(once, baseline, 0).singletonActivitiesReached === 2, 'Rare activity count');
console.log('009A review checks passed');
