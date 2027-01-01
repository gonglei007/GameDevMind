const Charts = (() => {
  const model = typeof module !== 'undefined' ? require('./probe.js') : Probe;
  const gold='#ffc963', blue='#7ee6da', fog='#aecbd5', white='#f7fcfc';
  const line = (x,y,u,v,color= fog,w=1,dash='') =>
    `<path d="M${x} ${y}L${u} ${v}" stroke="${color}" stroke-width="${w}" stroke-dasharray="${dash||'none'}"/>`;
  const text = (x,y,label,color=white,size=15,anchor='middle') =>
    `<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" fill="${color}">${label}</text>`;
  const circle = (x,y,r,fill,stroke='none') =>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}"/>`;
  const svg = (h,body) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 ${h}" font-family="system-ui, sans-serif"><rect width="360" height="${h}" rx="14" fill="#102f40"/>${body}</svg>`;
  const cx=180, cy=158, scale=11;
  function position(x,y) {
    const unit = v => model.clamp(Math.round(v/scale),-12,12);
    return {x:unit(x-cx),z:unit(cy-y)};
  }
  function chart(p,caption=false) {
    const {d,left,right}=model.measure(p);
    const x=cx+p.x*scale, y=cy-p.z*scale;
    let s=text(15,21,'俯视 · +Z ↑',fog,14,'start')+text(345,21,'+X →',fog,14,'end');
    for(const r of [11,6,1]) s+=circle(cx,cy,r*scale,'#194456','#547889');
    for(const i of [-11,-6,-1,1,6,11]){
      s+=line(cx+i*scale,cy-3,cx+i*scale,cy+3);
      s+=line(cx-3,cy+i*scale,cx+3,cy+i*scale);
    }
    s+=line(42,cy,318,cy,fog,1,'3 5')+line(cx,21,cx,295,fog,1,'3 5');
    s+=line(cx,cy,x,y,gold,2,'4 3');
    s+=`<g transform="translate(${cx} ${cy}) rotate(${p.yaw})"><path d="M0 -16 L9 9 L0 5 L-9 9Z" fill="${blue}" stroke="#082230"/></g>`;
    s+=circle(x,y,11,'none',gold)+circle(x,y,5,gold,'#442508');
    s+=text(13,305,'▲ 听者',blue,15,'start')+text(180,305,'圈半径 1 / 6 / 11',fog,14)+text(347,305,'● 声源',gold,15,'end');
    if(!caption) return svg(318,s);
    s+=text(180,339,`距离 ${d} · 听者顺时针 ${p.yaw}° · 增益 ${p.gain}%`);
    for(const [i,v] of [left,right].entries()){
      const yy=365+i*27;
      s+=text(15,yy+5,i?'右':'左',fog,15,'start')+line(48,yy,248,yy,'#335568',11)+
        line(48,yy,48+200*v*Math.SQRT2/.125,yy,blue,11)+text(344,yy+5,v.toFixed(6),white,16,'end');
    }
    return svg(433,s+text(180,422,'模型 · 声道 RMS · 同一标尺',fog,14));
  }
  function graph(step) {
    const x=n=>40+58*n, y=v=>166-v*250;
    let s=text(15,22,'右声道 RMS ÷ 右 1 的 RMS',fog,15,'start');
    for (const v of [0,.25,.5]) s+=line(40,y(v),330,y(v),'#436276')+text(34,y(v)+4,v*100+'%',fog,13,'end');
    for(let n=0;n<=5;n++)s+=text(x(n),186,n,fog,14);
    s+=line(x(step),33,x(step),166,white,1,'3 4');
    const norm=model.measure(model.preset('right')).right;
    for(const [i,color] of [gold,blue].entries()){
      const value=n=>model.compare(n)[i].right/norm;
      s+=line(x(0),y(value(0)),x(5),y(value(5)),color,3,i?'7 4':'');
      s+=circle(x(step),y(value(step)),i?4:7,color,'#102f40');
    }
    s+=text(180,210,'沿右侧再移远的距离',white);
    s+=text(90,239,'实线  6 起 · 100%',gold)+text(265,239,'虚线  1 起 · 50%',blue);
    return svg(255,s);
  }
  return {position,chart,graph};
})();
if (typeof module !== 'undefined') module.exports=Charts;
