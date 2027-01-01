'use strict';
// The board spans y=0..4. The centre travels entirely between y=1.14 and 2.42.
// In the top view d = -worldZ. A fraction t of the arm still means t * 3D length.
const Geometry = (() => {
  const defaults = {wall:0, fov:60, near:.3, wait:.1};
  const modes = ['blend','ray','safe'];
  function lens({near,fov}) {
    const h = near*Math.tan(fov*Math.PI/360);
    const w = h*16/9;
    return {h,w,diagonal:Math.hypot(h,w),radius:Math.hypot(h,w,near)};
  }

  // First entry into the rounded rectangle: two strips and four corner discs.
  function entry(origin, dx, wall, radius) {
    const x = origin-wall;
    let first = Infinity;
    function strip(half, front, back) {
      let a = front/5, b = back/5;
      if (dx===0) {
        if (Math.abs(x)>half) return;
      } else {
        const l = (-half-x)/dx, r = (half-x)/dx;
        a = Math.max(a,Math.min(l,r));
        b = Math.min(b,Math.max(l,r));
      }
      if (a<=b) first = Math.min(a,first);
    }
    strip(.7+radius,3.5,3.8);
    if (radius>0) {
      strip(.7,3.5-radius,3.8+radius);
      for(const cx of [-.7,.7]) for(const cd of [3.5,3.8]) {
        const a = dx*dx+25, b = (x-cx)*dx-5*cd;
        const c = (x-cx)**2+cd*cd-radius*radius;
        const disc = b*b-a*c;
        if(disc>=0) first = Math.min(first,(-b-Math.sqrt(disc))/a);
      }
    }
    return first>=0 && first<=1 ? first : null;
  }

  function replay(inputs, options=defaults, mode='safe') {
    const {radius} = lens(options);
    let arm=0, free=0;
    return inputs.map(({frame,focus,side,kick})=>{
      const dx=side+kick, length=Math.hypot(dx,1.28,5);
      const distance = r => {
        const t = entry(focus,dx,options.wall,r);
        return t===null ? null : t*length;
      };
      const ray = distance(0), ball = distance(radius);
      const hit = mode==='blend'?null:mode==='ray'?ray:ball;
      const cap = hit===null?length:hit-.05;
      if(mode==='blend'||frame===0||frame===40||cap<=arm) {
        arm=cap;
        free=0;
      } else {
        const step=1/30;
        arm=Math.min(cap,arm+4*Math.max(0,step-Math.max(0,options.wait-free)));
        free+=step;
      }
      const x=focus+dx*arm/length, d=5*arm/length;
      const gap=Math.hypot(Math.max(0,Math.abs(x-options.wall)-.7),Math.max(0,Math.abs(d-3.65)-.15));
      return {frame,focus,dx,length,ray,ball,arm,cap,x,d,clearance:gap-radius};
    });
  }

  function parse(csv) {
    const lines=csv.trim().split(/\r?\n/);
    const names=lines.shift().split(',');
    if(names.join(' ')!=='mode frame cut actor focus side kick ray ball arm x y z u v depth overlap plane shown total'||lines.length!==196) throw Error('track');
    const data={};
    for(const mode of [...modes,'late']) {
      data[mode]=lines.splice(0,49).map((line,i)=>{
        const values=line.split(',');
        if(values.length!==names.length||values[0]!==mode||values.slice(1).some(v=>!v||!Number.isFinite(+v))) throw Error('row');
        const r=Object.fromEntries(names.slice(1).map((n,j)=>[n,+values[j+1]]));
        if(r.frame!==i||r.cut!==+(i===40)||r.total<=0||r.shown<0||r.shown>r.total) throw Error('frame');
        return r;
      });
    }
    return data;
  }
  return {defaults,modes,lens,entry,replay,parse};
})();
if(typeof module!=='undefined') module.exports=Geometry;
