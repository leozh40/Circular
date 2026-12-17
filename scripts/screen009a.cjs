// Deterministic review of source annotations. Only the Python driver can export training rows.
const fields = 'id country project supplier recipient linked original material activity role evidence locator url'.split(' ');
const primary = new Set(['reuse', 'feedstock', 'processing']);
const excluded = new Set(['planned', 'research', 'prevention', 'fuel', 'heat_power', 'water']);
const pending = new Set(['shipment', 'uncertain', 'rights_hold']);

function parse(text) {
  const [header, ...lines] = text.trimEnd().split(/\r?\n/);
  if (header !== fields.join('\t') || !lines.length) throw Error('Invalid batch header or empty file');
  return lines.map(line => {
    const values = line.split('\t');
    if (values.length !== fields.length) throw Error('Invalid field count');
    const r = Object.fromEntries(fields.map((k, i) => [k, values[i].trim()]));
    if (fields.some(k => k !== 'linked' && !r[k]) || !/^[a-z][a-z0-9_-]+$/.test(r.id)
        || !/^[A-Z]{2}$/.test(r.country) || !/^https:\/\/[a-z0-9.-]+\/\S+$/i.test(r.url)
        || !(primary.has(r.role) || excluded.has(r.role) || pending.has(r.role))) {
      throw Error('Invalid annotation ' + r.id);
    }
    return r;
  });
}

const norm = s => s.normalize('NFKC').toLowerCase().trim().replace(/[\s_]+/g, ' ');
const key = s => norm(s).normalize('NFKD').replace(/\p{M}/gu, '')
  .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
function party(s) {
  const name = key(s).replace(/( (limited|ltd|llc|gmbh|inc|corp|corporation|co|plc|bv))+$/, '');
  // Include the parent for a recurring corporate family with several regional divisions.
  if (name.startsWith('saint gobain ')) return 'saint gobain';
  return /^(|nd|na|n a|unnamed\b.*|unknown|not disclosed|not named)$/.test(name) ? '' : name;
}
function documentKey(url) {
  // Ignore fragments and all query parameters, conservatively grouping shared endpoints.
  return norm(url.split(/[?#]/)[0]).replace(/^https?:\/\/(www\.)?/, '').replace(/\/+$/, '');
}
function identities(r) {
  const keys = new Set();
  const project = key(r.project || '');
  if (project) keys.add('project:' + project);
  const urls = [r.url, r.alternate_url, ...(r.sources || []), ...(r.references || []).flatMap(x => [x.url, ...(x.urls || [])])];
  for (const url of urls) if (url) keys.add('source:' + documentKey(url));
  const names = [r.supplier, r.recipient, r.company, r.name, ...(r.linked || '').split(';')];
  for (const name of names) if (name && party(name)) keys.add('party:' + party(name));
  return keys;
}

function screen(input, history, flags = []) {
  const unique = new Map();
  for (const r of input) {
    const previous = unique.get(r.id);
    if (previous && JSON.stringify(r) !== JSON.stringify(previous)) throw Error('Conflicting ID ' + r.id);
    unique.set(r.id, r);
  }
  const rows = [...unique.values()].sort((a, b) => a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
  const prior = new Map();
  for (const r of history) {
    for (const k of identities(r)) {
      if (!prior.has(k)) prior.set(k, new Set());
      prior.get(k).add(r.id);
    }
  }
  // Shared parties (in either role), projects and documents form transitive blocks.
  const parent = new Map(), owner = new Map();
  function root(id) {
    while (parent.get(id) !== id) id = parent.get(id);
    return id;
  }
  const reasons = new Map();
  for (const r of rows) {
    parent.set(r.id, r.id);
    const matches = new Set();
    for (const k of identities(r)) {
      if (prior.has(k)) for (const id of prior.get(k)) matches.add(k + ' / ' + id);
      if (!owner.has(k)) owner.set(k, r.id);
      const a = root(r.id), b = root(owner.get(k));
      parent.set(a < b ? b : a, a < b ? a : b);
    }
    reasons.set(r.id, matches);
  }
  for (const f of flags) reasons.get(f.id).add(f.reasons.join(', ') + ' / ' + f.prior_id);
  const blocked = new Map();
  for (const r of rows) {
    const group = root(r.id);
    if (!blocked.has(group)) blocked.set(group, new Set());
    for (const reason of reasons.get(r.id)) blocked.get(group).add(reason);
  }

  const questions = new Map(), claims = new Map(), review = [];
  const counts = {raw: input.length, repeatedIds: input.length - rows.length,
    excluded: 0, pending: 0, overlap: 0, duplicates: 0, eligibleLinks: 0};
  for (const r of rows) {
    const component = root(r.id);
    const conflicts = [...blocked.get(component)].sort();
    const project = key(r.project), material = norm(r.material), activity = norm(r.activity);
    if (!project || !material || !activity) throw Error('Empty key ' + r.id);
    const question = JSON.stringify([project, material]);
    const claim = JSON.stringify([question, activity]);
    let status;
    if (excluded.has(r.role)) status = 'excluded';
    else if (pending.has(r.role)) status = 'pending';
    else if (!primary.has(r.role)) throw Error('Unreviewed role ' + r.role);
    else if (conflicts.length) status = 'overlap';
    else if (claims.has(claim)) status = 'duplicates';
    else status = 'eligibleLinks';
    counts[status]++;
    review.push({...r, component, status, conflicts, duplicateOf: claims.get(claim) || ''});
    if (status === 'eligibleLinks' || status === 'duplicates') {
      if (!claims.has(claim)) claims.set(claim, r.id);
      if (!questions.has(question)) questions.set(question, {
        component, project: r.project, material, activities: [], records: []});
      const q = questions.get(question);
      q.records.push(r.id);
      if (!q.activities.includes(activity)) q.activities.push(activity);
      q.activities.sort();
    }
  }
  const candidates = [...questions.values()];
  counts.questions = candidates.length;
  counts.components = new Set(candidates.map(r => r.component)).size;
  counts.materials = new Set(candidates.map(r => r.material)).size;
  counts.projects = new Set(candidates.map(r => r.project)).size;
  counts.documents = new Set(rows.map(r => documentKey(r.url))).size;
  return {counts, candidates, review};
}
function summary(result, baseline, historyRows) {
  const gains = new Map();
  for (const q of result.candidates) {
    for (const label of q.activities) gains.set(label, (gains.get(label) || 0) + 1);
  }
  const coverage = [...new Set([...Object.keys(baseline), ...gains.keys()])].sort()
    .map(activity => ({activity, before: baseline[activity] || 0, additional: gains.get(activity) || 0}));
  return {
    historyRows, ...result.counts, activities: gains.size,
    singletonActivitiesReached: coverage.filter(r => r.before === 1 && r.additional > 0).length,
    newActivities: coverage.filter(r => !r.before).length,
    coverage
  };
}

module.exports = {parse, screen, summary};
if (require.main === module) {
  const {input, history, flags, baseline} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
  const result = screen(parse(input), history, flags);
  const report = summary(result, baseline, history.length);
  process.stdout.write(JSON.stringify({...result, report}));
}
