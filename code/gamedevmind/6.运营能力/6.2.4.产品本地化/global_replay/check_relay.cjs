const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const m=require('./relay-model.js');
const charts=require('./relay-art.js');

function check(write=false) {
  const saved=JSON.parse(fs.readFileSync(path.join(__dirname,'relay-replay.json'),'utf8'));
  assert.deepEqual(m.replay(),saved);
  assert.ok(m.matches(saved));
  for (const day of [m.autumn,m.spring]) {
    const berlin=day===m.autumn?saved.windows.EU:saved.berlin_spring;
    for (const home of ['EU','JP']) {
      const limits=home==='EU'?berlin:{hours:24};
      for (let t=-20;t<=48;t++) {
        const {open,local,hours,start,end}=m.windowAt(day,home,t);
        assert.equal(local.slice(0,10)===day,open);
        assert.equal(Date.parse(local),Date.parse(day+'T00:00Z')+1800000*t);
        assert.equal(hours,limits.hours);
        assert.equal(m.windowAt(day,home,start).open,true);
        assert.equal(m.windowAt(day,home,end).open,false);
      }
    }
    const wrong=[];
    for (let t=-20;t<=48;t++) {
      const {open,start}=m.windowAt(day,'EU',t);
      if (open!==(start<=t && t<start+48)) wrong.push(t);
    }
    assert.deepEqual(wrong,[44,45]);
  }
  for (const home of ['EU','JP']) {
    for (const market of ['DE','JP']) {
      for (const lang of ['ja','de','en']) {
        const svg=charts.shop(market,lang,home);
        assert.ok(svg.includes(saved.quotes[market][lang].text));
        assert.ok(svg.includes(market==='DE'?'EUR 4.99':'JPY 800'));
        assert.ok(svg.includes(home==='EU'?'还剩 8 小时':'已结束'));
      }
    }
  }
  const figures={
    shop:charts.shop('DE','ja','EU'),autumn:charts.clock(m.autumn,45,true),
    spring:charts.clock(m.spring,45,true),sale:charts.sale(4)
  };
  for (const [name,svg] of Object.entries(figures)) {
    const file=path.join(__dirname,'relay-'+name+'.svg');
    if (write) fs.writeFileSync(file,svg);
    assert.equal(fs.readFileSync(file,'utf8').replaceAll('\r\n','\n'),svg);
  }
}
module.exports=check;
if (require.main===module) check(process.argv.includes('--write'));
