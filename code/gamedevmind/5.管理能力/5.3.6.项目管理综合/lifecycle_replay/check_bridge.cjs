const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const model=require('./bridge-model.js');
const art=require('./bridge-art.js');

function check(write=false){
  const records=require('./bridge-replay.json');
  assert.equal(model.verify(records).size,18);
  assert.throws(()=>model.verify(records.slice(1)));
  const altered=structuredClone(records);
  altered.at(-1).result.check='pending';
  assert.throws(()=>model.verify(altered));
  // Compare the prefix bound with actual shipments, including thresholds above the slider.
  let count=0;
  for(let i=0;i<625;i++){
    const inputs=[0,1,2,3].map(n=>Math.floor(i/5**n)%5);
    for(let rate=1;rate<=3;rate++){
      const min=model.needed(inputs,rate);
      for(let stock=0;stock<=12;stock++){
        const rows=model.calculate(5,[stock,rate,inputs]);
        assert.equal(rows.every(r=>!r.short),stock>=min);
        let left=stock;
        for(const r of rows){
          left+=inputs[r.week-1]-r.shipped;
          assert.equal(left,r.stock);
          assert.equal(r.short+r.shipped,rate);
          assert.ok(left>=0 && (!left||!r.short));
        }
        if(stock<=6) count++;
      }
    }
  }
  for(let i=0;i<3**8;i++){
    const pairs=Array.from({length:8},(_,j)=>'RFX'[Math.floor(i/3**j)%3]).join('');
    const r=model.calculate(2,[pairs]);
    assert.equal(r.slice_trial,pairs.replace(/[^R]/g,'').length>=4);
    assert.ok(r.replayed<=r.cleared && r.cleared<=8);
  }
  for(let budget=10;budget<=24;budget++)for(let cost=2;cost<=6;cost++){
    const r=model.calculate(3,[budget,cost]);
    const can=[1,2,3].filter(n=>6+cost*n<=budget);
    assert.equal(r.levels,can.length);
    assert.equal(r.days_left,can.length?budget-6-can.length*cost:budget);
  }
  const base=model.fresh();
  for(const [name,stage,options] of [
    ['pairs',2,{}],['capacity',3,{}],['early',5,{weeks:[2,1,1,1]}],['late',5,{weeks:[0,0,1,4]}]
  ]){
    const svg=art.render(stage,{...base,...options});
    const file=path.join(__dirname,'bridge-'+name+'.svg');
    if(write) fs.writeFileSync(file,svg);
    assert.doesNotMatch(svg,/NaN|undefined|Infinity/);
    assert.equal(fs.readFileSync(file,'utf8').replaceAll('\r',''),svg);
  }
  return count;
}
if(require.main===module) console.log(check(process.argv.includes('--write'))+' supply settings, 6561 pairs, 75 budgets, 18 reference cases, 4 figures passed');
module.exports=check;
