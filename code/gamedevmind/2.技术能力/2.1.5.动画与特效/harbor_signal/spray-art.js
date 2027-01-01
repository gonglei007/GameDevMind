// All positions in metres, with y up. The degree labels follow the PNG clockwise.
const SprayArt=(()=>{
  const ink='#133747',fog='#deebe7',mint='#42e0ba',gold='#ffcd5e',coral='#ff886b';
  const fixed=n=>Number(n.toFixed(2));
  const pt=(x,y)=>[fixed(210+39*x),fixed(212-39*y)];
  const rect=(x,y,w,h,fill,style='')=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+fill+'" '+style+'/>';
  const dot=([x,y],r,c,s='')=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'" '+s+'/>';
  const line=([x,y],[a,b],c,w=1,style='')=>'<line x1="'+x+'" y1="'+y+'" x2="'+a+'" y2="'+b+'" stroke="'+c+'" stroke-width="'+w+'" '+style+'/>';
  const label=(x,y,t,c=fog,anchor='start',size=16)=>'<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" fill="'+c+'" font-size="'+size+'">'+t+'</text>';
  function svg(height,content){
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 '+height+'" font-family="system-ui,sans-serif" font-weight="600">'+
      rect(0,0,420,height,ink,'rx="12"')+content+'</svg>';
  }
  function map({p,particles,rows},i){
    const probe=rows[i],ids=new Set(probe.layers.map(l=>l.id));
    const width=39*p.cm/100, target=pt(probe.px,probe.py);
    let s='<svg x="0" y="33" width="420" height="358" viewBox="0 33 420 358">';
    for(let j=-5;j<=5;j++){
      s+=line(pt(-6,j),pt(6,j),'#265062')+line(pt(j,5),pt(j,-5),'#265062');
    }
    for(const q of particles){
      const center=pt(q.x,q.y);
      s+=rect(fixed(center[0]-width/2),fixed(center[1]-width/2),width,width,'#64bfc8','fill-opacity=".08" stroke="#76c6cc" stroke-opacity=".36"')+dot(center,2.5,'#a1e0df');
    }
    for(const id of ids){
      const q=particles[id], [x,y]=pt(q.x,q.y);
      s+=rect(fixed(x-width/2),fixed(y-width/2),width,width,gold,'fill-opacity=".12" stroke="'+gold+'" stroke-width="1.8"')+dot([x,y],3,gold);
    }
    if(p.zoom){
      for(const y of [33,299.75])s+=rect(0,y,420,91.25,'#081b29','opacity=".76"');
      for(const y of [124.25,299.75])s+=line([0,y],[420,y],fog,2,'stroke-dasharray="6 4"');
      s+=label(210,59,'画外',fog,'middle')+label(210,379,'画外',fog,'middle');
    }
    // The guide circle is always visible. Inner ticks encode the retained fraction.
    s+=dot(pt(0,0),105.3,'none','stroke="white" stroke-width="2" stroke-dasharray="4 3"');
    for(const row of rows){
      if(row.outside) continue;
      const t=(row.i+.5)*Math.PI/180;
      const ray=r=>[fixed(210+r*Math.cos(t)),fixed(212+r*Math.sin(t))];
      s+=line(ray(99),ray(97-28*row.transmission),row.transmission<.25?coral:mint,1.8);
    }
    s+=line(pt(0,0),target,gold,2)+dot(pt(0,0),4,gold);
    s+=dot(target,10,ink,'stroke="white" stroke-width="2"')+dot(target,6,gold);
    s+=rect(359,198,58,27,ink,'rx="5"')+label(366,217,'0° →')+'</svg>';
    s+=label(13,23,p.count+' 张 × 边长 '+(p.cm/100).toFixed(2)+' m')+label(405,23,(i+.5)+'°',gold,'end');
    s+=label(13,414,'每格 1 m · 顺时针')+label(405,414,probe.outside?'画外':ids.size+' 张 · 保留 '+(probe.transmission*100).toFixed(1)+'%',gold,'end');
    return svg(428,s);
  }
  function bars(r){
    const n=r.layers.length;
    let s=label(15,27,'水花编号')+label(165,27,'不透明度',fog,'end')+label(399,27,'穿过后剩余',fog,'end');
    r.layers.forEach(({id,a,through},j)=>{
      const y=61+j*31;
      s+=label(17,y,'#'+id,gold)+label(165,y,(100*a).toFixed(2)+'%',fog,'end');
      s+=rect(184,y-13,133,13,'#315867')+rect(184,y-13,fixed(133*through),13,mint);
      s+=label(402,y,(through*100).toFixed(2)+'%',mint,'end');
    });
    if(!n) s+=label(15,61,'没有方片覆盖，水花透过率为 100%');
    return svg(46+31*Math.max(n,1),s);
  }
  return {map,bars,pt};
})();
if(typeof module!=='undefined') module.exports=SprayArt;
