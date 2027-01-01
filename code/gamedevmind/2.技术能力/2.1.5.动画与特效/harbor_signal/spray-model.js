// Metres in the XY plane. PNG coordinates increase downwards.
const Spray=(()=>{
  const defaults={count:96,cm:160,ms:500,opacity:100,late:false,fog:false,zoom:false};
  const trials={
    clear:['无水花',{count:0}], crowd:['密集水花',{}],
    small:['边长减半',{cm:80}], few:['数量减至 24',{count:24}],
    front:['晚画预警',{late:true}], mist:['加雾幕',{late:true,fog:true}],
    close:['镜头推近',{late:true,zoom:true}]
  };
  const preset=id=>({...defaults,...trials[id][1]});
  function reference(p){
    return Object.keys(trials).find(id=>{
      const q=preset(id);
      return Object.keys(defaults).every(k=>p[k]===q[k]);
    });
  }
  const sat=x=>Math.max(0,Math.min(1,x));
  const smooth=x=>sat(x)**2*(3-2*sat(x));
  // The alpha branch of Signal.shader, evaluated at the pixel centre.
  function alpha(u,v){
    const r=Math.hypot(u,v), spiral=Math.sin(3*Math.atan2(v,u)+9*r);
    const rim=1-smooth((Math.abs(r-.64-.09*spiral)-.025)/.015);
    const body=1-smooth((r+.07*spiral-.25)/.75);
    const mote=Math.exp(-14*Math.hypot(u,.3*v));
    return sat(.85*body+.36*rim+mote);
  }
  function emit(p){
    return Array.from({length:p.count},(_,i)=>{
      const angle=2*Math.PI*i*.381966;
      const start=1.95+.43*Math.sin(7*angle)+.21*Math.cos(3*angle);
      const r=start+1.5*p.ms/1000;
      return {i,x:r*Math.cos(angle),y:r*Math.sin(angle)};
    });
  }
  function sample(i,zoom){
    const angle=(i+.5)*Math.PI/180, scale=zoom?120:60;
    const x=Math.floor(480+2.7*scale*Math.cos(angle));
    const y=Math.floor(270+2.7*scale*Math.sin(angle));
    return {i,x,y,px:(x+.5-480)/scale,py:(270-y-.5)/scale,
      outside:x<0||x>=960||y<0||y>=540};
  }
  function trace(p,particles,i){
    const s=sample(i,p.zoom), layers=[], half=p.cm/200;
    let through=1;
    for(const dot of particles){
      const u=(s.px-dot.x)/half,v=(s.py-dot.y)/half;
      if(Math.abs(u)>1||Math.abs(v)>1) continue;
      const a=alpha(u,v)*p.opacity/100;
      through*=1-a;
      layers.push({id:dot.i,a,through});
    }
    const transmission=(p.late?1:through)*(p.fog ? .36 : 1);
    return {...s,layers,through,transmission};
  }
  function scene(p){
    const particles=emit(p);
    const rows=Array.from({length:360},(_,i)=>trace(p,particles,i));
    return {p,particles,rows,area:p.count*(p.cm/100)**2};
  }
  function measure(on,off,zoom){
    return Array.from({length:360},(_,i)=>{
      const {x,y,outside}=sample(i,zoom);
      if(outside) return null;
      const k=(960*y+x)*4;
      const rgb=data=>Array.from(data.subarray(k,k+3));
      const a=rgb(on),b=rgb(off);
      return {x,y,on:a,off:b,d:Math.max(...a.map((v,j)=>Math.abs(v-b[j])))};
    });
  }
  return {defaults,trials,preset,reference,alpha,emit,scene,sample,measure};
})();
if(typeof module!=='undefined') module.exports=Spray;
