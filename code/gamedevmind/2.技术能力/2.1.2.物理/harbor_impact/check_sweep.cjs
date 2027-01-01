const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {initial,sweep,rebound} = require('./model.js');
const {plan,arrows} = require('./draw.js');
const file = name => path.join(__dirname,name);

function check(write=false) {
  const figures = {
    'two.svg':plan({...initial,parts:2},10),
    'three.svg':plan(initial,8),
    'normal.svg':arrows(.5,3)
  };
  for (const [name,svg] of Object.entries(figures)) {
    if (write) fs.writeFileSync(file(name),svg+'\n');
    assert.equal(fs.readFileSync(file(name),'utf8').trim(),svg);
  }
  let count=0;
  for (const wall of [450,900,1000,1050,1400])
    for (const radius of [50,200,300])
      for (const width of [50,100,300])
        for (const duration of [5,10,20,25])
          for (const speed of [0,10,40,65,100,120])
            for (let parts=1;parts<=10;parts++) {
              const p={wall,radius,width,duration,speed,parts};
              const r=sweep(p);
              // Test ball extents against the unexpanded wall.
              const touches=x=>x+radius>=wall && x-radius<=wall+width;
              const inside=r.samples.filter(s=>touches(s.x));
              assert.deepEqual(r.samples.filter(s=>s.inside),inside);
              assert.equal(r.first,inside[0]);
              const reached=r.end+radius>=wall;
              assert.equal(r.entry!==null,reached);
              assert.equal(r.exit!==null,r.end-radius>=wall+width);
              if (reached) {
                assert.ok(Math.abs(speed*r.entry+radius-wall)<1e-8);
                if (r.guaranteed) assert.ok(r.first);
              }
              if (r.exit!==null) assert.ok(Math.abs(speed*r.exit-radius-wall-width)<1e-8);
              count++;
            }
  const r=sweep(initial);
  assert.deepEqual([r.entry,r.exit,r.first],[8,13,undefined]);
  assert.equal(sweep({...initial,parts:2}).first.ms,10);
  assert.equal(sweep({...initial,wall:1050}).first.k,2);
  assert.throws(()=>sweep({...initial,parts:0}));
  assert.throws(()=>sweep({...initial,wall:180}));
  for (let i=0;i<=20;i++) for (let j=2;j<=8;j++) {
    const b=rebound(i/20,j/2);
    assert.ok(b.vx<=0 && b.after<=b.before);
    assert.equal(b.vz,j/2);
    assert.ok(Math.abs(b.before-b.after-16*(1-(i/20)**2))<1e-9);
  }
  const rows=fs.readFileSync(file('results.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(l=>l.split(','));
  assert.equal(rows.length,47);
  const row=(id,k=1)=>rows.find(s=>s[0]===id && Number(s[1])===k).slice(2).map(Number);
  for(const [id,step,,,,,,,hit] of rows) {
    if (['discrete','continuous','substeps'].includes(id)) {
      assert.equal(Number(hit),r.entry*initial.speed/1000);
      const [ms,x,,vx]=row(id,Number(step));
      const moving=id==='discrete'||ms<=r.entry;
      assert.deepEqual([x,vx],moving?[ms/10,100]:[.8,0]);
    }
  }
  for (const [id,e] of [['slide',0],['bounce',.5]]) {
    const b=rebound(e,3);
    [20,b.x,b.z,b.vx,b.vz].forEach((v,k)=>assert.ok(Math.abs(row(id)[k]-v)<1e-6));
  }
  return {count,rows:rows.length};
}
if(require.main===module) console.log(check(process.argv.includes('--write')));
module.exports=check;
