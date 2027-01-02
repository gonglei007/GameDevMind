const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const m=require('./cohort-model.js');
const art=require('./cohort-art.js');

function check(write=false) {
  const saved=JSON.parse(fs.readFileSync(path.join(__dirname,'cohort-replay.json'),'utf8'));
  assert.deepEqual(m.checkpoints(),saved);
  assert.ok(m.matches(saved));
  for(const seen of [false,true]) {
    const rows=m.roster(seen);
    assert.deepEqual(rows.map(g=>[g.back,g.n]),seen?[[4,8],[6,6]]:[[4,10],[7,10]]);
    assert.equal(rows[1].rows.find(p=>p.id==='B7').included,!seen);
    if (seen) assert.equal(rows[1].ad,null);
  }
  for(let hour=48;hour<=72;hour++) {
    const state=m.timeline(hour);
    assert.equal(state.events[0].counted,false);
    assert.equal(state.events[0].receivedNow,hour>=50);
    assert.equal(state.back,hour<52?6:7);
    assert.equal(state.net,hour<54?1800:900);
  }
  for(let w=0;w<=100;w++) {
    for(const extra of [false,true]) {
      const result=m.mix(w,extra);
      const expected=extra?25-.375*w:-25+.125*w;
      assert.equal(m.percent(result.diff),expected);
      assert.equal(result.diff>0,extra && w<=66);
      assert.equal(result.arms[1].back,extra?8:7);
    }
  }
  const figures={people:art.roster(false),time:art.timeline(52),mix:art.mix(50,false),extra:art.mix(50,true)};
  for(const [name,svg] of Object.entries(figures)) {
    const file=path.join(__dirname,'cohort-'+name+'.svg');
    if(write) fs.writeFileSync(file,svg);
    assert.equal(fs.readFileSync(file,'utf8').replaceAll('\r\n','\n'),svg);
  }
}
module.exports=check;
if(require.main===module) check(process.argv.includes('--write'));
