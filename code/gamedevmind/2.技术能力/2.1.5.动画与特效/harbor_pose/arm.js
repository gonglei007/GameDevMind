// XY section, millimetres. The handle turns clockwise over 30 intervals.
const Arm = (() => {
  const defaults={a:340,b:300,shift:0,radius:105,interval:5,mode:'blend'};
  const modes={blend:'只混合',key:'补中帧',ik:'逐帧 IK',hold:'间隔 IK'};
  const frames=Array.from({length:31},(_,i)=>15+i);
  const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n));
  const wheel=455;
  function target(p,f) {
    const t=Math.PI*(f-15)/30;
    return [wheel+p.radius*Math.sin(t),p.radius*Math.cos(t)];
  }
  function solve(p,f) {
    const [x,y]=target(p,f), dx=x-p.shift;
    const d=clamp(Math.hypot(dx,y),Math.abs(p.a-p.b),p.a+p.b);
    const elbow=Math.acos(clamp((d*d-p.a*p.a-p.b*p.b)/(2*p.a*p.b),-1,1));
    // Pick the elbow below the shoulder-to-target ray throughout the turn.
    const shoulder=Math.atan2(y,dx)-Math.atan2(p.b*Math.sin(elbow),p.a+p.b*Math.cos(elbow));
    return [shoulder,elbow];
  }
  // Normalized linear interpolation of two planar rotations in half-angle form.
  // The slider limits keep corresponding angles within a half-turn of each other.
  function blend(p,start,end,f) {
    const t=(f-start)/(end-start), r=solve(p,start), s=solve(p,end);
    return r.map((angle,i)=>{
      const mix=fn=>(1-t)*fn(angle/2)+t*fn(s[i]/2);
      return 2*Math.atan2(mix(Math.sin),mix(Math.cos));
    });
  }
  function pose(p,f) {
    const T=target(p,f);
    const used=p.mode==='hold'?f-(f-15)%p.interval:f;
    let angles;
    if(p.mode==='blend') angles=blend(p,15,45,f);
    else if(p.mode==='key') angles=f<=30?blend(p,15,30,f):blend(p,30,45,f);
    else angles=solve(p,used);
    const [s,e]=angles;
    const E=[p.shift+p.a*Math.cos(s),p.a*Math.sin(s)];
    const W=[E[0]+p.b*Math.cos(s+e),E[1]+p.b*Math.sin(s+e)];
    const d=Math.hypot(T[0]-p.shift,T[1]);
    return {f,used,T,E,W,d,angles,lower:Math.max(0,d-p.a-p.b,Math.abs(p.a-p.b)-d),
      gap:Math.hypot(T[0]-W[0],T[1]-W[1]),
      solved:p.mode==='ik'||(p.mode==='hold'&&f===used)};
  }
  function turn(p) {
    for(const [id,min,max] of [['a',220,360],['b',210,330],['shift',-40,120],['radius',65,145],['interval',1,10]]) {
      if(!Number.isInteger(p[id])||p[id]<min||p[id]>max) throw Error(id);
    }
    if(!Object.hasOwn(modes,p.mode)) throw Error('mode');
    const rows=frames.map(f=>pose(p,f));
    return {rows,peak:Math.max(...rows.map(r=>r.gap)),over:rows.filter(r=>r.gap>10).length,
      count:rows.filter(r=>r.solved).length};
  }
  function reference(p) {
    if(p.shift!==0 || p.radius!==105) return null;
    if(p.a===245 && p.b===235 && p.mode==='ik') return 'short';
    if(p.a!==340 || p.b!==300) return null;
    if(p.mode==='hold') return p.interval===5?'slow':p.interval===1?'ik':null;
    return ['blend','ik'].includes(p.mode)?p.mode:null;
  }
  return {defaults,turn,solve,pose,reference,clamp,wheel,frames,modes};
})();
if (typeof module!=='undefined') module.exports=Arm;
