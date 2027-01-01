const TideArt = (() => {
  const ink='#102d37',water='#225666',mint='#82edcb',gold='#ffda80',rust='#ff9a81',pale='#e5f4ed';
  const svg=(h,body)=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 396 ${h}" font-family="system-ui,sans-serif"><rect width="396" height="${h}" fill="${ink}" rx="14"/>${body}</svg>`;
  const rect=(x,y,w,h,c,r=0)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}" rx="${r}"/>`;
  const text=(x,y,value,color=pale,size=16,anchor='middle')=>`<text x="${x}" y="${y}" fill="${color}" font-size="${size}" text-anchor="${anchor}">${value}</text>`;
  const dot=(x,y,r,c)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`;
  const x=p=>18+p%11*36,y=p=>Math.floor(p/11)*36+18;
  function route(path,color,dy=0){
    const points=path.map(p=>(x(p)+dy)+','+(y(p)+dy)).join(' ');
    return `<polyline points="${points}" stroke="${color}" stroke-width="4" stroke-linejoin="round" fill="none"/>`+
      path.map(p=>dot(x(p)+dy,y(p)+dy,3,color)).join('');
  }
  function plan(d,home=-1){
    const {here,history,step,budget}=d;
    let s=text(17,25,home<0?'空船 · 已走 '+step+' 步':'持灯 · 返程 '+d.back+' 步',pale,17,'start')+
      text(379,25,'每格 1 米　北 ↑',pale,15,'end');
    [...d.cells].forEach((c,p)=>{
      if(c!=='#')s+=rect(x(p)-17,y(p)-17,34,34,c==='X'&&!d.pass?'#844139':water,4);
    });
    if(home<0){
      s+=route(history,gold,10);
      for(const path of d.options)s+=route(path,mint,-10);
    }else s+=route(d.returns[home],mint,-10);
    [...d.cells].forEach((c,p)=>{
      const label=({S:'起',F:'岔',X:d.pass?'闸':'×',B:'灯',G:'港'})[c];
      if(label)s+=text(x(p),y(p)+6,label,c==='B'?gold:pale,16);
    });
    const pos=home<0?here.p:d.returns[home][0];
    s+=dot(x(pos),y(pos),11,gold)+text(x(pos),y(pos)+6,'船',ink,16);
    if(home>=0)return svg(256,s+text(198,242,'绿线 · 从灯位到港口，逐格计步',mint));
    s+=text(16,241,'黄线  已走',gold,16,'start')+text(380,241,'绿线  最短取灯路线',mint,16,'end');
    s+=text(198,272,`余 ${budget-step} 步　取灯 ${here.toLamp} + 回港 ${d.back} = ${here.need} 步`);
    s+=text(198,302,here.margin<0?'还差 '+(-here.margin)+' 步':here.margin===0?'刚好够，不能再绕':'还能多走 '+here.margin+' 步',here.margin<0?rust:mint,18);
    return svg(318,s);
  }

  // Front view through the opening. Horizontal and vertical scales are identical.
  function section({profile,radius,pass}){
    const half=profile.gap*60, center=105;
    let s=text(17,25,'从岔口正看闸门',pale,16,'start')+text(379,25,'单位 · 米',pale,15,'end');
    s+=rect(45,164,60-half,120,'#bda992')+rect(center+half,164,60-half,120,'#bda992');
    s+=rect(15,284,180,4,water)+dot(center,224,radius*120,pass?mint:rust);
    s+=text(center,229,'0.72',ink,17);
    if(profile.curtain)s+=rect(45,56,120,72,'#ad503c');
    s+=dot(center,92,7,gold)+dot(center,92,3,ink);
    s+=text(208,98,'视线高 1.60',gold,17,'start');
    s+=text(208,133,profile.curtain?'帆布下缘 1.30':'无帆布',pale,16,'start');
    s+=text(208,186,'船顶高 0.86',pale,16,'start');
    s+=text(208,230,'球心高 0.50',pale,16,'start');
    s+=text(208,274,'闸宽 '+profile.gap.toFixed(2),pale,16,'start');
    const side=profile.gap/2-radius;
    return svg(326,s+text(198,311,`每侧${pass?'余':'差'} ${Math.abs(side).toFixed(2)} 米 · ${profile.curtain?'看不见灯':'看得见灯'}`,pass?mint:rust,17));
  }
  return {plan,section};
})();
if(typeof module!=='undefined')module.exports=TideArt;
