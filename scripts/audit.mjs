// Save as audit.mjs and run node audit.mjs path/to/fused_triples_aggregated.json
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
const raw=readFileSync(process.argv[2])
const sha=createHash('sha256').update(raw).digest('hex')
if(sha!=='4a3292d1abb7503afecb63a4b325aa0b2f4b965bc0a32ac2233a52564e185bd7')
  throw Error('Source version changed. Inspect before comparing metrics.')
function audit(rows) {
  // Freeze 20% of input labels for later confirmation. Score on 20% development.
  const norm = s => s.toLowerCase().trim().replace(/\s+/g,' ')
  function bucket(s) {
    let h = 2166136261
    for (const c of s) h = Math.imul(h ^ c.codePointAt(0),16777619)
    return (h >>> 0) % 5
  }
  const data = rows.map(r=>({
    x:norm(r.waste), y:norm(r.transformed_resource),
    refs:norm(r.reference).split(/,\s+/).map(s=>s.replace(/_chunk\d+$/,''))
          .filter(s=>/^10\.\d+\//.test(s))
  })).filter(r=>r.x && r.y && r.refs.length)
  const reserved = new Set(data.filter(r=>bucket(r.x)<2).flatMap(r=>r.refs))
  const train = data.filter(r=>bucket(r.x)>=2 && !r.refs.some(d=>reserved.has(d)))
  const dev = data.filter(r=>bucket(r.x)===1)
  function group(a) {
    const m=new Map()
    for(const {x,y} of a){
      if (!m.has(x)) m.set(x,new Set())
      m.get(x).add(y)
    }
    return m
  }
  const T=group(train), D=group(dev)
  if (train.some(r=>D.has(r.x)||r.refs.some(d=>reserved.has(d)))) throw Error('split')
  const freq=new Map()
  for(const ys of T.values()) for(const y of ys) freq.set(y,(freq.get(y)||0)+1)
  const order=(a,b)=>freq.get(b)-freq.get(a)||(a<b?-1:a>b?1:0)
  const popular=[...freq.keys()].sort(order)
  function grams(s){
    s='  '+s+'  '
    return new Set(Array.from({length:s.length-2},(_,i)=>s.slice(i,i+3)))
  }
  const bank=[...T].map(([x,ys])=>[x,grams(x),ys])
  function predict(x){
    const a=grams(x)
    const ranked=bank.map(([w,b,ys])=>{
      let common=0
      for(const g of a) if(b.has(g)) common++
      return [common/(a.size+b.size-common),w,ys]
    }).sort((a,b)=>b[0]-a[0]||(a[1]<b[1]?-1:1))
    const score=new Map()
    for(const [sim,w,ys] of ranked.slice(0,10)){
      if(!sim) break
      for(const y of ys) score.set(y,(score.get(y)||0)+sim/ys.size)
    }
    const best=[...score.keys()].sort((a,b)=>score.get(b)-score.get(a)||order(a,b))
    return [...new Set([...best,...popular.slice(0,5)])].slice(0,5)
  }
  const metrics={popular:[0,0],neighbours:[0,0]}
  let possible=0
  for(const [x,ys] of D){
    possible+=Number([...ys].some(y=>freq.has(y)))
    for(const [key,p] of [['popular',popular.slice(0,5)],['neighbours',predict(x)]]){
      const hits=p.filter(y=>ys.has(y)).length
      metrics[key][0]+=Number(hits>0)
      metrics[key][1]+=hits/ys.size
    }
  }
  for(const v of Object.values(metrics)) v[1]/=D.size
  return {rows:rows.length,wastes:new Set(rows.map(r=>r.waste)).size,
    outputs:new Set(rows.map(r=>r.transformed_resource)).size,
    noReference:rows.filter(r=>!r.reference.trim()).length,
    noProcess:rows.filter(r=>!r.transforming_process.trim()).length,
    exactWoodScraps:rows.filter(r=>r.waste==='wood scraps').length,
    withReferences:data.length,trainRows:train.length,trainInputs:T.size,
    devRows:dev.length,devInputs:D.size,possible,metrics}
}
console.log(JSON.stringify(audit(JSON.parse(raw.toString('utf8'))),null,2))
