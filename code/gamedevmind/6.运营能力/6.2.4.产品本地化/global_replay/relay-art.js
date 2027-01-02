// 四张正文图和交互视图共用坐标、单位与图例。
const Charts = (m => {
  const ink='#182d4b', blue='#2359a2', sea='#046c68', red='#993c22';
  const white='#fffefa', mist='#dfeafb', mint='#d7f0e9', gold='#ffdb89', muted='#50647e';
  const box=(x,y,w,h,c,r=5)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+c+'"/>';
  const label=(x,y,t,c=ink,size=15,w=550)=>'<text x="'+x+'" y="'+y+'" fill="'+c+
    '" font-size="'+size+'" font-weight="'+w+'">'+t+'</text>';
  function chart(title,content) {
    return '<svg xmlns="http://www.w3.org/2000/svg" role="img" width="800" height="640" viewBox="0 0 400 320" aria-label="'+title+'">\n'+
      '<title>'+title+'</title><g font-family="system-ui,sans-serif" text-anchor="middle">'+
      box(0,0,400,320,white,12)+content+'</g></svg>\n';
  }
  function shop(market,lang,home) {
    const item=m.quote(market,lang);
    const left=home==='EU', de=market==='DE';
    const activity=m.windowAt(m.autumn,home,30);
    const time=activity.local.slice(11,16);
    const price=item.currency+' '+(de?(item.minor/100).toFixed(2):item.minor);
    const rows=[
      ['界面', {ja:'日语',de:'德语',en:'英语'}[lang],item.text,'只换文案',lang!=='ja'],
      ['商店',de?'德国':'日本',item.sku,price,!de],
      ['角色',left?'r1 欧洲':'r2 日本',(left?'柏林 ':'东京 ')+time,activity.open?'还剩 '+(activity.end-30)/2+' 小时':'次日 · 已结束',!left]
    ];
    let s=label(200,29,'2026-10-25   ·   15:00 UTC',ink,18,700);
    rows.forEach(([a,b,c,d,changed],i)=>{
      const y=46+73*i, fill=changed?gold:mist;
      s+=box(14,y,128,62,fill)+label(78,y+23,a,muted,14)+label(78,y+46,b,ink,18,700)+
        label(166,y+38,'→',blue,24)+box(190,y,196,62,changed?gold:mint)+
        label(288,y+25,c,ink,18,700)+label(288,y+48,d,ink,16);
    });
    s+=box(14,269,372,39,ink)+label(200,294,'金色标出与初始组合不同的行',white);
    return chart('日语、德国商店和欧洲角色可独立切换',s);
  }
  function clock(day,tick,compare) {
    const x=t=>30+(t+20)*5;
    const utc=m.iso(day,tick);
    let s=label(200,27,utc.replace('T','   ')+' UTC',ink,18,700);
    for (const t of [-18,0,16,30,46]) {
      s+=box(x(t),58,1,172,'#cbd5e1',0)+label(x(t),50,t===-18?'前日15':t/2+'时',muted,13);
    }
    for (const [i,home] of ['JP','EU'].entries()) {
      const {start,end,open,hours,local}=m.windowAt(day,home,tick);
      const y=65+91*i,c=i?sea:blue;
      const status=tick<start?'未开始':open?'还剩 '+(end-tick)/2+' 小时':'已结束';
      const center=x((start+end)/2);
      const caption=Math.abs(x(tick)-center)<38 ? center-66 : center;
      s+=box(x(start),y,x(end)-x(start),30,c,3)+label(caption,y+21,hours+' 小时',white,16,700);
      if (i && compare) {
        s+=box(x(start),y+34,240,6,'#ae511e',0);
        s+=box(x(start+48)-2,y+26,4,20,'#ae511e',0);
      }
      const place=i?'柏林':'东京';
      s+=box(12,y+48,376,29,i?mint:mist)+label(129,y+68,place+'  '+local.slice(5,16).replace('T',' ')+'  UTC'+local.slice(16,19),ink,15)+
        label(318,y+68,status,open?c:red,15,700);
    }
    // 把游标分段画在时段边缘，避免盖住数字。
    for (const y of [65,156]) {
      s+=box(x(tick)-2,y-9,4,46,ink,0)+box(x(tick)-1,y,2,30,gold,0);
    }
    const note=compare?'橙线  起点加 24 小时　·　'+(day===m.autumn?'提前':'延后')+' 1 小时':'蓝色为东京，绿色为柏林，竖线为同一时刻';
    return chart('两地活动日与同一 UTC 时刻',s+box(12,252,376,54,ink)+
      label(200,275,'柏林  '+(day===m.autumn?'前日 22:00 → 当日 23:00':'前日 23:00 → 当日 22:00')+' UTC',white,15)+
      label(200,296,note,gold,14));
  }
  function sale(step) {
    const [status,orders,grants,units]=m.order(step).snapshot;
    const results=['等查单','拒绝新单','原单发货','不再发货','转人工复核'];
    let s=box(12,12,376,43,ink)+label(200,39,'o1   ·   r1 欧洲区   ·   pass.de   ·   EUR 4.99',white,16);
    for (let i=0;i<5;i++) {
      const y=67+i*37;
      const on=i===step, color=i>step?muted:ink;
      if (on) s+=box(12,y,376,34,gold);
      s+=box(24,y+6,22,22,on?ink:i<step?sea:muted,11)+label(35,y+22,i+1,white,14,700)+
        label(93,y+22,['o1','o2','tx1','tx1','tx2'][i],color,16,650)+
        label(196,y+22,m.steps[i],color,16,on?700:500)+
        label(322,y+22,i<=step?results[i]:'待演练',color);
    }
    s+=box(12,259,376,48,mint)+label(200,289,'订单 '+orders+' 笔　发货 '+grants+' 次　金币 '+units+' 枚',sea,17,700);
    return chart('订单 o1 的处理进度 · '+status,s);
  }
  return {shop,clock,sale};
})(typeof module!=='undefined'?require('./relay-model.js'):Relay);
if (typeof module!=='undefined') module.exports=Charts;
