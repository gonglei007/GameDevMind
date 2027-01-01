const ControlArt=(()=>{
  const ink='#102f43',white='#f1faf6',muted='#b3ced8',green='#5de5c5',amber='#ffcf62',red='#ff9483';
  const n=x=>Number(x.toFixed(2));
  const rect=(x,y,w,h,c,r=0)=>'<rect x="'+n(x)+'" y="'+n(y)+'" width="'+n(w)+'" height="'+h+'" fill="'+c+'" rx="'+r+'"/>';
  const label=(x,y,t,c=white,a='start',size=16)=>'<text x="'+n(x)+'" y="'+y+'" fill="'+c+'" font-size="'+size+'" text-anchor="'+a+'">'+t+'</text>';
  const line=(x,y,u,v,c,w=1,attr='')=>'<line x1="'+n(x)+'" y1="'+n(y)+'" x2="'+n(u)+'" y2="'+n(v)+'" stroke="'+c+'" stroke-width="'+w+'" '+attr+'/>';
  const dot=(x,y,r,fill,c=ink,w=2)=>'<circle cx="'+n(x)+'" cy="'+n(y)+'" r="'+n(r)+'" fill="'+fill+'" stroke="'+c+'" stroke-width="'+w+'"/>';
  function svg(h,s){
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 '+h+'" font-family="system-ui,sans-serif" font-weight="600">'+rect(0,0,440,h,ink,14)+s+'</svg>';
  }
  function windowStart(ms,consumed=ms){
    const preferred=Math.floor((ms-50)/20)*20;
    const lastUpdate=Math.ceil((consumed-140)/20)*20;
    return Math.min(860,Math.max(0,preferred,lastUpdate));
  }
  const tx=(ms,start)=>89+(ms-start)*2.3;
  function timeline({p,pairs,arrival,execution,copies,target},start=windowStart(p.t,1000*execution.frame/p.hz)){
    const x=t=>tx(t,start),k=target*p.step;
    const update=f=>x(f*1000/p.hz);
    let s=label(14,25,p.hz+' Hz · 每步 '+p.step+' ms')+label(425,25,p.t+' ms 按下',amber,'end');
    for(const [i,t] of ['按住','更新','步截止','复制','排队'].entries()){
      const y=94+40*i;
      s+=label(12,y+5,t,i===3?red:i===4?green:white)+line(88,y,416,y,'#638699');
    }
    s+='<svg x="71" y="38" width="360" height="238" viewBox="71 38 360 238">';
    s+=rect(update(arrival.frame-1),116,update(arrival.frame)-update(arrival.frame-1),35,'#326079');
    s+=rect(x(k-p.step),156,p.step*2.3,35,'#16575d');
    for(let t=start;t<=start+140;t+=20){
      s+=line(x(t),66,x(t),268,'#3c5d71',1,'stroke-dasharray="3 4"');
      s+=label(x(t),55,t,muted,'middle',14);
    }
    for(const [id,[t,end]] of pairs.entries()){
      const color=id===p.id?amber:muted;
      s+=rect(x(t),89,x(end)-x(t),10,color)+line(x(end),85,x(end),103,color,2)+dot(x(t),94,id===p.id?9:5,color);
    }
    for(let f=1;f<=p.hz;f++){
      if(update(f)<76||update(f)>432)continue;
      s+=line(update(f),123,update(f),145,muted,2);
      if(f===execution.frame) s+=dot(update(f),134,8,green);
      if(f===arrival.frame) s+=dot(update(f),134,5,amber);
    }
    for(let j=1;j*p.step<=1000;j++){
      const u=x(j*p.step);
      if(u<84||u>416) continue;
      s+=rect(u-11,162,22,23,j===target?green:'#31566a',4)+label(u,179,j,j===target?ink:white,'middle',j>=100?11:14);
    }
    s+=line(x(p.t),103,update(arrival.frame),126,amber,2);
    for(const j of copies){
      const u=x(j*p.step);
      s+=line(u,189,u,214,red,2)+dot(u,214,6,red);
    }
    for(const [t] of pairs){
      if(Math.ceil(t/p.step)===target){
        const y=254+10*(pairs.findIndex(v=>v[0]===t)-p.id);
        s+=line(x(t),240,x(k),y,green,2)+dot(x(k),y,5,green,ink,1);
      }
    }
    s+='</svg>';
    s+=label(15,298,'收到 · 第 '+arrival.frame+' 次更新',amber)+label(425,298,'消费 · 第 '+execution.frame+' 次更新',green,'end');
    return svg(315,s);
  }
  const sx=x=>220+136*x,sy=y=>175-136*y;
  function pad(p,{r,power,out,distance}){
    const x=sx(p.x/100),y=sy(p.y/100),a=sx(out[0]),b=sy(out[1]);
    let s=label(14,24,'原始长度 '+r.toFixed(2),amber)+label(426,24,'输出 '+power.toFixed(2),green,'end');
    s+=rect(84,39,272,272,'#20465a');
    for(let i=-4;i<=4;i++){
      const v=i/4;
      s+=line(sx(v),39,sx(v),311,i?'#30576a':muted)+line(84,sy(v),356,sy(v),i?'#30576a':muted);
    }
    s+=dot(220,175,136,'none',muted,2);
    if(['radial','twice'].includes(p.mode))s+=dot(220,175,136*p.dead/100,'#6a4444',red,1);
    s+=line(220,175,x,y,amber,7)+line(220,175,a,b,green,3);
    s+=dot(220,175,4,white)+dot(x,y,10,'none',amber,4)+dot(a,b,5,green,ink,1);
    s+=label(367,181,'+X')+label(72,50,'+Y',white,'end');
    s+=label(14,339,'输入 ('+(p.x/100).toFixed(2)+', '+(p.y/100).toFixed(2)+')',amber)+label(426,339,'1 秒走 '+distance.toFixed(3)+' m',green,'end');
    return svg(356,s);
  }
  return {timeline,windowStart,tx,pad,sx,sy};
})();
if(typeof module!=='undefined') module.exports=ControlArt;
