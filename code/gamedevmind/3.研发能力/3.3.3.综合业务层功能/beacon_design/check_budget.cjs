const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const b=require('./budget-model.js');
const art=require('./budget-art.js');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8').replaceAll('\r','');

function check(write=false){
  const csv=read('beacon.csv');
  assert.equal(b.verify(csv).size,54);
  assert.throws(()=>b.verify(csv.replace('LL,sunk','LL,home')));
  assert.throws(()=>b.verify(csv+csv));
  let count=0;
  for(const map of ['dock','bay','cape']){
    const n=map==='dock'?2:3;
    for(let fuel=n;fuel<=7;fuel++)for(const reef of n===2?[0]:[2,3,4,5,6,7])
      for(let goal=1;goal<=9;goal++){
        const p={map,fuel,reef,goal};
        const v=b.solve(p);
        assert.equal(new Set(v.plans.map(t=>t.keys)).size,2**n);
        let best=-1,pass=0;
        for(const plan of v.plans){
          const r=b.replay(p,plan.keys);
          const home=r.status==='home';
          assert.equal(home,plan.extra<=fuel-n);
          assert.equal(r.score,home?plan.points:0);
          assert.equal(!!r.pass,r.score>=goal);
          assert.equal(r.free,r.oil-(n-r.leg));
          if(home){
            best=Math.max(best,r.score);
            pass+=r.pass;
            assert.equal(r.oil,fuel-n-plan.extra);
          }else if(r.status==='refused'){
            const prior=b.replay(p,r.accepted);
            assert.equal(r.bank,prior.bank);
            assert.equal(r.oil,prior.oil);
          }else{
            assert.equal(r.status,'sunk');
            assert.equal(r.oil,0);
            assert.ok(r.leg<n);
          }
        }
        assert.equal(v.best,best);
        assert.equal(v.pass.length,pass);
        count++;
      }
  }
  const p=b.defaults('bay');
  const winners=reef=>b.solve({...p,reef}).winners.map(t=>t.keys).sort();
  assert.deepEqual(winners(4),['LDL']);
  assert.deepEqual(winners(5),['DLD','LDL']);
  assert.deepEqual(winners(6),['DLD']);
  const figures={sunk:art.map(p,'LL'),home:art.map(p,'LDL'),choice:art.chart(p),tie:art.chart({...p,reef:5})};
  for(const [name,svg] of Object.entries(figures)){
    const file='budget-'+name+'.svg';
    if(write) fs.writeFileSync(path.join(__dirname,file),svg);
    assert.equal(read(file),svg);
  }
  return count;
}
if(require.main===module) console.log(check(process.argv.includes('--write'))+' settings, 54 Unity rows and 4 figures passed');
module.exports=check;
