const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const Probe=require('./probe.js');
const Charts=require('./charts.js');
const file=name=>path.join(__dirname,name);
const read=name=>fs.readFileSync(file(name),'utf8').replace(/\r\n/g,'\n');
const figures={
  'bell-east':Charts.chart(Probe.preset('far'),true),
  'bell-turn':Charts.chart({...Probe.preset('far'),yaw:180},true),
  'bell-step':Charts.graph(1)
};
function check(write=false){
  const csv=read('levels.csv');
  assert.equal(Probe.readArchive(csv).length,7);
  for(const bad of [csv.replace('far','right'),csv.replace('0.04419417','0.04419418'),csv.replace('19456','0')]){
    assert.throws(()=>Probe.readArchive(bad));
  }
  const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-12,`${a} != ${b}`);
  const ref=.125/Math.SQRT2;
  let count=0;
  for(let x=-12;x<=12;x++) for(let z=-12;z<=12;z++) for(let yaw=0;yaw<360;yaw+=15){
    const p={...Probe.preset('right'),x,z,yaw};
    const m=Probe.measure(p), reverse=Probe.measure({...p,yaw:yaw+180});
    close(m.left,reverse.right);
    close(m.right,reverse.left);
    const d=Math.sqrt(x*x+z*z);
    const expected=d<=1?1:d>=11?0:1-(d-1)*.1;
    close(Math.hypot(m.left,m.right),ref*expected);
    close(Probe.measure({...p,spatial:false}).right,.0625);
    assert.deepEqual(Charts.position(180+11*x,158-11*z),{x,z});
    count++;
  }
  for(let i=0;i<=5;i++){
    const [a,b]=Probe.compare(i);
    close(a.right,ref*(.5-i*.1));
    close(b.right,ref*(.5-i*.05));
  }
  for(const [name,svg] of Object.entries(figures)){
    if(write)fs.writeFileSync(file(name+'.svg'),svg+'\n');
    assert.equal(read(name+'.svg'),svg+'\n');
  }
  console.log(count+' positions and headings, 6 paired distances, 7 Unity rows, 3 diagrams passed');
}
module.exports=check;
if(require.main===module)check(process.argv.includes('--write'));
