// Orthographic centre slice. All distances are in the units of HarborCapture.Form.
const Tower = (() => {
  const high = {height:0.68, extra:0.24, angle:21, sides:8, rows:540};
  const low = {...high, sides:6, rows:270};
  const wide = {...high, angle:60, extra:0.60};
  const trim = {...wide, extra:0.24};
  const presets = {high, low, wide, trim};

  function measure(p) {
    const a = p.angle * Math.PI / 180;
    const face = Math.cos(Math.PI / p.sides);
    const depth = p.extra * face;
    const scale = p.rows / 9;
    const full = p.height * Math.cos(a) * scale;
    const shift = depth * Math.sin(a) * scale;
    const visible = Math.max(0, full - shift);
    const cut = depth * Math.tan(a);
    const limit = Math.atan2(p.height, depth) * 180 / Math.PI;
    return {a, depth, scale, full, shift, visible, cut, limit};
  }

  // Use the same half-open, top-left regions as verify.py, before CSS scaling.
  function count({data, width, height}, lowFrame) {
    const k = lowFrame ? 2 : 1;
    if (width*k !== 960 || height*k !== 540) throw Error('size');
    const x = Math.floor(width/2 + 3.65*height/9);
    const warm = (i, j) => {
      const b = (j*width+i)*4;
      return data[b]>=245 && data[b+1]>=210 && data[b+2]<=135;
    };
    function area(left, top, right, bottom) {
      let total = 0;
      for (let j=Math.floor(top/k);j<Math.floor(bottom/k);j++)
        for (let i=Math.floor(left/k);i<Math.floor(right/k);i++) total+=Number(warm(i,j));
      return total;
    }
    const hits = [];
    for (let y=110/k;y<180/k;y++) if (warm(x,y)) hits.push(y);
    return {lamp:area(640,110,760,180), village:area(70,140,490,215), x, hits};
  }
  return {presets, measure, count};
})();
if (typeof module !== 'undefined') module.exports = Tower;
