// Horizontal teaching model. Unity captures cover only the seven presets.
const Probe = (() => {
  const base = {x:1, z:0, yaw:0, gain:100, spatial:false, stopped:false};
  const settings = {
    center: ['居中', {}],
    left: ['左 1', {spatial:true, x:-1}],
    right: ['右 1', {spatial:true}],
    far: ['右 6', {spatial:true, x:6}],
    duck: ['压低', {gain:25}],
    restore: ['恢复', {}],
    stop: ['停止', {stopped:true}]
  };
  const preset = id => ({...base, ...settings[id][1]});
  const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
  function measure({x,z,yaw,gain,spatial,stopped}) {
    const a = yaw * Math.PI / 180;
    const d = Math.hypot(x,z);
    const projection = x*Math.cos(a) - z*Math.sin(a);
    // Snap axial projections before sqrt magnifies trigonometric round-off.
    const ratio = spatial && d ? clamp(projection/d,-1,1) : 0;
    const pan = Math.abs(ratio)>1-1e-14 ? Math.sign(ratio) : ratio;
    const falloff = spatial ? clamp((11-d)/10,0,1) : 1;
    const level = stopped ? 0 : falloff*gain/100;
    const peaks = [-1,1].map(sign => .125*level*Math.sqrt((1+sign*pan)/2));
    const [left,right] = peaks.map(x=>x/Math.SQRT2);
    return {d,pan,falloff,level,peaks,left,right,peak:Math.max(...peaks)};
  }

  function compare(step) {
    const far = {...preset('far'),x:6+step};
    const near = {...preset('right'),x:1+step,gain:50};
    return [far,near].map(p => ({...p,...measure(p)}));
  }

  function readArchive(csv) {
    const [header,...lines] = csv.trim().split(/\r?\n/);
    const ids = Object.keys(settings);
    if (header !== 'stage,frames,left_rms,right_rms,peak' || lines.length !== ids.length) throw Error('header');
    return lines.map((line,i)=>{
      const [id,frames,...amps] = line.split(',');
      const m = measure(preset(ids[i]));
      if (id !== ids[i] || !/^[1-9]\d*$/.test(frames) || amps.length !== 3 ||
          [m.left,m.right,m.peak].some((v,k)=>amps[k] !== v.toFixed(8))) throw Error('row '+i);
      return {id,frames,amps};
    });
  }
  return {measure,compare,settings,preset,readArchive,clamp};
})();
if (typeof module !== 'undefined') module.exports = Probe;
