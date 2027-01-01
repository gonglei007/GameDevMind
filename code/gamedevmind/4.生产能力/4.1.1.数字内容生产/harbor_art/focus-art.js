// The section and the faceted preview share one model, also used for the article SVGs.
const FocusArt = (() => {
  const model = typeof module === 'undefined' ? Tower : require('./focus-model.js');
  const ink='#123645', gold='#ffda72', cool='#9fe6d7', red='#e47a5e';
  const fmt = n => Number(n.toFixed(2));
  const text = (x,y,s,color='#f4fbfa',anchor='start',size=17) =>
    `<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${color}" font-size="${size}">${s}</text>`;
  const line = (x,y,u,v,c,w=2,dash='none') =>
    `<path d="M${fmt(x)} ${fmt(y)}L${fmt(u)} ${fmt(v)}" fill="none" stroke="${c}" stroke-width="${w}" stroke-dasharray="${dash}"/>`;
  const box = (x,y,w,h,c) => `<rect x="${fmt(x)}" y="${fmt(y)}" width="${fmt(w)}" height="${fmt(h)}" fill="${c}"/>`;
  const svg = (title,content) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 310" role="img" font-family="sans-serif" aria-label="${title}"><title>${title}</title>${content}</svg>\n`;

  function section(p) {
    const m=model.measure(p);
    const k=152, x=186, y=101, left=x-k*m.depth, bottom=y+k*p.height;
    const hidden=Math.min(p.height,m.cut)*k;
    // The ray grazes the underside of the eave. Keep its endpoints inside the panel.
    const run=Math.min(left-14,62/Math.tan(m.a));
    const end=Math.min(x+88-left,153/Math.tan(m.a));
    const rise=Math.tan(m.a);
    const desc=`俯角 ${p.angle}°，檐口伸出 ${m.depth.toFixed(3)}，灯面被挡 ${(hidden/k).toFixed(3)}`;
    return svg(desc,
      box(0,0,400,310,ink)+
      text(16,26,'侧剖面  /  左上方看向塔身',cool)+
      box(x,y,88,k*p.height,gold)+box(x,y,88,hidden,red)+
      box(x-22,bottom,127,12,'#09212f')+box(x-12,bottom+12,106,260-bottom,'#a7b8b7')+
      box(left,y-20,144+x-left,20,'#061e2c')+
      line(left,y-30,x,y-30,cool)+line(left,y-35,left,y-24,cool)+line(x,y-35,x,y-24,cool)+
      text(x+8,70,'伸出 '+m.depth.toFixed(3),cool)+
      line(left-run,y-run*rise,left+end,y+end*rise,'#ffffff',2.4,'6 4')+
      `<circle cx="${fmt(left)}" cy="${y}" r="4" fill="white"/>`+
      line(292,y,292,bottom,cool)+line(286,y,298,y,cool)+line(286,bottom,298,bottom,cool)+
      text(307,(bottom+y)/2+5,'高 '+p.height.toFixed(2))+
      text(14,235,'俯角 '+p.angle+'°')+
      box(0,272,400,38,'#09212f')+box(14,285,13,13,red)+text(34,298,'遮住 '+(hidden/k).toFixed(3))+
      box(205,285,13,13,gold)+text(225,298,'露出 '+(p.height-hidden/k).toFixed(3)));
  }

  function front(p) {
    const m=model.measure(p), n=p.sides, h=p.height, r=.78+p.extra;
    const k=94, x=165;
    const project=(y,z)=>151+k*((h/2-y)*Math.cos(m.a)-z*Math.sin(m.a));
    function point(i,y,radius) {
      const angle=(i+.5)*Math.PI*2/n;
      return [fmt(x+k*radius*Math.sin(angle)),fmt(project(y,radius*Math.cos(angle)))].join(',');
    }
    function prism(y,b,t,length,palette,cap) {
      let result='';
      // Paint far faces first so a sloped roof never shows through itself.
      const depth=i=>Math.cos((i+1)*2*Math.PI/n);
      const order=Array.from({length:n},(_,i)=>i).sort((a,b)=>depth(b)-depth(a));
      for(const i of order) {
        const mid=(i+1)*2*Math.PI/n;
        if(Math.cos(mid)>1e-7 && t===b) continue;
        const pts=[point(i,y,b),point(i+1,y,b),point(i+1,y+length,t),point(i,y+length,t)];
        const color=palette[Math.min(palette.length-1,Math.floor((1+Math.sin(mid))*palette.length/2))];
        result+=`<polygon points="${pts.join(' ')}" fill="${color}" stroke="${color}" stroke-width=".45"/>`;
      }
      const top=Array.from({length:n},(_,i)=>point(i,y+length,t)).join(' ');
      return result+`<polygon points="${top}" fill="${cap}"/>`;
    }
    const base=project(0,-.78*Math.cos(Math.PI/n));
    const top=base-k*m.visible/m.scale;
    const label=m.visible>0?m.visible.toFixed(1)+' px':'全遮住';
    return svg('正交示意，灯室中心可见 '+label,
      box(0,0,400,310,'#b6d2d5')+box(0,202,400,108,'#91b6bc')+
      prism(-1.7,.98,.74,1.52,['#a0acad','#f6e8c9','#d7c9ac'],'#a3abb1')+
      prism(-.18,.95,.95,.18,[ink],'#466275')+
      prism(0,.78,.78,h,[gold],gold)+
      prism(h,r,r,.13,['#0d2839'],'#526c75')+
      prism(h+.13,r,.09,.72,['#195369','#2b7881','#225b65'],'#153949')+
      prism(h+.85,.064,.064,.22,[ink],ink)+
      line(x,43,x,267,'white',1.5,'4 5')+
      line(x,top,310,top,'#a33929',1.7)+line(x,base,310,base,'#a33929',1.7)+
      line(308,top,308,base,'#a33929',3)+
      text(317,(top+base)/2+5,label,ink,'start',16)+
      box(0,0,400,35,ink)+text(14,24,`中心列  /  ${n} 边 · ${p.angle}° · 高 ${p.rows} px`,cool)+
      box(0,272,400,38,ink)+text(14,298,'完整 '+m.full.toFixed(1)+' px')+
      text(386,298,'檐口投影偏移 '+m.shift.toFixed(1)+' px',gold,'end'));
  }
  return {section,front};
})();
if(typeof module !== 'undefined') module.exports=FocusArt;
