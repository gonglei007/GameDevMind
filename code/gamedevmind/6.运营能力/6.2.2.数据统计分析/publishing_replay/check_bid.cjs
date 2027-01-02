const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const m=require('./bid-model.js');
const art=require('./bid-art.js');

function check(write=false) {
  const saved=JSON.parse(fs.readFileSync(path.join(__dirname,'bid-replay.json'),'utf8'));
  assert.deepEqual(m.checkpoints(),saved);
  for (let rate=0; rate<=30; rate++) {
    const [a,b]=m.funnel(rate);
    assert.equal(a[3],rate);
    assert.equal(b[3],25);
    if (rate===0) assert.equal(a[4],null);
    else assert.equal(Math.sign(a[4]-b[4]),Math.sign(25-rate));
  }
  for (let cutoff=48; cutoff<=72; cutoff++) {
    for (let window=2; window<=24; window++) {
      const row=m.route(cutoff,window);
      assert.equal(row.owner,cutoff>55?'B':window>=8?'A':'unknown');
      assert.equal(row.opens.reduce((a,b)=>a+b),91);
      assert.equal(row.balances[0]+row.balances[1]+row.other,-300);
    }
  }
  for (const ad of ['A','B']) {
    for (let spend=120;spend<=900;spend+=10) {
      const result=m.cost(ad,spend);
      assert.equal(result.balance,(ad==='A'?240:660)-spend);
      assert.equal(result.roi,result.balance/(spend+120));
    }
  }
  for (let amount=0;amount<=450;amount+=5) {
    const one=m.trial(500,amount), two=m.trial(1000,2*amount);
    assert.equal(one.lift,two.lift);
    assert.equal(Math.sign(one.incremental_roi),Math.sign(180-amount));
  }
  const diagrams={
    funnel:art.funnel(m.funnel(10)),route:art.route(m.route(55,24)),
    cost:art.cost(m.cost('B',600)),lift:art.lift(m.trial(500,225))
  };
  for (const [name,svg] of Object.entries(diagrams)) {
    const file=path.join(__dirname,'bid-'+name+'.svg');
    if (write) fs.writeFileSync(file,svg);
    assert.equal(fs.readFileSync(file,'utf8').replaceAll('\r\n','\n'),svg);
  }
}
module.exports=check;
if (require.main===module) check(process.argv.includes('--write'));
