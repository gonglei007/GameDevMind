const labs = [...document.querySelectorAll('article')];
const filters = [...document.querySelectorAll('.filters button')];
const search = document.querySelector('#query');
const params = new URLSearchParams(location.search);
let group = filters.find(button => button.value === params.get('group'))?.value || '';
search.value = params.get('q') || '';

function render() {
  const terms = search.value.toLowerCase().trim().split(/\s+/);
  let count = 0;
  for (const button of filters) {
    button.setAttribute('aria-pressed', String(button.value === group));
  }
  for (const lab of labs) {
    const text = (lab.textContent + ' ' + lab.dataset.keywords).toLowerCase();
    lab.hidden = (group && lab.dataset.group !== group) || !terms.every(term => text.includes(term));
    if (!lab.hidden) count++;
  }
  document.querySelector('#count').textContent = '显示 ' + count + ' / ' + labs.length + ' 个实验';
  document.querySelector('#empty').hidden = count !== 0;
}

// Keep filtered views shareable and restore them with the browser Back button.
function update() {
  render();
  const url = new URL(location.href);
  url.hash = '';
  for (const [key, value] of [['group', group], ['q', search.value.trim()]]) {
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
  }
  history.replaceState(null, '', url);
}

for (const button of filters) {
  button.addEventListener('click', () => {
    group = button.value;
    update();
  });
}
search.addEventListener('input', update);
document.querySelector('#clear').addEventListener('click', () => {
  group = search.value = '';
  update();
  search.focus();
});
document.querySelector('.tools').hidden = false;
render();
