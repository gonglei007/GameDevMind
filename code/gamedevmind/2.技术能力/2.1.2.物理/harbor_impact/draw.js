// Both the static article and the interactive experiment use the same coordinates.
const PierArt = (({sweep,rebound,fmt}) => {
  const ink='#183d4a', teal='#006e65', rust='#ac4026', gold='#ffdf98';
  const line = (x,y,a,b,c=ink,w=2,attr='') =>
    '<line x1="'+x+'" y1="'+y+'" x2="'+a+'" y2="'+b+'" stroke="'+c+'" stroke-width="'+w+'" '+attr+'/>';
  const rect = (x,y,w,h,fill) =>
    '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+fill+'"/>';
  const text = (x,y,t,c=ink,anchor='middle',size=16) =>
    '<text x="'+x+'" y="'+y+'" fill="'+c+'" text-anchor="'+anchor+'" font-size="'+size+'">'+t+'</text>';
  const dot = (x,y,r,fill,stroke='white',dash='') =>
    '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" stroke="'+stroke+'" stroke-width="2" fill="'+fill+'" '+dash+'/>';
  const dashed = 'stroke-dasharray="4 4"';
  function svg(h,content) {
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 '+h+'" font-family="system-ui,sans-serif" font-weight="600">'+
      '<defs><pattern id="stone" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#745035"/><path d="M0 8L8 0" stroke="#d4a875" stroke-width="3"/></pattern></defs>'+
      '<rect width="420" height="'+h+'" rx="14" fill="#f1f6f4"/>'+content+'</svg>';
  }
  const scale = p => 310 / Math.max(2000,p.speed*p.duration,p.wall+p.width+p.radius);
  function plan(p,ms) {
    const {left,right,end,entry,samples} = sweep(p);
    const unit = scale(p), x = mm => 55+unit*mm, r = unit*p.radius;
    const t = time => 55+310*time/p.duration;
    const current = p.speed*ms;
    let s = text(14,24,'俯视 · 球心 x（米）',ink,'start')+
      text(406,24,'自由飞行 '+fmt(ms)+' ms',teal,'end')+
      rect(x(left),38,unit*(right-left),117,gold)+
      rect(x(p.wall),38,unit*p.width,117,'url(#stone)')+
      line(x(0),96,x(end),96,ink,2,dashed)+
      dot(x(0),96,r,'none',ink,dashed)+dot(x(end),96,r,'none',ink,dashed)+
      dot(x(current),96,r,'#46bba788',teal)+dot(x(current),96,4,teal);
    for(const sample of samples) {
      s += dot(x(sample.x),150,5,sample.inside?rust:ink);
    }
    s += text(12,179,'起点 0',ink,'start')+text(408,179,'自由终点 '+fmt(end/1000),ink,'end')+
      text(210,179,'扩张区 '+fmt(left/1000)+'–'+fmt(right/1000),rust);
    s += text(14,212,'时间 · 毫秒',ink,'start')+
      text(406,212,entry===null?'未到墙前':'首次接触 '+fmt(entry),rust,'end');
    if(entry!==null) {
      const a=t(entry),b=t(Math.min(p.duration,right/p.speed));
      s+=rect(a,223,b-a,35,gold)+line(a,222,a,259,rust);
    }
    s+=line(55,241,365,241)+line(t(ms),220,t(ms),261,teal,3);
    for(const sample of samples) {
      s+=dot(t(sample.ms),241,7,sample.inside?rust:ink);
      if (p.parts<=5 || !sample.k || sample.k===p.parts)
        s+=text(t(sample.ms),280,fmt(sample.ms));
    }
    return svg(294,s);
  }
  function arrows(e,tangent) {
    const {vx,vz} = rebound(e,tangent);
    const origin=222, base=140, tip=base-vz*24;
    function arrow(x,y,a,b,c) {
      const angle=Math.atan2(b-y,a-x)*180/Math.PI;
      return line(x,y,a,b,c,4)+'<path d="M0 0L-12 -6V6Z" fill="'+c+'" transform="translate('+a+' '+b+') rotate('+angle+')"/>';
    }
    return svg(285,rect(229,12,14,261,'#c5d4d4')+
      text(16,24,'速度分解 · m/s',ink,'start')+text(400,24,'e = '+fmt(e),teal,'end')+
      line(105,140,220,140,ink,1,dashed)+line(222,base,222,tip,ink,2,dashed)+
      line(222,tip,222+24*vx,tip,teal,2,dashed)+
      arrow(126,base+24*vz,origin,base,rust)+arrow(origin,base,origin+24*vx,tip,teal)+
      dot(origin,base,5,ink)+text(22,108,'碰后',teal,'start')+
      text(22,130,'('+fmt(vx)+', '+vz+')',teal,'start')+
      text(22,196,'碰前',rust,'start')+text(22,218,'(4, '+vz+')',rust,'start')+
      text(262,92,'沿墙  +'+vz,teal,'start')+text(262,147,'← 墙面法线',ink,'start')+
      text(262,203,'x 分量  4 → '+fmt(vx),ink,'start')+text(16,270,'向右 +x　向上 +z',ink,'start'));
  }
  return {plan,scale,arrows};
})(typeof module !== 'undefined' ? require('./model.js') : Pier);
if (typeof module !== 'undefined') module.exports = PierArt;
