// One-based coordinates in the text, row-major indices internally.
const Wharf = (() => {
  const cells = Array.from({length: 15}, (_, i) => i);
  const names = {bfs: 'BFS', cost: 'Dijkstra', star: 'A*'};
  const xy = i => [i % 5 + 1, Math.floor(i / 5) + 1];
  const distance = (a, b) => Math.abs(a % 5 - b % 5) + Math.abs(Math.floor(a / 5) - Math.floor(b / 5));
  const mud = 8;
  function board(weight = 5, walls = []) {
    return {start: 7, goal: 9, weight, walls: new Set(walls)};
  }
  function search(map, mode) {
    const {start, goal, weight, walls} = map;
    if (!Object.hasOwn(names, mode) || !Number.isInteger(weight) || weight < 1 ||
        !cells.includes(start) || !cells.includes(goal) || walls.has(start) || walls.has(goal))
      throw Error('地图或算法无效');
    const open = new Set([start]), closed = new Set(), frames = [];
    const g = cells.map(() => Infinity), prev = cells.map(() => null);
    const hops = cells.map(() => Infinity);
    hops[start] = g[start] = 0;
    const priority = i => mode === 'bfs' ? hops[i] : g[i] + (mode === 'star' ? distance(i, goal) : 0);
    // Stable insertion order for ties. The small board needs no heap.
    function first() {
      let best = null;
      for (const i of open) if (best === null || priority(i) < priority(best)) best = i;
      return best;
    }
    function snapshot(current) {
      const route = [];
      for (let i = current; i !== null; i = prev[i]) route.unshift(i);
      frames.push({current, route, next: first(), open: new Set(open), closed: new Set(closed),
        g: g.slice(), prev: prev.slice(), hops: hops.slice(), score: cells.map(priority)});
    }
    snapshot(null);
    while (open.size) {
      const i = first();
      open.delete(i);
      closed.add(i);
      if (i !== goal) {
        for (const j of [i + 1, i - 5, i + 5, i - 1]) {
          if (!cells.includes(j) || distance(i, j) !== 1 || walls.has(j) || closed.has(j)) continue;
          const candidate = g[i] + (j === mud ? weight : 1);
          if (mode === 'bfs' ? open.has(j) : candidate >= g[j]) continue;
          prev[j] = i;
          hops[j] = hops[i] + 1;
          g[j] = candidate;
          open.add(j);
        }
      }
      snapshot(i);
      if (i === goal) break;
    }
    const found = closed.has(goal);
    return {frames, route: found ? frames.at(-1).route : [], cost: g[goal], count: closed.size};
  }
  return {cells, names, mud, board, search, xy, distance};
})();
if (typeof module !== 'undefined') module.exports = Wharf;
