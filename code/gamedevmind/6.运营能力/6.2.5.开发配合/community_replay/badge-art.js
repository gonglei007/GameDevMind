// SVG 同时供 GitHub 正文与实验使用。所有坐标、标签均来自本地模型。
const Plates = (() => {
  const ink = '#163838', muted = '#486361', paper = '#fffcf4', teal = '#11665b';
  const pale = '#d9efe6', gold = '#ffe0a0', rust = '#993d1a', pink = '#ffe2d3';
  const box = (x,y,w,h,fill,r=6) =>
    '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+fill+'"/>';
  const txt = (x,y,value,fill=ink,size=15,weight=500) =>
    '<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+fill+'">'+value+'</text>';
  const line = (x,y,end,bottom,color,width=1) =>
    '<path d="M'+x+' '+y+' L'+end+' '+bottom+'" stroke="'+color+'" stroke-width="'+width+'"/>';
  function plate(title,body) {
    return '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="600" viewBox="0 0 380 300" role="img" aria-label="'+title+'">\n'+
      '<title>'+title+'</title><g text-anchor="middle" font-family="system-ui, sans-serif">\n'+
      box(0,0,380,300,paper,12)+body+'</g></svg>\n';
  }

  function contacts(rows,shares) {
    const count = Math.max(...rows.map(r => r[5]));
    const colors = [pale, gold, '#dfe7fb', pink, '#ece1f6'];
    const y = i => 60 + (i-.5)*195/count;
    let s = box(8,8,364,35,ink)+txt(190,31,'公开讨论    3 原帖  +  '+shares+' 转发  =  '+(3+shares)+' 帖',paper,16,650);
    const channels = {game:'游戏',web:'网页',billing:'支付'};
    rows.forEach(([ref,role,sub,ch,min,id],i) => {
      const cy = 79+i*39;
      s += '<path d="M195 '+cy+' C239 '+cy+' 227 '+y(id)+' 270 '+y(id)+'" fill="none" stroke="'+
        (sub==='P9'?rust:teal)+'" stroke-width="2.5"/>';
      s += box(10,cy-16,185,32,colors[id-1])+txt(102,cy+5,ref+' · '+min+'′  '+channels[ch]+'   '+role+' / '+sub);
    });
    for (let id=1; id<=count; id++) {
      const group = rows.filter(c => c[5]===id);
      const subject = new Set(group.map(c => c[2])).size > 1 ? '混单' : group[0][2];
      s += box(267,y(id)-16,103,32,colors[id-1])+txt(319,y(id)+5,'单 '+id+' · '+subject,subject==='混单'?rust:ink,15,700);
    }
    return plate('五次私下联系汇成 '+count+' 张工单',s+txt(190,281,'5 次私下联系   →   '+count+' 张工单',teal,17,700));
  }

  function clock({rows,queue},now) {
    const x = t => 60 + t*7.8;
    let s = txt(190,24,'首答用时  ━     时限  ┆     当前  ▼  '+now+'′',ink,15,650);
    for (let i=0; i<=30; i+=5) {
      s += line(x(i),58,x(i),244,'#d5e1d9')+txt(x(i),51,i,muted,13);
    }
    s += line(x(now),56,x(now),245,ink,1.5)+txt(x(now),63,'▼',ink,12);
    rows.forEach(({id,start,end,waiting,due,late,closed,reopened},i) => {
      const cy = 83+46*i;
      const state = closed?'已结':reopened?'重开':waiting?'等首答':late?'迟答':'已答';
      s += txt(29,cy+5,'单 '+id)+txt(340,cy+5,state,late||reopened?rust:ink,15,650);
      s += box(x(start),cy-7,(end-start)*7.8,14,late?rust:teal,2);
      s += '<path d="M'+x(due)+' '+(cy-17)+'v34" stroke="#b74b18" stroke-width="3" stroke-dasharray="4 3"/>';
      s += '<circle cx="'+x(end)+'" cy="'+cy+'" r="5" fill="'+(waiting?paper:gold)+'" stroke="'+ink+'" stroke-width="1.5"/>';
      if (id===3 && now>=10) s += txt(x(10),cy-11,'转交',muted,13);
    });
    return plate('第 '+now+' 分钟的首答与当前处理状态',s+box(8,254,364,38,pale)+
      txt(190,279,'按时 '+queue.on_time+'   超时 '+queue.overdue+'   等首答 '+queue.waiting+'   未结 '+queue.open,ink,16,700));
  }

  function matrix(rows,complete) {
    let s = txt(190,28,'公会远征   /   G7   ·   每人应得 10 枚',ink,17,700);
    const xs = [38,101,166,232,319];
    ['角色','报单','入账','可见','核对'].forEach((label,i) => s += txt(xs[i],57,label,muted));
    let total = 0;
    rows.forEach(({role,reported,amount,visible},i) => {
      const cy = 83+i*36;
      const missing = amount===null, wrong = !missing && amount!==10;
      const state = !complete?'未知':missing?'缺记录':wrong?(amount<10?'少发':'多发'):!visible?'待查显示':'一致';
      const alert = complete && (missing || wrong);
      s += box(9,cy-15,362,30,!complete?'#e4e9e6':alert?pink:!visible?gold:pale);
      const fields = [role,reported?'有':'无',complete?(amount??'—'):'?',!complete||missing?'—':visible?'是':'待查',state];
      fields.forEach((v,j) => s += txt(xs[j],cy+5,v,alert && j>=2?rust:ink,15,j===4?700:500));
      total += amount??0;
    });
    const note = complete ? '入账合计  '+total+'  /  应得  '+rows.length*10 : '快照不全   ·   暂停判断';
    return plate('按角色核对报单、入账与可见性',s+box(9,254,362,38,ink)+txt(190,279,note,paper,16,650));
  }
  return {contacts,clock,matrix};
})();
if (typeof module !== 'undefined') module.exports = Plates;
