// 交互页与正文共用绘制函数，输入为固定样例或有界滑块。
const Plots=(m=>{
  const ink='#202f43', teal='#00665e', rust='#a13b21', paper='#fffefa', gray='#586577';
  const mint='#d6efe8', blush='#fbe5d9', fog='#edeef1', gold='#ffdb80';
  const box=(x,y,w,h,fill,r=5)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+fill+'"/>';
  const text=(x,y,s,c=ink,size=15,weight=550)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+c+'">'+s+'</text>';
  const line=(x,y,u,v,c,w=1)=>'<path d="M'+x+' '+y+' L'+u+' '+v+'" stroke="'+c+'" stroke-width="'+w+'"/>';
  const dot=(x,y,r,c)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>';
  function chart(title,s,note) {
    return '<svg xmlns="http://www.w3.org/2000/svg" role="img" width="800" height="660" viewBox="0 0 400 330" aria-label="'+title+'">\n'+
      '<title>'+title+'</title><g font-family="system-ui,sans-serif" text-anchor="middle">'+
      box(0,0,400,330,paper,12)+text(200,29,title,ink,17,710)+s+box(10,279,380,40,ink)+
      text(200,305,note,paper,16,650)+'</g></svg>\n';
  }
  function roster(onlySeen) {
    let s=text(200,56,'上排自然，下排广告　·　实心为次日回访',gray,15);
    const arms=m.roster(onlySeen);
    arms.forEach(({arm,rows,back,n,rate},i)=>{
      const y=73+99*i, c=i?rust:teal;
      s+=box(11,y,60,86,i?blush:mint)+text(41,y+24,arm,c,17,750)+
        text(41,y+48,back+'/'+n,c)+text(41,y+71,m.percent(rate)+'%',c);
      for (const [j,source] of ['organic','ad'].entries()) {
        rows.filter(p=>p.source===source).forEach((p,k)=>{
          const x=94+k*39, cy=y+22+j*41;
          const color=p.included?c:gray;
          if (p.id==='B7') s+=box(x-19,cy-19,38,38,gold,7);
          s+=dot(x,cy,16,color);
          if (!p.back) s+=dot(x,cy,14,paper);
          s+=text(x,cy+5,p.id,p.back?paper:color,14,680);
          if (!p.included) s+=line(x-17,cy+16,x+17,cy-16,ink,2.5);
        });
      }
    });
    return chart(onlySeen?'只统计有展示记录的人':'按分配统计　·　每个圆是一名新人',s,
      onlySeen?'划掉 6 人，其中 B7 有回访':'B7 没有展示记录，仍算一次回访');
  }

  function timeline(hour) {
    const row=m.timeline(hour), x=t=>34+(t-48)*13.7;
    let s='';
    for (const t of [48,51,53,60,66,72]) {
      s+=line(x(t),61,x(t),83,'#cbd4da')+text(x(t),53,t,gray,13);
    }
    s+=line(x(48),73,x(72),73,gray,2);
    row.events.forEach((e,i)=>{
      const y=104+28*i;
      const status=!e.receivedNow?'未计入':e.counted?'已计入':'窗外';
      const c=e.counted?teal:rust;
      s+=dot(x(e.received),73,6,c);
      if (!e.receivedNow) s+=dot(x(e.received),73,4,paper);
      s+=box(12,y-13,376,25,e.counted?mint:fog)+text(67,y+5,e.name)+
        text(164,y+5,'发生 '+e.at)+text(246,y+5,'入库 '+e.received)+text(341,y+5,status,c);
    });
    s+=line(x(hour),58,x(hour),86,ink,2)+text(x(hour),66,'▼',ink,13);
    s+=text(200,195,'方格内的时间均按注册日零点起算（小时）',gray,14);
    s+=box(11,207,183,58,mint)+text(102,228,'A 人均扣退款后',teal)+text(102,252,'1.20 元',teal,18,700);
    s+=box(205,207,183,58,blush)+text(296,228,'B 人均扣退款后',rust)+text(296,252,(row.net/1000).toFixed(2)+' 元',rust,18,700);
    return chart('接收截点　第 '+hour+' 小时　·　只看 B 组事件',s,
      '次日回访　A 4/10　　B '+row.back+'/10');
  }

  function mix(weight,extra) {
    const {arms,diff}=m.mix(weight,extra);
    const x=w=>51+3.12*w, y=rate=>204-rate*144;
    let s=text(90,49,'回访率',gray,13)+text(275,49,'自然来源占比 →',gray,13);
    for (const pct of [0,25,50,75,100]) {
      s+=line(x(0),y(pct/100),x(100),y(pct/100),'#d8dce3')+
         text(24,y(pct/100)+4,pct+'%',gray,13)+text(x(pct),222,pct+'%',gray,13);
    }
    s+=line(x(weight),55,x(weight),208,ink,2);
    arms.forEach((row,i)=>{
      const c=i?rust:teal, cx=i?296:104;
      s+=line(x(0),y(row.ad),x(100),y(row.organic),c,3);
      const xx=x(weight), yy=y(row.adjusted);
      s+=i?box(xx-5,yy-5,10,10,c,1):dot(xx,yy,6,c);
      s+=box(cx-90,232,180,36,i?blush:mint)+
        text(cx,256,(i?'■ B  ':'● A  ')+m.percent(row.adjusted)+'%',c,17,680);
    });
    const delta=(diff>0?'+':'')+m.percent(diff);
    return chart((extra?'假设 B9 回访':'原始分层率')+'　·　自然来源 '+weight+'%',s,
      'B − A　'+delta+' 个百分点');
  }
  return {roster,timeline,mix};
})(typeof module!=='undefined'?require('./cohort-model.js'):Cohort);
if (typeof module!=='undefined') module.exports=Plots;
