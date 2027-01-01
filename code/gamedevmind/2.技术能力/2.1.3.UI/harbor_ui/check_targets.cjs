const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const m=require('./targets-model.js'),art=require('./targets-art.js');
function check(write=false){
  const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8').replaceAll('\r','').trim();
  assert.equal(read('hits.csv'),['stage,hit,focus,launches,cancels',...m.sequence()].join('\n'));
  assert.deepEqual(m.probe(m.stages.fading),{hit:'Cancel',focus:'Cancel',action:null});
  for(const alpha of [0,50,100])for(const block of [false,true]){
    for(const launch of [false,true])for(const cancel of [false,true]){
      const result=m.probe({...m.stages.fading,alpha,block,cancel,launch});
      assert.equal(result.hit,block?'Cancel':'Launch');
      assert.equal(result.focus,'Cancel');
      assert.equal(result.action,block?(cancel?'Cancel':null):(launch?'Launch':null));
    }
  }
  for(const [width,font,left,right,threshold,size,pair] of [
    [320,16,0,0,366,254,false],[365,16,0,0,366,299,false],[366,16,0,0,366,144,true],
    [390,16,0,0,366,156,true],[390,24,0,0,548,292,false],[390,16,28,28,390,144,true],
    [390,16,29,28,391,299,false],[390,16,8,0,366,156,true]
  ]){
    const d=m.layout({...m.defaults,width,font,left,right});
    assert.deepEqual([d.threshold,d.size,d.pair],[threshold,size,pair]);
  }
  assert.equal(m.layout({...m.defaults,width:320,fixed:true}).short,23);
  assert.equal(m.layout({...m.defaults,width:300,font:24,left:48,right:48}).short,62);
  for(let width=300;width<=460;width++)for(let font=14;font<=24;font++){
    for(const [left,right] of [[0,0],[8,8],[29,28],[48,0],[48,48]]){
      const d=m.layout({...m.defaults,width,font,left,right});
      assert.equal(d.positions[1]+d.size+d.right+d.edge,width);
      assert.equal(d.pair,width>=d.threshold);
      assert.ok(d.size>0);
      if(d.pair) assert.equal(d.positions[1]-d.positions[0]-d.size,d.gap);
    }
  }
  for(const [name,svg] of Object.entries({
    'route-wide':art.plan(m.defaults),
    'route-narrow':art.plan({...m.defaults,width:320}),
    'route-layer':art.layers(m.stages.fading)
  })){
    const file=path.join(__dirname,name+'.svg');
    if(write) fs.writeFileSync(file,svg+'\n');
    assert.equal(read(name+'.svg'),svg,name);
  }
  return '8855 layout cases, 24 layer combinations, 4 Unity rows and 3 diagrams OK';
}
module.exports=check;
if(require.main===module)console.log(check(process.argv.includes('--write')));
