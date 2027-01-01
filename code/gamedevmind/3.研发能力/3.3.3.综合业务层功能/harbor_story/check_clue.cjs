const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const Clue=require('./clue-model.js'),Art=require('./clue-art.js');
const story=require('./story.json');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8').replaceAll('\r','');

function check(write=false){
  const csv=read('results.csv');
  const rows=Clue.verify(story,csv);
  assert.equal(rows.size,18);
  for(const bad of [csv.replace('LL,1,play','LL,0,play'),csv.replace('值夜簿','别的簿子'),
    csv.replace('。,2','。,3'),csv.split('\n').slice(0,-2).join('\n')]){
    assert.throws(()=>Clue.verify(story,bad));
  }
  const expected=[
    {first:3,second:2,endings:3},{first:0,second:2,endings:2},
    {first:0,second:0,endings:2},{first:0,second:0,endings:0}
  ];
  const nodes=new Map(story.nodes.map(node=>[node.path,node]));
  // Traverse actual choices rather than assuming all paths have two decisions.
  const visit=key=>nodes.get(key).choices.length?
    nodes.get(key).choices.flatMap(c=>visit(key+c.key)):[key];
  const paths=visit('L');
  assert.deepEqual(paths,Object.keys(Clue.routes));
  let checked=0;
  for(const path of paths)for(let book=0;book<4;book++){
    assert.deepEqual(Clue.count(book),expected[book]);
    let known=false;
    for(let step=0;step<path.length;step++){
      const node=nodes.get(path.slice(0,step+1));
      if(node.place.split(' · ')[0]===Clue.places[book]&&book!==3)known=true;
      for(const mode of ['play','skip','reload']){
        const v=Clue.inspect(story,{path,step,book,mode});
        assert.equal(v.read,known);
        assert.equal(v.line,known?node.known:node.line);
        assert.equal(v.original,book===0||book===3);
        if(v.original){
          const row=rows.get([path,Number(known),mode].join(','));
          assert.equal(v.endingLine,row.speech);
          assert.equal(v.cues,Number(row.cues));
        }
        checked++;
      }
    }
  }
  assert.equal(checked,96);
  const state=(path,step,book)=>({path,step,book});
  const figures={
    'clue-reef':Art.map(state('LL',0,0)),
    'clue-missed':Art.map(state('LL',1,1)),
    'clue-pier':Art.graph(state('LDL',1,1)),
    'clue-port':Art.graph(state('LDL',1,2))
  };
  for(const [name,svg] of Object.entries(figures)){
    if(write)fs.writeFileSync(path.join(__dirname,name+'.svg'),svg+'\n');
    assert.equal(read(name+'.svg'),svg+'\n');
  }
  console.log(checked+' scene combinations, 18 archive rows, 4 diagrams passed');
}
module.exports=check;
if(require.main===module)check(process.argv.includes('--write'));
