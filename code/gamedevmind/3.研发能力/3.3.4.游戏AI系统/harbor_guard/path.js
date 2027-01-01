'use strict';
const {names, cells, board, search, xy, mud, distance} = Wharf;
const el = id => document.getElementById(id);
let map, mode, result;
const locate = i => '(' + xy(i).join(',') + ')';

function showStep(value) {
  const {frames, route, count, cost} = result;
  const n = Math.min(value, count), frame = frames[n];
  const {current, next, score, g, hops} = frame;
  const done = n === count;
  el('plan').innerHTML = drawWharf(map, frame, done && !route.length);
  el('step').value = n;
  el('progress').textContent = n + ' / ' + count;
  el('back').disabled = n === 0;
  el('next').disabled = el('end').disabled = done;
  for (const i of cells) {
    const state = map.walls.has(i) ? '箱' : i === map.start ? '起点' : i === map.goal ? '终点' : '地面';
    const status = i === current ? '当前' : frame.closed.has(i) ? '已取出' : frame.open.has(i) ? '待选' : '';
    el('tiles').children[i].setAttribute('aria-label', locate(i) + state + (i===mud ? ' 泥地' : '') +
      (status ? ' ' + status + ' ' + score[i] : '') + (!done && i === next ? ' 下一个' : ''));
  }
  let why;
  if (done && !route.length) why = '候选已空，终点不可达。试着移开一只箱子。';
  else if (done) why = '取出终点。从终点沿绿线回溯，共 ' + hops[current] + ' 步，代价 ' + cost +
    '。把进度拉回 1，看看谁会先被取出。';
  else {
    const rule = mode === 'bfs' ? '排在队首，离起点 ' + hops[next] + ' 步' :
      mode === 'cost' ? '已付 g = ' + g[next] :
      '已付 ' + g[next] + ' + 预估 ' + distance(next, map.goal) + ' = ' + score[next];
    why = (n ? '刚取出 ' + locate(current) : '起点入队') + '。下一个 ' + locate(next) + '，' + rule + '。';
    if (frame.open.has(map.goal)) why += '终点已入队，等它被取出。';
  }
  el('why').textContent = why;
}

function recalculate() {
  el('pick').value = mode;
  const blocked = map.walls.has(mud);
  el('price').disabled = blocked;
  el('price').value = map.weight;
  el('fee').textContent = blocked ? '封闭' : map.weight;
  el('tip').textContent = blocked ? '先点 (4,2) 移箱才能改价。' : '起点免费。改图或换算法会跳到新结果。';
  el('mode').textContent = names[mode] + ' · ' + ({bfs:'步数',cost:'已付 g',star:'g + h'})[mode];
  const all = {};
  for (const id of Object.keys(names)) {
    const r = all[id] = search(map, id);
    const button = el(id);
    button.setAttribute('aria-pressed', mode === id);
    const values = [names[id], r.route.length ? r.route.length - 1 : '—', r.route.length ? r.cost : '—', r.count];
    button.replaceChildren(...values.map(v => {
      const span = document.createElement('span');
      span.textContent = v;
      return span;
    }));
  }
  el('lesson').textContent = !all.star.route.length ? '三种搜索都找不到路。取出的是与起点连通的所有格子。' :
    all.bfs.cost > all.star.cost ? '按步数选路要多付 ' + (all.bfs.cost - all.star.cost) + '。点 BFS 和 A* 比一比路线。' :
    '三条路线代价相同。比较取出格数（含起终点），它只反映搜索范围。';
  result = all[mode];
  el('step').max = result.count;
  showStep(result.count);
}

for (const id of Object.keys(names)) {
  const b = document.createElement('button');
  b.id = id;
  b.className = 'compare';
  b.onclick = () => { mode = id; recalculate(); };
  el('methods').append(b);
}
for (const i of cells) {
  const b = document.createElement('button');
  b.onclick = () => {
    const tool = el('brush').value;
    if (i === map.start || i === map.goal) {
      el('why').textContent = '起终点需要分开。请选择其他格子。';
      return;
    }
    if (tool === 'walls') {
      if (!map.walls.delete(i)) map.walls.add(i);
    } else {
      if (map.walls.has(i)) {
        el('why').textContent = '这里有箱子，请先移箱或另选一格。';
        return;
      }
      map[tool] = i;
      el('brush').value = 'walls';
    }
    recalculate();
  };
  el('tiles').append(b);
}
function preset(id) {
  map = id === 'wet' ? board() : board(1, id === 'shut' ? [3,8,13] : id === 'box' ? [8] : []);
  el('brush').value = 'walls';
  mode = id === 'flat' || id === 'box' ? 'bfs' : 'star';
  recalculate();
}
for (const b of el('presets').children) b.onclick = () => preset(b.id);
el('pick').onchange = () => { mode = el('pick').value; recalculate(); };
el('price').oninput = () => { map.weight = Number(el('price').value); recalculate(); };
el('step').oninput = () => showStep(Number(el('step').value));
el('back').onclick = () => showStep(Number(el('step').value) - 1);
el('next').onclick = () => showStep(Number(el('step').value) + 1);
el('end').onclick = () => showStep(result.count);
el('reset').onclick = () => preset('wet');
preset('wet');
