// Distances in millimetres here: 1 m/s = 1 mm/ms. Keep the sample test exact.
const Pier = (() => {
  const initial = {speed:100, duration:20, radius:200, wall:1000, width:100, parts:3};
  function sweep({speed, duration, radius, wall, width, parts}) {
    if (![speed,duration,radius,wall,width,parts].every(Number.isSafeInteger) ||
        speed < 0 || duration < 1 || parts < 1 || parts > 10 || radius < 1 || width < 1 || wall <= radius)
      throw Error('需要正步长、非负速度、墙外起点与 1 到 10 个子段');
    const left = wall - radius, right = wall + width + radius;
    const end = speed * duration;
    const samples = Array.from({length:parts+1}, (_, k) => ({
      k, x:end*k/parts, ms:duration*k/parts,
      inside:left*parts <= end*k && end*k <= right*parts
    }));
    return {left,right,end,samples,first:samples.find(s=>s.inside),
      entry:end >= left ? left/speed : null, exit:end >= right ? right/speed : null,
      guaranteed:end/parts <= right-left};
  }
  // A separate trial starts in contact with the stationary, frictionless wall.
  function rebound(e, tangent) {
    if (!Number.isFinite(e) || e < 0 || e > 1 || !Number.isFinite(tangent))
      throw Error('无效的响应参数');
    const vx = -4*e;
    return {vx, vz:tangent, x:0.8+vx*0.02, z:tangent*0.02,
      impulse:2*(vx-4), before:16+tangent*tangent, after:vx*vx+tangent*tangent};
  }
  const fmt = n => String(Math.round(n*1000)/1000);
  return {initial, sweep, rebound, fmt};
})();
if (typeof module !== 'undefined') module.exports = Pier;
