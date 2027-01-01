const el=id=>document.getElementById(id);
async function start(){
  const response=await fetch('story.json');
  if(!response.ok)throw Error('missing story');
  const story=await response.json();
  let state=Clue.parse(new URLSearchParams(location.search)), archive, failed=false;
  function buttons(group,values,onSelect){
    for(const [key,title] of Object.entries(values)){
      const button=document.createElement('button');
      button.id=group+'-'+key;
      button.textContent=title;
      button.onclick=()=>{onSelect(key);render();};
      el(group).append(button);
    }
  }
  function mark(group,key){
    for(const b of el(group).children)b.setAttribute('aria-pressed',String(b.id===group+'-'+key));
  }
  function draw(id,svg,label){
    el(id).innerHTML=svg;
    el(id).setAttribute('aria-label',label);
  }
  const place=key=>{state.book=Number(key);};
  buttons('locations',Clue.places,place);
  buttons('compare',Clue.places,place);
  buttons('routes',Clue.routes,path=>{
    state.path=path;
    state.step=Math.min(state.step,path.length-1);
  });
  buttons('steps',['暗礁','东堤','结尾'],key=>{state.step=Number(key);});
  buttons('modes',Clue.modes,key=>{state.mode=key;});
  el('book').oninput=()=>{place(el('book').value);render();};
  el('map').onclick=e=>{
    const box=el('map').getBoundingClientRect();
    place(Math.max(0,Math.min(2,Math.floor(3*(e.clientX-box.left)/box.width))));
    render();
  };
  el('reset').onclick=()=>{state={...Clue.defaults};render();};

  function render(){
    const {path,book,step,mode}=state;
    const v=Clue.inspect(story,state);
    const {node,cover,read}=v;
    el('steps-1').textContent=path==='LL'?'搁浅':'东堤';
    el('steps-2').hidden=path==='LL';
    mark('steps',step);
    mark('routes',path);
    mark('locations',book);
    mark('compare',book);
    mark('modes',mode);
    el('book').value=book;
    el('when').textContent=Clue.places[book];
    el('book').setAttribute('aria-valuetext',Clue.places[book]);
    draw('map',ClueArt.map(state),Clue.routes[path]+'，'+node.place+'，'+(read?'已查簿':'未查簿'));
    el('where').textContent=node.place+' · '+(read?'已查簿':'未查簿');
    el('fact').textContent=read?story.clue:'两短只报方位。你还没有读到今夜的过礁名单。';
    el('speech').textContent=node.speaker+'　“'+v.line+'”';
    const next=node.choices.find(c=>c.key===path[step+1]);
    el('task').textContent=next?'下一步 · '+next.text+'。'+next.note:'任务 · '+node.task;
    el('why').textContent=book===3?'这条读法只靠港规和眼前的危险。':
      !v.endingRead?'这条船会在暗礁搁浅，走不到查簿处。':
      !read?'线索还没出现，不能用来解释这一幕的决定。':
      book===2?'到港才翻簿，只能重新理解已经发生的事。':
      book===1?'到东堤才翻簿，可以影响第二次决定。':
      '你知道她为何着急，仍不知道是谁吹了哨。';
    el('try').hidden=!v.original;
    el('try').href='index.html?rehearse='+node.path+'&read='+Number(read);
    el('scope').textContent=v.original?'试演从当前节点的对白开始，独立于原试玩进度。':
      '移簿是假设改稿。选「暗礁」或「不查簿」可试演原剧本。';
    const counts=`做第一次决定前，${cover.first} / 3 条航线已查簿。到东堤做第二次决定前，${cover.second} / 2 条已查簿。到结尾，${cover.endings} / 3 条已查簿。`;
    draw('graph',ClueArt.graph(state),counts);
    el('coverage').textContent=counts;
    const key=[path,Number(v.endingRead),mode].join(',');
    const row=v.original&&archive?.get(key);
    el('source').textContent=row?'Unity 留档 · '+key:!v.original?'移簿推演 · 无对应实测':
      failed?'留档缺失或与剧本不符 · 仅作推演':'正在核对留档';
    el('ending').textContent=(row?row.task:v.end.task)+'。阿禾说“'+(row?row.speech:v.endingLine)+'”';
    el('cue').textContent=(row?'实测':'预计')+'有效通知 '+(row?row.cues:v.cues)+' 次。'+
      (mode==='play'?'每次提交后的演出只计一次。':mode==='skip'?'跳过演出仍保留任务。':'重新绑定任务，旧回调不再生效。');
  }
  render();
  el('lab').hidden=false;
  el('loading').hidden=true;
  try{
    const csv=await fetch('results.csv');
    if(!csv.ok)throw Error('missing capture');
    archive=Clue.verify(story,await csv.text());
  }catch{failed=true;}
  render();
}
start().catch(()=>{el('loading').textContent='剧本未载入，请通过 HTTP 打开。';});
