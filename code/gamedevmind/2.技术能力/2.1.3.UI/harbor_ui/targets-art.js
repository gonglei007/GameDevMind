const TargetArt=(({layout,route,probe})=>{
  const ink='#102f43',white='#f2fbf8',muted='#b8d2db',green='#62e2bf',gold='#ffce65',red='#ffa190';
  const num=x=>String(+x.toFixed(3));
  const rect=(x,y,w,h,c,r=0,extra='')=>'<rect x="'+num(x)+'" y="'+y+'" width="'+num(w)+'" height="'+h+'" fill="'+c+'" rx="'+r+'" '+extra+'/>';
  const label=(x,y,t,c=white,a='start',size=18)=>'<text x="'+num(x)+'" y="'+y+'" fill="'+c+'" font-size="'+size+'" text-anchor="'+a+'">'+t+'</text>';
  const line=(x,y,u,v,c,w=1,attr='')=>'<line x1="'+num(x)+'" y1="'+y+'" x2="'+num(u)+'" y2="'+v+'" stroke="'+c+'" stroke-width="'+w+'" '+attr+'/>';
  const center=(x,y,t,c,size)=>label(x,y,t,c,'middle',size);
  function svg(h,s){
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 '+h+'" font-family="system-ui,sans-serif" font-weight="600">'+rect(0,0,500,h,ink,15)+s+'</svg>';
  }
  function rule(x,y,w,text,color){
    return line(x,y,x+w,y,color,2)+line(x,y-5,x,y+5,color,2)+line(x+w,y-5,x+w,y+5,color,2)+center(x+w/2,y-7,text,color,17);
  }
  function plan(p){
    const d=layout(p), cue=route(p.fuel);
    const x=20+d.start,right=20+p.width, color=d.short?red:green;
    let s=rule(20,40,p.width,'视口 '+p.width+' px',gold);
    s+=rect(20,54,p.width,183,'#345467',6);
    s+=rect(20+d.left,54,p.width-d.left-d.right,183,'#1d4051',6);
    s+=rule(x,89,d.available,'内宽 '+num(d.available),white);
    s+=line(x,97,x,225,muted)+line(x+d.available,97,x+d.available,225,muted);
    for(let i=0;i<2;i++){
      const start=20+d.positions[i],y=d.pair?124:101+i*65;
      const h=d.pair?76:57,w=d.size;
      const cost=i?(cue.remaining<0?'缺 1':'余 '+cue.remaining):'余 '+(p.fuel-1);
      const tone=i&&p.fuel===2?muted:color;
      s+=rect(start,y,w,h,'#123449',8,'stroke="'+tone+'" stroke-width="2"');
      s+=center(start+w/2,y+h/2-4,(i?'点灯':'直航')+' · '+cost,tone,Math.min(18,w/6));
      s+=center(start+w/2,y+h/2+18,num(w)+' px',white,Math.min(16,w/6));
    }
    s+=line(right,52,right,241,gold,3)+rect(right-9,125,18,42,gold,8)+line(right,136,right,156,ink,3);
    s+=label(17,269,d.pair?'左右并排':'上下排列',color)+label(481,269,'并排需 '+num(d.need)+' px',white,'end');
    return svg(287,s);
  }
  const names={Cancel:'取消',Launch:'出发'};
  function layers(p){
    const {hit,focus,action}=probe(p);
    let s=label(18,29,'屏幕中心 · 单次点击',gold)+label(482,29,'焦点在「'+names[focus]+'」',green,'end');
    for(const [i,name] of ['Cancel','Launch'].entries()){
      const active=i||p.active,y=86+i*100,can=i?p.launch:p.cancel;
      const focusMark=focus===name;
      const outline=focusMark?green:muted;
      const attr='stroke="'+outline+'" stroke-width="2"'+(!active||(!i&&!p.alpha)?' stroke-dasharray="6 4"':'');
      s+=rect(18,y,464,60,'#18394b',9,attr);
      if(!i&&active)s+=rect(19,y+1,462,58,'#456882',8,'opacity="'+p.alpha/100+'"');
      s+=label(31,y+25,(i?'底层':'上层')+' · '+names[name],outline);
      s+=label(31,y+48,!active?'已停用':i?'可命中':'不透明度 α = '+num(p.alpha/100),white,'start',16);
      s+=label(465,y+25,!active?'不参与':i||p.block?'拦截射线':'放行射线',white,'end');
      s+=label(465,y+48,active&&can?'允许执行':'禁止执行',active&&can?green:red,'end',16);
    }
    const stop=hit==='Cancel'?116:216;
    s+=line(250,48,250,stop-12,gold,4)+'<circle cx="250" cy="'+stop+'" r="10" fill="'+gold+'" stroke="'+ink+'" stroke-width="3"/>';
    s+=label(18,282,'命中「'+names[hit]+'」',gold)+label(482,282,action?'执行「'+names[action]+'」':'两层都不执行',action?green:red,'end');
    return svg(302,s);
  }
  return {plan,layers,num,names};
})(typeof module==='undefined'?Targets:require('./targets-model.js'));
if(typeof module!=='undefined') module.exports=TargetArt;
