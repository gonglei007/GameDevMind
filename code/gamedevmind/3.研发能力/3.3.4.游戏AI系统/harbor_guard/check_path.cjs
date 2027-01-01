const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {search, board, cells, xy, mud} = require('./search.js');
const draw = require('./map.js');
const file = name => path.join(__dirname, name);

// Independent all-pairs oracle, including asymmetric entry costs.
function distances(map, unit) {
  const d = cells.map(i => cells.map(j => {
    if (map.walls.has(i) || map.walls.has(j)) return Infinity;
    if (i === j) return 0;
    const adjacent = Math.abs(i-j) === 5 || (Math.abs(i-j) === 1 && Math.floor(i/5) === Math.floor(j/5));
    return adjacent ? (!unit && j === mud ? map.weight : 1) : Infinity;
  }));
  for (const k of cells) for (const i of cells) for (const j of cells)
    d[i][j] = Math.min(d[i][j], d[i][k] + d[k][j]);
  return d;
}

function check(write = false) {
  let maps = 0, moves = 0;
  for (const walls of [[], [8], [3,8,13], [0,2,5,12], [1,5,9,13]]) {
    for (let price = 1; price <= 9; price++) {
      const map = board(price, walls);
      const hops = distances(map, true), cost = distances(map, false);
      for (const start of cells) for (const goal of cells) {
        if (map.walls.has(start) || map.walls.has(goal)) continue;
        maps++;
        for (const mode of ['bfs','cost','star']) {
          const r = search({...map,start,goal}, mode);
          const steps = r.route.length ? r.route.length - 1 : Infinity;
          if (mode === 'bfs') assert.equal(steps, hops[start][goal]);
          else assert.equal(r.cost, cost[start][goal]);
          assert.equal(r.frames.length, r.count + 1);
          if (!r.route.length) {
            assert.equal(r.cost, Infinity);
            assert.equal(r.frames.at(-1).open.size, 0);
            continue;
          }
          assert.equal(r.route[0], start);
          assert.equal(r.route.at(-1), goal);
          let spent = 0;
          for (const [k, j] of r.route.slice(1).entries()) {
            assert.equal(hops[r.route[k]][j], 1);
            spent += j === mud ? price : 1;
          }
          assert.equal(spent, r.cost);
        }
      }
    }
  }
  for (const mode of ['bfs','cost','star']) {
    const map = board(), result = search(map, mode);
    assert.deepEqual([result.route.length - 1,result.cost,result.count],
      {bfs:[2,6,6],cost:[4,4,14],star:[4,4,9]}[mode]);
    const svg = draw(map,result.frames.at(-1)) + '\n';
    const target = file('route-' + mode + '.svg');
    if (write) fs.writeFileSync(target, svg);
    assert.equal(fs.readFileSync(target,'utf8').replace(/\r\n/g,'\n'), svg);
  }
  assert.throws(() => search(board(0),'star'));
  // Reconstruct only the next move, never assume that the actor executes the full path.
  const rows = fs.readFileSync(file('results.csv'),'utf8').trim().split(/\r?\n/).slice(1);
  assert.equal(rows.length,71);
  let last;
  for (const row of rows) {
    const [run,tick,,,box,,lane,,action,x,y] = row.split(',');
    if (tick === '1') last = 6;
    if (action === 'move') {
      assert.ok(Number(lane) > 0);
      const map = {...board(1,box==='1'?[8]:[]),start:last,goal:Number(lane)*5-1};
      assert.deepEqual(xy(search(map,'bfs').route[1]),[Number(x),Number(y)],run+' '+tick);
      moves++;
    }
    last = (Number(y)-1)*5+Number(x)-1;
  }
  assert.ok(moves > 0);
  return {maps,moves};
}
if (require.main === module) console.log(check(process.argv.includes('--write')));
module.exports = check;
