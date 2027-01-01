'use strict';
// Render the same metric diagrams inline in the lab and as standalone GitHub SVGs.
const Figures = (() => {
  const teal='#006962', ink='#173449', rust='#bd472b', muted='#496678';
  const f=n=>n.toFixed(3);
  const text=(x,y,t,c=ink,anchor='start',size=18)=>
    `<text x="${x}" y="${y}" fill="${c}" text-anchor="${anchor}" font-size="${size}">${t}</text>`;
  const line=(x,y,a,b,c=ink,dash='',width=2)=>
    `<path d="M${x} ${y}L${a} ${b}" stroke="${c}" stroke-width="${width}" stroke-dasharray="${dash||'none'}" fill="none"/>`;
  const ring=(x,y,r,c,fill='white')=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${c}" stroke-width="2.5"/>`;
  const svg=(height,title,content)=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 ${height}" role="img" aria-label="${title}" font-family="system-ui,Microsoft YaHei,sans-serif" font-weight="600">
<title>${title}</title>
<rect width="540" height="${height}" rx="12" fill="#f6faf9"/>
${content}
</svg>`;
  function plan(row,opts,lens) {
    const {focus,dx,frame,arm,length,clearance}=row;
    const X=x=>270+x*57, Y=z=>55+z*57;
    const px=X(focus), py=Y(0), ex=X(row.x), ey=Y(row.d), gx=X(focus+dx), gy=Y(5);
    const board=X(opts.wall-.7), top=Y(3.5), r=lens.radius*57;
    const c=clearance<0?rust:teal;
    let s='<rect width="540" height="386" rx="12" fill="#e1f0f2"/><rect x="74" width="392" height="386" fill="#fcf7ea"/>';
    for(let i=-4;i<=4;i++) s+=line(X(i),0,X(i),386,'#c8d7d6','',1);
    for(let i=0;i<=5;i++) {
      s+=line(0,Y(i),540,Y(i),'#c8d7d6','',1);
      s+=text(12,Y(i)-6,i+' m',muted,'start',16);
    }
    // Section through the horizontal centre of the image, projected onto the dock.
    const width=57*arm*lens.w/opts.near*5/Math.hypot(5,dx);
    const dy=-width*dx/5;
    s+=`<svg width="540" height="386" overflow="hidden"><path d="M${ex} ${ey} L${px-width} ${py-dy} L${px+width} ${py+dy}Z" fill="#75c7be" fill-opacity=".28" stroke="#58a99f" stroke-width="1.5"/></svg>`;
    s+=`<rect x="${board-r}" y="${top-r}" width="${79.8+2*r}" height="${17.1+2*r}" rx="${r}" fill="#df6942" fill-opacity=".12" stroke="#c45d40" stroke-width="2" stroke-dasharray="5 4"/>`;
    s+=line(px,py,gx,gy,ink,'7 5',2.5)+line(px,py,ex,ey,teal,'',3.5);
    s+=ring(px,py,8,ink,'#ffc651')+text(px,py-16,'P','black','middle');
    s+=ring(ex,ey,r,c,'#ffffff44')+ring(gx,gy,13,ink,'none');
    s+=`<g><rect x="${board-3}" y="${top-13}" width="86" height="44" fill="transparent"/><rect x="${board}" y="${top}" width="79.8" height="17.1" rx="3" fill="${rust}"/><path d="M${board+10} ${top+8}h60m-55 -5l-5 5 5 5m50 -10l5 5 -5 5" stroke="white" stroke-width="2" fill="none"/></g>`;
    s+=ring(ex,ey,7,c,c)+text(521,28,'F'+frame,muted,'end');
    s+=ring(24,413,7,ink,'#ffc651')+text(40,420,'观察点');
    s+=ring(157,413,10,ink,'none')+text(175,420,'期望机位');
    s+=ring(312,413,6,c,c)+text(326,420,'解算机位');
    s+=line(437,413,462,413,rust,'',9)+text(471,420,'挡板');
    return svg(440,`第 ${frame} 帧俯视。臂长 ${f(arm)} 米，保护球${clearance<0?'侵入':'未侵入'}挡板`,s);
  }

  function triangle(opts,{h,w,diagonal,radius}) {
    // Section containing the optical axis and one near-plane corner.
    const k=174/Math.max(diagonal,opts.near), x=61, y=231;
    const a=x+opts.near*k, b=y-diagonal*k;
    let s=text(22,32,'眼点与近裁面一角',ink,'start',21);
    s+=`<path d="M${x} ${y} H${a} V${b}Z" fill="#dbefea"/>`;
    s+=line(x,y,a,y,ink)+line(a,y,a,b,rust,'',4)+line(x,y,a,b,teal,'',4);
    s+=line(a-13,y-13,a-13,y,ink)+line(a-13,y-13,a,y-13,ink);
    s+=ring(x,y,5,ink)+ring(a,b,5,rust);
    s+=text(x-12,y+6,'眼',ink,'end')+text(a+8,b+5,'角',rust);
    s+=text((a+x)/2-15,(b+y)/2-9,'R',teal,'middle',22)+text((a+x)/2,258,'n',ink,'middle',21)+text(a+10,(b+y)/2+8,'q',rust);
    s+=text(297,32,opts.fov+'°   ·   16∶9   ·   米',muted);
    for(const [i,label] of ['近裁距离 n','半宽 w','半高 h','半对角线 q','球半径 R'].entries()) {
      const color=i===4?teal:i===3?rust:ink;
      s+=text(297,78+i*40,label,color)+text(516,78+i*40,f([opts.near,w,h,diagonal,radius][i]),color,'end',20);
    }
    return svg(275,`沿光轴和近裁面角点剖开，球半径 ${f(radius)} 米`,s);
  }

  function history(rows,frame) {
    const x=i=>46+i*9.8, y=v=>197-v*22;
    let s=text(16,28,'臂长 / 米')+line(190,22,225,22,rust,'6 4')+text(232,28,'本帧上限',rust)+line(353,22,388,22,teal,'',4)+text(396,28,'实际臂长',teal);
    for(let i=0;i<=6;i+=2) s+=line(x(0),y(i),x(48),y(i),'#d2dfdf')+text(21,y(i)+5,i,muted);
    for(const i of [0,8,16,24,32,40,48]) s+=text(x(i),222,i,muted,'middle',17);
    for(const [key,c,d,w] of [['arm',teal,'none',4],['cap',rust,'6 4',2]]) {
      const points=rows.map((r,i)=>[x(i),y(r[key])].join(',')).join(' ');
      s+=`<polyline points="${points}" stroke="${c}" fill="none" stroke-width="${w}" stroke-dasharray="${d}"/>`;
    }
    s+=line(x(frame),43,x(frame),199,ink,'3 3')+ring(x(frame),y(rows[frame].cap),5,rust)+ring(x(frame),y(rows[frame].arm),5,teal);
    s+=text(46,252,`第 ${frame} 帧　上限 ${f(rows[frame].cap)} m　实际 ${f(rows[frame].arm)} m`,ink);
    return svg(270,'零至四十八帧的上限与实际臂长',s);
  }
  return {plan,triangle,history};
})();
if(typeof module!=='undefined') module.exports=Figures;
