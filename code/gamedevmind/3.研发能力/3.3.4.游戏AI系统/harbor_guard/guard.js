const $ = id => document.getElementById(id);
const buttons = [...document.querySelectorAll('[data-key]')];
const labels = {track:'追踪',search:'搜索',idle:'警戒'};
const names = {aim:'起手',cancel:'取消攻击',hit:'命中',hold:'蓄力',move:'移动',wait:'停步'};
const inputs = {U:'上移',D:'下移',H:'切换帘子',B:'切换箱子','.':'等待'};
let s, recording;
const cells = Array.from({length:18}, ()=>$('grid').appendChild(document.createElement('div')));

function stepToward(lane) {
  const todo = [[s.x,s.y,null]], seen = new Set();
  for (const [x,y,first] of todo) {
    if (x===5 && y===lane) return first;
    const id = x*10+y;
    if (seen.has(id)) continue;
    seen.add(id);
    for (const [u,v] of [[x+1,y],[x,y-1],[x,y+1],[x-1,y]]) {
      if (u<1 || u>5 || v<1 || v>3 || (s.box && u===4 && v===2)) continue;
      todo.push([u,v,first || [u,v]]);
    }
  }
  return null;
}

// Re-evaluate from the root each step. A running wind-up can be interrupted.
function select(...nodes) {
  for (const node of nodes) {
    const action = node();
    if (action) return action;
  }
}

function decide() {
  const ready = !s.closed && s.y===s.known && s.x>=4;
  return select(
    () => {
      if (!s.aim || ready) return;
      s.aim=0;
      return 'cancel';
    },
    () => s.aim ? (--s.aim ? 'hold' : 'hit') : null,
    () => {
      if (!ready) return;
      s.aim=s.delay;
      return 'aim';
    },
    () => {
      if (!s.known) return;
      const p=stepToward(s.known);
      if (!p) return;
      [s.x,s.y]=p;
      return 'move';
    },
    () => 'wait'
  );
}

function advance(key) {
  if (s.action==='hit') return;
  ++s.tick;
  if (key==='U') s.player=Math.max(1,s.player-1);
  if (key==='D') s.player=Math.min(3,s.player+1);
  if (key==='B' && !(s.x===4 && s.y===2)) s.box=!s.box;
  if (key==='H') s.closed=!s.closed;
  if (!s.closed) {
    s.known=s.player;
    s.age=0;
  } else if (s.known && ++s.age>2) s.known=0;
  s.mode=!s.closed ? 'track' : s.known ? 'search' : 'idle';
  s.action=decide();
  const row=document.createElement('li');
  row.textContent=[s.tick,inputs[key],labels[s.mode],names[s.action],'守卫 ('+s.x+','+s.y+')'].join(' · ');
  row.dataset.trace=[s.tick,key,s.player,+s.box,+!s.closed,s.known,s.mode,s.action,s.x,s.y,s.aim].join(',');
  $('trail').prepend(row);
  if ($('trail').children.length>6) $('trail').lastChild.remove();
  render();
}

function render() {
  const end=s.action==='hit';
  $('grid').classList.toggle('cover',s.closed);
  for (let i=0;i<cells.length;++i) {
    const x=i%6+1, y=Math.floor(i/6)+1;
    const kind=x===s.x && y===s.y ? 'guard' : x===6 && y===s.player ? 'player' :
      s.box && x===4 && y===2 ? 'box' : x===5 && y===s.known ? 'mark' : '';
    cells[i].className='cell '+kind;
    cells[i].textContent=({guard:'哨',player:'你',box:'箱',mark:'◎'})[kind] || '';
  }
  $('grid').setAttribute('aria-label','守卫第'+s.x+'列第'+s.y+'行，你在第六列第'+s.player+'行。'+
    (s.box?'第四列第二行有箱。':'无箱。')+(s.closed?'帘已拉下。':'帘已打开。'));
  $('tick').textContent='第 '+s.tick+' 步';
  $('status').textContent=labels[s.mode]+' · '+(s.aim ? '距出手 '+s.aim+' 步' : names[s.action]);
  $('sense').textContent=!s.tick?'尚未观察':s.closed?'帘子遮挡':'看得见你';
  $('memory').textContent=s.known ? '第 '+s.known+' 行 · '+(s.age?s.age+' 步前':'本步'):'无';
  $('action').textContent=names[s.action];
  $('reason').textContent=!s.tick?'连等三步，看守卫何时起手。下一个决定由你来做。':({
    aim:'已经同排且相距不超过两格。现在拉帘或换行，可以打断攻击。',
    hold:'蓄力还没结束。即使只剩一步，也能拉帘或换行。',
    hit:'出手时仍能看见你，且同排在射程内。重开后试试提前打断。',
    cancel:'出手条件已失效。清空倒计时，这一步不再移动。',
    move:s.closed?'失联后最多搜索两步，只靠上次看到的行移动。':'向观察位走一格。即使进入射程，也要下步才会起手。',
    wait:s.known?'已经到达记忆中的观察位，等待新线索。':'没有可用目击记录，留在原地。'
  })[s.action];
  for (const b of buttons) {
    const key=b.dataset.key;
    b.disabled=end || (key==='B' && s.x===4 && s.y===2) ||
      (key==='U' && s.player===1) || (key==='D' && s.player===3);
    if (key==='H') b.textContent=s.closed?'开帘':'拉帘';
    if (key==='B') b.textContent=s.box?'移箱':'放箱';
  }
  $('next').disabled=end || !recording || s.tick>=recording.keys.length;
  $('script').textContent=recording ? '输入序列　'+[...recording.keys].map(k=>inputs[k]).join('、'):'手动操作会退出记录，保留当前局面。';
}

function reset(run=null) {
  recording=run;
  if (run) $('delay').value=String(run.delay);
  s={tick:0,x:2,y:2,player:2,closed:false,box:false,mode:'idle',known:0,age:0,aim:0,delay:Number($('delay').value),action:'wait'};
  $('trail').replaceChildren();
  render();
}

for (const b of buttons) b.onclick=()=>{recording=null;advance(b.dataset.key);};
$('delay').onchange=$('reset').onclick=()=>reset();
document.addEventListener('keydown',e=>{
  if (e.target.matches('select') || e.altKey || e.metaKey || e.ctrlKey) return;
  const key=({ArrowUp:'U',ArrowDown:'D',ArrowRight:'.'})[e.key];
  if (!key) return;
  e.preventDefault();
  if (!e.repeat) buttons.find(b=>b.dataset.key===key).click();
});
reset();
$('load').disabled=true;
fetch('encounters.json').then(r=>r.json()).then(({runs})=>{
  const titles={normal:'标准出手',quick:'缩短前摇',break:'起手后拉帘',blind:'遮挡中换行',detour:'矮箱绕行',clear:'中途移箱',dodge:'最后换行',unseen:'先藏后现',last:'最后拉帘'};
  for (const run of runs) $('run').add(new Option(titles[run.id],run.id));
  $('load').disabled=false;
  $('run').onchange=$('load').onclick=()=>reset(runs[$('run').selectedIndex]);
  $('next').onclick=()=>advance(recording.keys[s.tick]);
  const route = new URLSearchParams(location.search).get('route');
  if (['normal','detour'].includes(route)) {
    $('run').value=route;
    $('run').closest('details').open=true;
    $('load').click();
    $('next').click();
    $('next').click();
  }
}).catch(()=>{$('script').textContent='记录加载失败，请通过 HTTP 打开。';});
