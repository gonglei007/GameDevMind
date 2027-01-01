const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const Tide=require('./margin-model.js'), art=require('./margin-art.js');
const data=require('./level.json');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8').replaceAll('\r','');

// Independent forward search. The same square with and without the lamp is distinct.
function solve(p,open){
  const cells=data.grid.join(''), queue=[[p,false,0]], seen=new Set();
  for(const [pos,lit,n] of queue){
    if(cells[pos]==='G'&&lit)return n;
    const state=2*pos+Number(lit);
    if(seen.has(state))continue;
    seen.add(state);
    for(const offset of [-11,11,-1,1]){
      const to=pos+offset;
      if(cells[to]==='#'||(cells[to]==='X'&&!open))continue;
      queue.push([to,lit||cells[to]==='B',n+1]);
    }
  }
  throw Error('unreachable');
}

function check(write=false){
  const csv=read('results.csv');
  assert.ok(Tide.verify(data,csv));
  assert.throws(()=>Tide.verify(data,csv.replace('screen,1,0','screen,1,1')));
  let count=0;
  for(const {id:profile} of data.profiles){
    const open=['open','screen'].includes(profile);
    const model=Tide.build(data,profile);
    assert.equal(model.routes,open?2:1);
    for(const track of Object.keys(Tide.tracks)){
      for(let budget=12;budget<=22;budget++){
        let last=Infinity;
        for(let step=0;step<=Tide.tracks[track].length;step++){
          const state={profile,track,budget,step};
          const d=Tide.replay(data,state);
          const n=solve(d.here.p,open);
          assert.equal(d.here.margin,budget-step-n);
          assert.ok(d.here.margin<=last);
          last=d.here.margin;
          assert.equal(d.here.margin<0,d.firstLost>=0&&step>=d.firstLost);
          assert.deepEqual(Tide.query(data,new URLSearchParams(Tide.encode(state))),budget<d.min?null:state);
          for(const path of d.options.concat(d.returns,[d.history])){
            for(let i=1;i<path.length;i++){
              assert.ok([1,11].includes(Math.abs(path[i]-path[i-1])));
              assert.notEqual(d.cells[path[i]],'#');
              if(!open)assert.notEqual(d.cells[path[i]],'X');
            }
          }
          count++;
        }
      }
    }
  }
  const snapshot=p=>Tide.replay(data,{...Tide.defaults,...p});
  assert.equal(snapshot({}).firstLost,6);
  assert.equal(snapshot({track:'south'}).firstLost,4);
  assert.equal(snapshot({step:6}).options.length,2);
  const figures={
    'margin-main':art.plan(snapshot({})),
    'margin-south':art.plan(snapshot({track:'south',step:9})),
    'margin-choice':art.plan(snapshot({step:6})),
    'margin-screen':art.section(snapshot({profile:'screen'})),
    'margin-narrow':art.section(snapshot({profile:'narrow'}))
  };
  for(const [name,svg] of Object.entries(figures)){
    if(write)fs.writeFileSync(path.join(__dirname,name+'.svg'),svg+'\n');
    assert.equal(read(name+'.svg'),svg+'\n');
  }
  console.log(count+' states, 4 Unity rows, 5 diagrams passed');
}
module.exports=check;
if(require.main===module)check(process.argv.includes('--write'));
