const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const m=require('./spray-model.js'),art=require('./spray-art.js');

function check(write=false){
  const scenes={};
  for(const id of Object.keys(m.trials)){
    const p=m.preset(id);
    assert.equal(m.reference(p),id);
    const s=scenes[id]=m.scene(p);
    assert.equal(s.rows.filter(r=>r.outside).length,id==='close'?136:0);
    for(const r of s.rows){
      assert.ok(r.transmission>=0&&r.transmission<=1);
      const expected=p.late?(p.fog ? .36 : 1):r.layers.reduce((v,l)=>v*(1-l.a),1);
      assert.equal(r.transmission,expected);
    }
  }
  const {small,few,crowd}=scenes;
  const a=small.rows[330],b=few.rows[330];
  assert.deepEqual([a.x,a.y],[620,190]);
  assert.deepEqual(a.layers.map(l=>l.id),[29,63,84]);
  assert.deepEqual(b.layers.map(l=>l.id),[3,8,16]);
  assert.equal(a.transmission,0);
  assert.equal(b.transmission.toFixed(4),'0.8444');
  assert.equal(small.area,few.area);
  assert.equal(small.area*4,crowd.area);
  assert.ok(small.rows[67].through>.99 && few.rows[67].through<.04);
  assert.deepEqual(small.particles.slice(0,24),few.particles);
  for(const ms of [0,250,500,950]){
    const p={...m.defaults,ms,opacity:0,count:128,cm:200};
    assert.equal(m.reference(p),undefined);
    const s=m.scene(p);
    assert.ok(s.rows.every(r=>r.through===1));
    assert.ok(Math.abs(s.particles[0].x-(2.16+.0015*ms))<1e-9);
  }
  for(const [name,svg] of Object.entries({
    'spray-small':art.map(small,330),'spray-few':art.map(few,330),'spray-layers':art.bars(b)
  })){
    const file=path.join(__dirname,name+'.svg');
    if(write) fs.writeFileSync(file,svg+'\n');
    assert.equal(fs.readFileSync(file,'utf8').trim(),svg,name);
  }
  return '7 presets, coverage, transmission and 3 illustrations OK';
}
module.exports=check;
if(require.main===module) console.log(check(process.argv.includes('--write')));
