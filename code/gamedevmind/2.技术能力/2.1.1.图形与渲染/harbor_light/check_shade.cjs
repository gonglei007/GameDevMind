const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {light,ground,initial,compare}=require('./shading.js');
const art=require('./diagrams.js');

function check(write=false) {
  const figures={
    'incidence.svg':art.incidence(60,true),
    'transfer.svg':art.transfer(ground,true),
    'depth-gap.svg':art.depth(initial)
  };
  for (const [name,svg] of Object.entries(figures)) {
    assert.doesNotMatch(svg,/NaN|Infinity/);
    const file=path.join(__dirname,name);
    if(write) fs.writeFileSync(file,svg+'\n');
    assert.equal(fs.readFileSync(file,'utf8').trim(),svg);
  }
  const reference=light(ground,true), shade=light(ground,false);
  assert.deepEqual(reference.raw,[255,254,188]);
  assert.deepEqual(reference.mapped,[203,186,156]);
  assert.deepEqual(shade.raw,[114,112,108]);
  assert.deepEqual(shade.mapped,[106,104,101]);
  assert.throws(()=>light(-10,true));
  assert.throws(()=>compare({...initial,offset:50}));
  let last=light(0,true);
  for (let i=0;i<=900;i++) {
    const l=light(i/10,true), blocked=light(i/10,false);
    assert.deepEqual(blocked.linear,shade.linear);
    for (let ch=0;ch<3;ch++) {
      assert.ok(l.linear[ch]<=last.linear[ch] && l.linear[ch]>=blocked.linear[ch]);
      assert.ok(l.mapped[ch]<=l.raw[ch] && l.mapped[ch]>=0 && l.raw[ch]<=255);
    }
    last=l;
  }
  assert.deepEqual(last.linear,shade.linear);
  let count=0;
  for (const span of [7,14,28,56]) for (const resolution of [512,1024,2048,4096])
    for (const angle of [0,15,45,65,80,85,88]) for (const offset of [-49,-20,0,10,45,49])
      for (const fixed of [0,35,79,80,90]) for(const adaptive of [false,true]) {
        const m=compare({span,resolution,angle,offset,fixed,adaptive});
        // In the light frame the plane through P has normal (-sin θ, cos θ).
        const a=angle*Math.PI/180;
        const gap=(Math.SQRT2*span*1000/resolution)*(offset/100)*Math.sin(a)/Math.cos(a);
        assert.ok(Math.abs(m.delta-gap)<1e-8);
        assert.equal(m.lit,gap<=m.bias);
        assert.equal(m.cast,m.bias<80);
        if(adaptive) assert.ok(m.bias>=15 && m.bias<=150);
        count++;
      }
  for(const [change,lit,cast] of [[{},false,true],[{adaptive:true},true,true],[{fixed:90},true,false],
    [{resolution:4096},true,true],[{span:14},true,true],[{offset:-45},true,true],
    [{angle:85,adaptive:true},true,false],[{resolution:1024,adaptive:true},false,true]]) {
    const r=compare({...initial,...change});
    assert.deepEqual([r.lit,r.cast],[lit,cast]);
  }
  return count;
}
if(require.main===module) console.log(check(process.argv.includes('--write'))+' shadow cases');
module.exports=check;
