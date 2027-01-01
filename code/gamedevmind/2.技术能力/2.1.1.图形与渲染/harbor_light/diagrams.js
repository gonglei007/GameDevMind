// Standalone SVG: one source for the GitHub figures and the parameter lab.
const QuayCharts = (({rad,fmt,light,compare}) => {
  const ink='#153e4c', sea='#01746b', rust='#a44024', gold='#ffcf60';
  const dashed='stroke-dasharray="5 4"';
  function line(x,y,a,b,color=ink,w=2,extra='') {
    return '<line x1="'+x+'" y1="'+y+'" x2="'+a+'" y2="'+b+'" stroke="'+color+'" stroke-width="'+w+'" '+extra+'/>';
  }
  function label(x,y,value,color=ink,anchor='start',size=16) {
    return '<text x="'+x+'" y="'+y+'" font-size="'+size+'" fill="'+color+'" text-anchor="'+anchor+'">'+value+'</text>';
  }
  function rect(x,y,w,h,fill) {
    return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+fill+'"/>';
  }
  function dot(x,y,r,fill,stroke='white') {
    return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" stroke="'+stroke+'" stroke-width="2" fill="'+fill+'"/>';
  }
  function canvas(height,s) {
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 '+height+'" font-family="system-ui,sans-serif" font-weight="600">'+
      '<rect width="420" height="'+height+'" fill="#f0f5f2" rx="14"/>'+s+'</svg>';
  }
  const origin=[116,192], reach=151;
  function sunPoint(angle) {
    return [origin[0]+reach*Math.sin(rad(angle)),origin[1]-reach*Math.cos(rad(angle))];
  }
  function incidence(angle,visible) {
    const [x,y]=sunPoint(angle), [a,b]=origin, p=light(angle,visible);
    const sx=(a+x)/2,sy=(b+y)/2;
    let s=rect(18,b,384,26,'rgb('+p.raw.join(',')+')')+line(18,b,402,b)+
      '<path d="M116 41 A151 151 0 0 1 267 192" fill="none" stroke="#90abae" stroke-dasharray="5 5" stroke-width="2"/>'+
      line(a,b,a,22,ink,2)+label(16,32,'法线 N')+
      line(x,y,a,y,sea,1.5,dashed)+line(a-10,b,a-10,y,sea,6)+
      line(a,b,x,y,rust,3,visible?'':dashed);
    if(!visible) s+=line(sx-18*Math.cos(rad(angle)),sy-18*Math.sin(rad(angle)),
      sx+18*Math.cos(rad(angle)),sy+18*Math.sin(rad(angle)),ink,8);
    s+=dot(a,b,5,ink)+dot(x,y,15,gold,'#ad581f')+
      label(403,32,'θ = '+fmt(angle)+'°',ink,'end',18)+
      label(403,61,'N·L = '+fmt(p.c,3),sea,'end')+
      label(403,89,visible?'V = 1　可见':'V = 0　遮挡',rust,'end')+
      label(16,246,'绿线是单位光向在法线上的投影',sea);
    return canvas(264,s);
  }
  function transfer(angle,visible) {
    const {linear,raw,mapped}=light(angle,visible);
    const u=x=>42+x*139, v=y=>176-130*y;
    let s=label(14,23,'输出前的线性值')+line(42,46,42,176)+line(42,176,365,176)+
      line(42,v(1),354,v(1),ink,1,dashed)+line(u(1),46,u(1),176,ink,1,dashed)+
      line(42,176,u(1),46,rust,3)+line(u(1),46,u(2.25),46,rust,3)+
      label(18,52,'1')+label(30,195,'0')+label(176,196,'1')+label(315,196,'2')+
      label(374,181,'输入')+label(362,52,'截断',rust)+label(362,95,'映射',sea);
    const curve=Array.from({length:91},(_,i)=>{
      const x=i/40;
      return u(x)+','+v(x/(1+x));
    });
    s+='<polyline fill="none" stroke="'+sea+'" stroke-width="3" points="'+curve.join(' ')+'"/>';
    const r=linear[0];
    s+=line(u(r),v(Math.min(r,1)),u(r),176,ink,1.5,dashed)+
      dot(u(r),v(Math.min(r,1)),6,rust)+dot(u(r),v(r/(1+r)),5,sea)+
      rect(18,212,46,34,'rgb('+raw.join(',')+')')+rect(215,212,46,34,'rgb('+mapped.join(',')+')')+
      label(72,236,raw.join(' · '))+label(269,236,mapped.join(' · '));
    return canvas(260,s);
  }
  function depth(p) {
    const m=compare(p);
    // Fit the axes independently so the sampling gap remains legible at grazing angles.
    const extent=Math.max(100,m.bias,m.diagonal*m.slope/2);
    const y=h=>148-100*h/extent;
    const x=207+p.offset*3.6, high=m.diagonal*m.slope/2;
    let s=label(16,24,'向上靠近太阳　↑ h')+label(402,24,'θ = '+p.angle+'°',ink,'end')+
      rect(27,y(m.bias),360,148-y(m.bias),'#cde7df')+
      line(27,y(m.bias),387,y(m.bias),sea,2,dashed)+
      line(27,148,387,148,ink,1.5,dashed)+line(27,y(-high),387,y(high),ink,3)+
      line(x,148,x,y(m.delta),rust,3)+dot(207,148,6,ink)+dot(x,y(m.delta),6,rust)+
      label(16,271,'d = '+fmt(m.d)+' mm')+label(402,271,'Δh = '+fmt(m.delta)+' mm',rust,'end')+
      label(16,300,'偏移 '+fmt(m.bias)+' mm',sea)+
      label(402,300,m.lit?'同一面 · 受光':'同一面 · 误遮挡',m.lit?sea:rust,'end');
    return canvas(316,s);
  }
  return {origin,sunPoint,incidence,transfer,depth};
})(typeof module==='undefined'?QuayModel:require('./shading.js'));
if(typeof module!=='undefined') module.exports=QuayCharts;
