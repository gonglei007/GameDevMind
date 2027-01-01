const $ = id => document.getElementById(id);
const directions = {U:-11, D:11, L:-1, R:1};
const arrows = {U:'↑',D:'↓',L:'←',R:'→'};

async function start() {
  const response = await fetch('level.json');
  if (!response.ok) throw Error('Missing map');
  const {grid, radius, profiles} = await response.json();
  const map = grid.join('');
  const origin = map.indexOf('S'), port = map.indexOf('G'), lamp = map.indexOf('B');
  const lessons = [['open',16,'初航'],['open',12,'潮紧'],['narrow',18,'绕行']];
  let active, position, lit, ended, path, visited;
  const tiles = [...map].map(() => $('chart').appendChild(document.createElement('div')));
  const canPass = profile => profile.gap > 2 * radius;
  const usable = (p, profile) => map[p] && map[p] !== '#' && (map[p] !== 'X' || canPass(profile));

  // The map has a closed border. Returning via a previous tile with the lamp is legal.
  function shortest(profile) {
    const queue = [[origin, false, 0]], seen = new Set();
    for (const [p, held, steps] of queue) {
      if (held && p === port) return steps;
      const id = p * 2 + Number(held);
      if (seen.has(id)) continue;
      seen.add(id);
      for (const delta of Object.values(directions)) {
        const next = p + delta;
        if (usable(next, profile)) queue.push([next, held || next === lamp, steps + 1]);
      }
    }
    return Infinity;
  }

  function paint(message) {
    const pass = canPass(active);
    for (let i=0; i<map.length; ++i) {
      const tile = tiles[i], mark = map[i];
      const ground = {'#':'rock', B: lit ? '' : 'goal', X: pass ? 'gate' : 'gate tight',
        F:'fork', G:'port'}[mark] || '';
      tile.className = 'tile ' + ground + (i === position ? ' boat' : visited.has(i) && !ground ? ' visited' : '');
      tile.textContent = i === position ? '▲' : ({B:lit ? '' : '灯', X:'闸', G:'港', F:'岔'})[mark] || '';
    }
    $('chart').setAttribute('aria-label', '船在第' + (Math.floor(position/11)+1) + '行第' + (position%11+1)
      + '列，灯在第2行第5列，港在第4行第10列。' + (pass ? '闸可通行。' : '闸太窄。'));
    $('task').textContent = ended ? (lit && position === port ? '已携灯回港' : '步数用尽') : lit ? '带灯回港' : '先取灯，再回港';
    $('remaining').textContent = '余 ' + (active.limit - path.length) + ' 步';
    $('message').textContent = message;
    $('trail').textContent = '航迹　' + (path.map(key=>arrows[key]).join(' ') || '尚未出发');
    document.querySelectorAll('[data-dir]').forEach(b=>b.disabled=ended);
  }

  function move(key) {
    if (ended) return;
    const next = position + directions[key];
    if (!usable(next,active)) {
      paint(map[next] === 'X' ? '闸窄，船身过不去。改走东侧水道。' : '碰到堤岸，未扣步数。');
      return;
    }
    position = next;
    path.push(key);
    visited.add(next);
    const pickup = !lit && next === lamp;
    lit ||= pickup;
    let message = lit ? '灯已上船，向港口航行。' : '灯在北岸，港口在东侧。';
    if (next === port && lit) {
      ended = true;
      message = '完成航程，共走 ' + path.length + ' 步。';
    } else if (path.length === active.limit) {
      ended = true;
      message = lit ? '取到灯了，但没能回港。' : '还没取到灯，请重新出航。';
    } else if (next === port) message = '空船进港不算完成，请折返取灯。';
    else if (pickup) message = '已经取灯。回头或继续走，港口在东侧。';
    else if (!lit && map[next] === 'F') {
      message = active.curtain ? '帆布挡住了岔口的视线。' : '从岔口向北能看到灯。';
      if (active.id === 0) message += '向上走两步取灯。';
    }
    paint(message);
  }

  function preview() {
    const profile = profiles.find(p=>p.gap === Number($('gate').value) && p.curtain === $('screen').checked);
    const limit = $('budget').valueAsNumber;
    const min = shortest(profile);
    const issue = !Number.isInteger(limit) || limit < 10 || limit > 22 ? '请填 10 到 22 的整数。'
      : limit < min ? '少 ' + (min-limit) + ' 步，不能应用。' : '可应用，余量 ' + (limit-min) + ' 步。';
    $('apply').disabled = !Number.isInteger(limit) || limit < min || limit > 22;
    $('preview').textContent = (canPass(profile) ? '可过闸' : '需绕行') + ' · '
      + (profile.curtain ? '灯被遮挡' : '能看到灯') + ' · 最短 ' + min + ' 步。' + issue;
    return {...profile, limit, id:-1, name:'自定'};
  }

  function discard() {
    $('gate').value = String(active.gap);
    $('screen').checked = active.curtain;
    $('budget').value = active.limit;
    preview();
  }

  function launch(config) {
    active = config;
    $('review').href='margin.html';
    $('review').textContent='看航迹余量与闸口剖面 →';
    position = origin;
    path = [];
    visited = new Set([origin]);
    lit = ended = false;
    document.querySelectorAll('[data-id]').forEach(b=>b.setAttribute('aria-pressed',Number(b.dataset.id)===active.id));
    $('active').textContent = active.name + ' · 闸宽 ' + active.gap.toFixed(2) + ' 米 · '
      + (active.curtain ? '有帆布' : '无帆布') + ' · 船宽 0.72 米';
    discard();
    paint(active.id===0 ? '向右走三步到岔口，再看北岸。' : '从西向东出发。先取灯，再回港。');
  }
  function lesson(i) {
    const [profile,limit,name] = lessons[i];
    launch({...profiles.find(p=>p.id===profile),limit,name,id:i});
  }

  for (const b of document.querySelectorAll('[data-id]')) b.onclick = () => lesson(Number(b.dataset.id));
  for (const b of document.querySelectorAll('[data-dir]')) b.onclick = () => move(b.dataset.dir);
  document.addEventListener('keydown', e=>{
    const key = {ArrowLeft:'L',ArrowUp:'U',ArrowDown:'D',ArrowRight:'R'}[e.key];
    if (!key || e.ctrlKey || e.altKey || e.metaKey || e.target.matches('input,select')) return;
    e.preventDefault();
    if (!e.repeat) move(key);
  });
  $('reset').onclick = () => launch(active);
  $('discard').onclick = discard;
  for (const id of ['gate','screen','budget']) $(id).oninput = preview;
  $('apply').onclick = () => {
    const config = preview();
    if ($('apply').disabled) return;
    launch(config);
    document.querySelector('details').open = false;
    $('reset').focus();
  };
  const replay=Tide.query({grid,radius,profiles},new URLSearchParams(location.search));
  if(replay){
    launch({...profiles.find(p=>p.id===replay.profile),limit:replay.budget,id:-1,name:'航迹回放'});
    for(const key of Tide.tracks[replay.track].slice(0,replay.step))move(key);
    $('review').href='margin.html?'+Tide.encode(replay);
    $('review').textContent='回看带入的航迹 →';
  }else lesson(0);
}
start().then(()=>{
  const game=document.querySelector('main');
  game.inert=false;
  game.setAttribute('aria-busy','false');
  $('loading').hidden=true;
}).catch(()=>{
  $('loading').textContent='航道未载入，请通过 HTTP 打开演练。';
});
