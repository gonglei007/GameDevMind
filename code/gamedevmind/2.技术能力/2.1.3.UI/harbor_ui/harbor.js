// A single leg with a simulated acknowledgement. The timeout never sends a second order.
const byId = id => document.getElementById(id);
const dialog = document.querySelector('dialog');
const start = byId('start'), delay = byId('delay'), statusLine = byId('status');
const light = byId('light'), sail = byId('sail'), lookup = byId('lookup'), again = byId('again');
const tower = byId('tower'), unlit = tower.src;
let fuel, pending, phase, submissions;

function reset() {
  fuel = Number(start.value);
  byId('lab').href = 'targets.html?fuel=' + fuel;
  tower.src = unlit;
  phase = 'ready';
  pending = null;
  submissions = 0;
  byId('fuel').textContent = fuel + ' 格';
  byId('direct').textContent = '耗 1 · 余 ' + (fuel - 1);
  byId('cost').textContent = fuel < 3 ? '耗 3 · 缺 1' : '耗 3 · 余 ' + (fuel - 3);
  byId('hint').textContent = fuel < 3 ? '无法点灯，还差 1 格油。可直航返港。'
    : fuel === 3 ? '点灯会搁浅。抵港才结算暂存分。' : '点灯后仍可直航返港。抵港才结算。';
  byId('count').textContent = '本次提交 0';
  statusLine.textContent = '';
  lookup.hidden = again.hidden = true;
  start.disabled = delay.disabled = sail.disabled = false;
  light.disabled = fuel < 3;
}

function receive(order) {
  if (pending !== order || phase === 'done') return;
  phase = 'done';
  if (order.lit) tower.src = unlit.replace('/unlit.png', '/lit.png');
  statusLine.classList.remove('wait');
  byId('fuel').textContent = order.left + ' 格';
  byId('hint').textContent = '以上选项为出发时的预览。';
  statusLine.textContent = order.left === 0 ? '已点灯，船已搁浅。本局结算 0 分。'
    : (order.lit ? '已点灯，本段暂存 4 分。' : '已直航，本段未点灯。') + '下一段前往东堤。';
  lookup.hidden = true;
  again.hidden = false;
  start.disabled = delay.disabled = false;
  statusLine.focus();
}

function send(lit) {
  if (phase !== 'ready' || (lit && fuel < 3)) return;
  phase = 'pending';
  const order = {lit, left:fuel - (lit ? 3 : 1)};
  pending = order;
  start.disabled = delay.disabled = sail.disabled = light.disabled = true;
  byId('count').textContent = '本次提交 ' + (++submissions);
  statusLine.textContent = '等待确认，余油尚未更新。';
  statusLine.classList.add('wait');
  statusLine.focus();
  setTimeout(() => {
    if (order !== pending || phase !== 'pending') return;
    if (!delay.checked) return receive(order);
    phase = 'unknown';
    statusLine.classList.remove('wait');
    statusLine.textContent = '回执超时，结果未知。请查询原操作。';
    lookup.hidden = false;
    lookup.focus();
  }, 900);
}

start.onchange = reset;
sail.onclick = () => send(false);
light.onclick = () => {
  if (phase !== 'ready') return;
  if (fuel === 3) dialog.showModal();
  else send(true);
};
byId('cancel').onclick = () => dialog.close();
dialog.onclose = () => { if (phase === 'ready') light.focus(); };
byId('accept').onclick = () => { dialog.close(); send(true); };
lookup.onclick = () => { if (phase === 'unknown') receive(pending); };
again.onclick = () => { reset(); sail.focus(); };
const initialFuel = new URLSearchParams(location.search).get('fuel');
if (['2','3','4'].includes(initialFuel)) start.value = initialFuel;
reset();
