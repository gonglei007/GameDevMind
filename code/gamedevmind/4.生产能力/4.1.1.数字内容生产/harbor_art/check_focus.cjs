const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const model=require('./focus-model.js');
const art=require('./focus-art.js');

function check(write=false) {
  const {high,low,wide,trim}=model.presets;
  const results=[high,low,wide,trim].map(p=>model.measure(p).visible.toFixed(1));
  assert.deepEqual(results,['33.3','16.8','0.0','8.9']);
  let count=0;
  for(const sides of [6,8])for(const rows of [270,540])
    for(const height of [.38,.68,.92])for(const extra of [0,.24,.60]){
      let last=Infinity;
      for(let angle=0;angle<=60;angle++){
        const p={sides,rows,height,extra,angle};
        const m=model.measure(p);
        // Independently project the glass base and front eave edge, then clip.
        const depth=r=>r*Math.cos(Math.PI/sides);
        const up=(y,r)=>y*Math.cos(m.a)-depth(r)*Math.sin(m.a);
        const expected=Math.max(0,up(height,.78+extra)-up(0,.78))*rows/9;
        assert.ok(Math.abs(m.visible-expected)<1e-9);
        assert.ok(m.visible<=last && m.visible<=m.full);
        if(!angle) assert.ok(Math.abs(m.visible-height*rows/9)<1e-9);
        last=m.visible;
        count++;
      }
    }
  const diagrams={section:art.section(high),front:art.front(high),wide:art.front(wide),trim:art.front(trim)};
  for(const [key,svg] of Object.entries(diagrams)){
    const file=path.join(__dirname,'focus-'+key+'.svg');
    assert.doesNotMatch(svg,/NaN|Infinity|undefined/);
    if(write) fs.writeFileSync(file,svg);
    assert.equal(fs.readFileSync(file,'utf8').replaceAll('\r',''),svg);
  }
  return count;
}
if(require.main===module) console.log(check(process.argv.includes('--write'))+' projections and 4 diagrams passed');
module.exports=check;
