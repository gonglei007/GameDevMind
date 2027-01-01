// The original story only offers the logbook at L. Later placements are what-if edits.
const Clue=(()=>{
  const places=['暗礁','东堤','港口','不查簿'];
  const routes={LL:'暗礁点灯',LDL:'直航再点灯',LDD:'连续直航'};
  const modes={play:'完整演出',skip:'跳过',reload:'读档'};
  const defaults={path:'LDL',book:0,step:0,mode:'play'};
  function parse(params){
    const path=params.get('path'),book=Number(params.get('book')),step=Number(params.get('step'));
    if(!Object.hasOwn(routes,path)||!Number.isInteger(book)||book<0||book>=places.length||
       !Number.isInteger(step)||step<0||step>=path.length)return {...defaults};
    return {path,book,step,mode:'play'};
  }
  function stages(path,book){
    // LL ends at the reef. Index 1 in that branch does not represent the east pier.
    return [...path].map((_,i)=>({
      key:path.slice(0,i+1),
      read:book===0 || (path!=='LL'&&book!==3&&book<=i),
      decision:i<path.length-1
    }));
  }
  function count(book){
    const paths=Object.keys(routes).map(path=>stages(path,book));
    return {first:paths.filter(p=>p[0].read).length,
      second:paths.filter(p=>p[1].decision&&p[1].read).length,
      endings:paths.filter(p=>p.at(-1).read).length};
  }
  function inspect(story,{path,step,book,mode}){
    const seq=stages(path,book);
    const {key,read,decision}=seq[step];
    const node=story.nodes.find(n=>n.path===key);
    const end=story.nodes.find(n=>n.path===path);
    const endingRead=seq.at(-1).read;
    return {node,read,decision,seq,cover:count(book),line:read?node.known:node.line,
      endingRead,end,endingLine:endingRead?end.known:end.line,
      cues:mode==='play'?path.length-1:0,
      // Even a coincidental match is not evidence for a relocated prop.
      original:book===0||book===3};
  }
  function verify(story,csv){
    const [header,...lines]=csv.trim().split(/\r?\n/);
    if(header!=='path,read,mode,task,line,cues'||lines.length!==18)throw Error('invalid capture');
    const rows=new Map();
    for(const line of lines){
      const [path,flag,mode,task,speech,cues]=line.split(',');
      const key=[path,flag,mode].join(',');
      if(!Object.hasOwn(routes,path)||!['0','1'].includes(flag)||!Object.hasOwn(modes,mode)||rows.has(key))
        throw Error('invalid combination');
      const v=inspect(story,{path,book:flag==='1'?0:3,step:0,mode});
      if(line!==[key,v.end.task,v.endingLine,v.cues].join(','))throw Error('stale capture');
      rows.set(key,{task,speech,cues});
    }
    return rows;
  }
  return {places,routes,modes,defaults,parse,stages,count,inspect,verify};
})();
if(typeof module!=='undefined')module.exports=Clue;
