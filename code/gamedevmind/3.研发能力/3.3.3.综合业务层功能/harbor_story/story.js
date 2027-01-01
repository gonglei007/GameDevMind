const $ = id => document.getElementById(id);
const slot = 'GameDevMind.harborStory';
const pictures = '../../../4.生产能力/4.1.1.数字内容生产/harbor_art/frames/';
const totals = {
  L: '余油 3 格 · 暂存 2 分',
  LL: '余油 0 格 · 搁浅，结算 0 分',
  LD: '余油 2 格 · 暂存 2 分',
  LDL: '余油 0 格 · 抵港，结算 5 分',
  LDD: '余油 1 格 · 抵港，结算 2 分'
};

async function start() {
  const response = await fetch('story.json');
  if (!response.ok) throw Error('Story unavailable');
  const story = await response.json();
  const nodes = new Map(story.nodes.map(n => [n.path, n]));
  const initial = () => ({version: story.version, path: 'L', read: false});
  let save = initial(), notice = '', generation = 0;
  const params = new URLSearchParams(location.search);
  const preview = nodes.has(params.get('rehearse')) && ['0','1'].includes(params.get('read'));
  if (preview) {
    save.path = params.get('rehearse');
    save.read = params.get('read') === '1';
    notice = '独立试演 · 不覆盖原进度';
    $('original').hidden = false;
  } else try {
    const data = JSON.parse(sessionStorage.getItem(slot));
    if (data && data.version === story.version && nodes.has(data.path) && typeof data.read === 'boolean') {
      save = data;
      notice = '已恢复本标签页的进度';
    } else if (data) notice = '旧记录不兼容，从暗礁开始';
  } catch { notice = '无法读档，从暗礁开始'; }

  function persist() {
    if (preview) {
      // Preserve a rehearsal on refresh without touching the regular save slot.
      history.replaceState(null, '', '?rehearse=' + save.path + '&read=' + Number(save.read));
      return;
    }
    try {
      sessionStorage.setItem(slot, JSON.stringify(save));
      notice = '已保存到本标签页';
    } catch { notice = '无法存档，刷新会丢失进度'; }
  }

  function render(stage, focus = true) {
    const ticket = ++generation;
    const node = nodes.get(save.path);
    $('options').replaceChildren();
    $('tower').src = pictures + (save.path.endsWith('L') && save.path !== 'L' ? 'lit.png' : 'unlit.png');
    $('opening').textContent = story.opening;
    $('record').textContent = save.read ? story.clue : '';
    $('stats').textContent = totals[save.path];
    $('place').textContent = node.place;
    $('task').textContent = '任务 · ' + node.task;
    $('progress').textContent = '航迹　' + [...save.path].map(k => k === 'L' ? '点灯' : '直航').join(' → ');
    $('storage').textContent = notice;
    const path = node.choices.length ? 'LDL' : save.path;
    $('review').href = 'clue.html?' + new URLSearchParams({
      path, book:save.read ? '0' : '3', step:save.path.length-1
    });
    $('review').textContent = node.choices.length ? '试排线索与结局（含剧透） →' : '用这条航线试排线索 →';
    $('beat').textContent = stage === 'beat' ? node.beat : '';
    $('speech').hidden = stage !== 'line';
    $('speaker').textContent = node.speaker;
    $('line').textContent = save.read ? node.known : node.line;
    if (focus) $('place').focus();

    function option(text, action, note, id) {
      const button = document.createElement('button');
      if (id) button.id = id;
      button.textContent = text;
      if (note) {
        const detail = document.createElement('small');
        detail.textContent = note;
        button.append(detail);
      }
      button.onclick = () => { if (ticket === generation) action(); };
      $('options').append(button);
    }

    if (stage === 'intro') {
      option('看这一幕', () => render('beat'));
      option('跳过演出', () => render('line'));
    } else if (stage === 'beat') {
      option('听阿禾说', () => render('line'));
    } else {
      if (save.path === 'L' && !save.read) {
        option('翻看值夜簿', () => {
          save.read = true;
          persist();
          render('line');
          $('record').scrollIntoView({block:'nearest'});
        }, null, 'book');
      }
      for (const choice of node.choices) {
        option(choice.text, () => {
          save.path += choice.key;
          persist();
          render('intro');
        }, choice.note);
      }
      if (!node.choices.length) option('再走一条航线', reset);
    }
  }

  function reset() {
    save = initial();
    persist();
    render('line');
  }
  $('restart').disabled = false;
  $('restart').onclick = reset;
  render('line', false);
}

start().catch(() => {
  $('place').textContent = '剧情未载入，请通过 HTTP 打开样例并刷新。';
});
