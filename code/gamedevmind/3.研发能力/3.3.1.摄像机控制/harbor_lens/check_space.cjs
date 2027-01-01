'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const G = require('./geometry.js');
const F = require('./figures.js');
const read = name => fs.readFileSync(path.join(__dirname,name),'utf8').replaceAll('\r\n','\n');

function check(write=false) {
  const csv=read('frames/track.csv');
  const data=G.parse(csv);
  assert.throws(()=>G.parse(csv.replace('blend,12,','blend,13,')));
  const options=G.defaults, lens=G.lens(options);
  let maxError=0;
  for(const mode of G.modes) {
    const rows=G.replay(data.blend,options,mode);
    for(const r of rows) {
      const original=data[mode][r.frame];
      for(const k of ['arm','ray','ball','x','z']) {
        const calculated=k==='z'?-r.d:(r[k]??-1);
        const error=Math.abs(calculated-original[k]);
        assert.ok(error<.00001,mode+' frame '+r.frame+' '+k+' error '+error);
        maxError=Math.max(maxError,error);
      }
      assert.equal(r.clearance<0,!!original.overlap);
    }
  }
  // At a diagonal corner the square expansion would report a false positive.
  assert.equal(G.entry(1.1,0,0,.3),null);
  assert.ok(Math.abs(G.entry(1,0,0,.5)-.62)<1e-9);
  assert.equal(G.entry(0,0,0,0),.7);
  assert.equal(G.entry(-1,0,0,.5),G.entry(1,0,0,.5));
  const baseline=G.replay(data.blend);
  const arm=(i,params)=>G.replay(data.blend,{...options,...params})[i].arm.toFixed(3);
  assert.equal(arm(12,{wall:.5}),'5.207');
  assert.equal(arm(12,{fov:90}),'2.885');
  assert.equal(arm(25,{wait:.3}),'3.084');
  assert.equal(arm(25,{}),'3.674');
  assert.equal(arm(40,{wait:.3}),arm(40,{}));
  for(const wall of [-2,-.5,0,.5,2]) for(const fov of [30,60,90])
    for(const near of [.15,.3,.5]) for(const wait of [0,.1,.3]) {
      const rows=G.replay(data.blend,{wall,fov,near,wait});
      for(const [i,r] of rows.entries()) {
        assert.ok(r.arm>0 && r.arm<=r.cap && r.cap<=r.length);
        assert.ok(r.clearance>=-1e-9);
        if(i && i!==40) assert.ok(r.arm<=rows[i-1].arm+4/30+1e-8);
        if(r.ball!==null) {
          const t=r.ball/r.length;
          const gap=Math.hypot(Math.max(0,Math.abs(r.focus+t*r.dx-wall)-.7),Math.max(0,Math.abs(t*5-3.65)-.15));
          assert.ok(Math.abs(gap-G.lens({fov,near}).radius)<1e-7);
        }
      }
    }
  const diagrams={
    'shoulder.svg':F.plan(baseline[12],options,lens),
    'corner.svg':F.triangle(options,lens),
    'recovery.svg':F.history(baseline,25)
  };
  for(const [name,svg] of Object.entries(diagrams)) {
    if(write) fs.writeFileSync(path.join(__dirname,name),svg+'\n');
    assert.equal(read(name),svg+'\n',name+' changed. Inspect before regenerating.');
  }
  return maxError;
}
if(require.main===module) console.log('147 poses, 135 settings, 3 diagrams. Max error (m)',check(process.argv.includes('--write')));
module.exports=check;
