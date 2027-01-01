const fs=require('node:fs'), path=require('node:path');
const assert=require('node:assert/strict');
const Arm=require('./arm.js'), art=require('./arm-art.js');

function check(write=false){
  const file=name=>path.join(__dirname,name);
  const read=name=>fs.readFileSync(file(name),'utf8').replaceAll('\r','').trim();
  const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,a+' vs '+b);
  const pose=(mode,extra={})=>({...Arm.defaults,mode,...extra});
  const trials={blend:pose('blend'),ik:pose('ik'),slow:pose('hold'),short:pose('ik',{a:245,b:235})};
  const csv=read('poses.csv').split('\n').slice(1);
  assert.equal(csv.length,305);
  let max=0;
  for(const [id,p] of Object.entries(trials)){
    assert.equal(Arm.reference(p),id);
    for(const r of Arm.turn(p).rows){
      const line=csv.find(l=>l.startsWith(id+','+r.f+',turn,'));
      assert.ok(line,id+' frame '+r.f);
      const cells=line.split(',').map(Number);
      assert.equal(cells[3],Number(r.solved));
      const expected=[cells[5],cells[6],...cells.slice(9,13)];
      [...r.T,...r.E,...r.W].forEach((v,i)=>{
        const delta=Math.abs(v-expected[i]*1000);
        assert.ok(delta<.001,[id,r.f,i,delta].join(' '));
        max=Math.max(max,delta);
      });
    }
  }
  const key=Arm.turn(pose('key'));
  near(key.rows[15].gap,0);
  assert.equal(key.peak.toFixed(2),'22.09');
  assert.equal(Arm.reference(pose('key')),null);
  near(Arm.turn(trials.blend).peak,560-Math.hypot(455,105));
  near(Arm.turn(trials.short).peak,80);
  near(Arm.turn({...trials.short,shift:80}).peak,0);
  near(Arm.turn({...trials.short,shift:100,radius:145}).peak,20);
  near(Arm.turn(trials.slow).peak,210*Math.sin(4*Math.PI/60));
  assert.equal(Arm.turn(trials.slow).over,24);
  for(const a of [220,340,360]) for(const b of [210,300,330])
  for(const shift of [-40,0,120]) for(const radius of [65,105,145])
  for(const mode of Object.keys(Arm.modes)) for(const interval of mode==='hold'?[1,2,5,7,10]:[1]){
    const p={a,b,shift,radius,interval,mode}, s=Arm.turn(p);
    assert.equal(s.count,mode==='ik'?31:mode==='hold'?1+Math.floor(30/interval):0);
    for(const r of s.rows){
      const [x,y]=r.E;
      near(Math.hypot(x-shift,y),a);
      near(Math.hypot(x-r.W[0],y-r.W[1]),b);
      near(Math.hypot(r.T[0]-455,r.T[1]),radius);
      assert.ok(r.gap>=r.lower-1e-7);
      if(r.solved||r.f===15||mode==='key'&&r.f===30) near(r.gap,r.lower);
      if(mode==='hold') assert.deepEqual(r.W,s.rows[r.used-15].W);
    }
  }
  for(const [name,p,f] of [['arcs',trials.blend,30],['limit',trials.short,30],['lag',trials.slow,34]]){
    const svg=art.diagram(p,Arm.turn(p),f);
    if(write) fs.writeFileSync(file(name+'.svg'),svg+'\n');
    assert.equal(read(name+'.svg'),svg,name);
  }
  return {maxDeltaMm:max,extraKeyPeak:key.peak,frames:key.rows.filter(r=>key.peak-r.gap<1e-6).map(r=>r.f),over:key.over};
}
module.exports=check;
if(require.main===module) console.log(check(process.argv.includes('--write')));
