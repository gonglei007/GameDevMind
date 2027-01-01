const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const m=require('./controls.js'),art=require('./control-art.js');
function check(write=false){
  const read=file=>fs.readFileSync(path.join(__dirname,file),'utf8').trim().replaceAll('\r','');
  assert.deepEqual(m.events,JSON.parse(read('capture.json')).events_ms);
  const expected=read('records/track.csv').split('\n').slice(1);
  const actual=[];
  for(const hz of [30,60,120]){
    const {rows,recorded}=m.simulate(m.trial(2,hz));
    assert.ok(recorded);
    for(const r of rows){
      actual.push([hz,r.frame,r.held,r.rise,r.previous,r.until,r.copies,r.pressed.join('|'),
        r.assigned.map(pair=>pair.join('@')).join('|'),r.pending].join(','));
    }
  }
  assert.equal(actual.length,210);
  assert.deepEqual(actual,expected);
  const sample=Object.fromEntries(read('records/devices.csv').split('\n').slice(1).map(l=>l.split(',')));
  const near=(a,b)=>assert.ok(Math.abs(a-b)<.000001,a+' vs '+b);
  for(const key of Object.keys(m.probes)){
    const {distance,out,name}=m.walk(m.stick(key));
    assert.equal(name,key);
    near(distance,sample[key]);
    if(key+'X' in sample){
      near(out[0],sample[key+'X']);near(out[1],sample[key+'Y']);
    }
  }
  const equal=m.simulate(m.trial(2,47));
  assert.equal(equal.recorded,false);
  assert.deepEqual(equal.totals.slice(1),[8,8]);
  assert.deepEqual(equal.copies,[11]);
  assert.equal(equal.target,12);
  for(const hz of [20,30,47,60,120,144])for(const step of [10,20,25,40,50]){
    for(let id=0;id<8;id++){
      const p=m.trial(id,hz,step),{low,high}=m.bounds(p);
      for(const t of [low,p.t,high]){
        const s=m.simulate({...p,t});
        assert.deepEqual(s.rows.flatMap(r=>r.assigned),s.pairs.map(([ms])=>[ms,Math.ceil(ms/step)]));
        assert.equal(s.arrival.frame,Math.ceil(t*hz/1000));
        assert.equal(s.execution.frame,Math.ceil(s.target*step*hz/1000));
        assert.equal(s.rows.at(-1).pending,0);
        if(t!==p.t||step!==20)assert.ok(!s.recorded);
      }
    }
  }
  const half=m.stick('Half');
  near(m.walk({...half,mode:'twice'}).distance,1.5);
  for(const mode of ['unit','cap','radial','twice']){
    for(const [x,y] of [[0,0],[12,16],[36,48],[-100,100],[100,0]]){
      const r=m.walk({...half,x,y,mode});
      assert.ok(r.power<=1&&r.power>=0);
      near(r.out[0]*y,r.out[1]*x);
      if(!x&&!y||x===12&&['radial','twice'].includes(mode)) near(r.power,0);
    }
  }
  for(const [name,svg] of Object.entries({
    'input-early':art.timeline(m.simulate(m.trial(2))),
    'input-pair':art.timeline(m.simulate(m.trial(3,60))),
    'input-half':art.pad(half,m.walk(half))
  })){
    const file=path.join(__dirname,name+'.svg');
    if(write)fs.writeFileSync(file,svg+'\n');
    assert.equal(read(name+'.svg'),svg,name);
  }
  return '210 updates, five movement probes, 720 timing trials and three diagrams OK';
}
module.exports=check;
if(require.main===module)console.log(check(process.argv.includes('--write')));
