// 网页与正文共用同一套 SVG。输入由本地按钮和整数滑块限定。
const Figures = (m => {
  const ink='#292640', a='#9b4027', b='#364c9a', paper='#fffdf8', gold='#ffdb85';
  const faint='#ebe9f2', muted='#605d72', green='#13675b';
  const box=(x,y,w,h,c,r=4)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+c+'"/>';
  const txt=(x,y,t,c=ink,size=15,w=550)=>'<text x="'+x+'" y="'+y+'" fill="'+c+
    '" font-size="'+size+'" font-weight="'+w+'">'+t+'</text>';
  function panel(title,s) {
    return '<svg xmlns="http://www.w3.org/2000/svg" role="img" width="800" height="640" viewBox="0 0 400 320" aria-label="'+title+'">\n'+
      '<title>'+title+'</title><g text-anchor="middle" font-family="system-ui,sans-serif">'+
      box(0,0,400,320,paper,12)+txt(200,29,title,ink,17,720)+s+'</g></svg>\n';
  }
  const bar=(x,y,length,max,c)=>box(x,y,max,14,faint,2)+box(x,y,length,14,c,2);
  const note=t=>box(12,268,376,40,ink)+txt(200,294,t,paper,16,650);
  function funnel(rows) {
    let s='';
    ['点击','首开','首胜'].forEach((name,i)=>{
      const y=47+i*71, max=[400,120,30][i];
      s+=txt(40,y+23,name,ink,16,700)+txt(40,y+43,'≤ '+max,muted,13);
      rows.forEach((row,j)=>{
        const count=row[i+1], cy=y+j*27, c=j?b:a;
        s+=txt(86,cy+14,j?'B':'A',c,16,700)+bar(104,cy+2,count*222/max,222,c)+txt(359,cy+14,count,c,17,680);
      });
    });
    const cpw=rows[0][4];
    s+=note('每次首胜媒体费　A '+(cpw===null?'无首胜':Number(cpw.toFixed(2))+' 元')+'　B 24 元');
    return panel('各展示 1 万次　·　同一行共用刻度',s);
  }

  function route(row) {
    const {window,cutoff,owner,opens,balances,other}=row;
    const x=t=>25+t*4.8;
    let s=box(x(30-window),59,window*4.8,107,'#e0efe9',0)+
      box(x(30),56,2,114,green,0)+txt(x(30),49,'首开 30',green,13)+
      box(x(cutoff)-1,58,2,113,ink,0)+txt(x(cutoff)-14,49,'截点 '+cutoff,ink,13);
    m.clicks.forEach(({at,received,ad},i)=>{
      const y=83+i*54, c=i?b:a, ready=received<cutoff;
      s+=txt(24,y+5,ad,c,17,700)+txt(71,y,'点 '+at,c,14);
      s+='<path d="M'+x(at)+' '+(y-5)+' L'+x(received)+' '+(y+10)+'" stroke="'+c+'" stroke-width="2"/>'+box(x(at)-5,y-10,10,10,c,6);
      s+=box(x(received)-5,y+5,10,10,ready?c:muted,1);
      if (!ready) s+=box(x(received)-3,y+7,6,6,paper,0);
      s+=txt(i?222:103,y+21,'收 '+received,ready?c:muted,14);
    });
    s+=txt(200,188,'绿底 ['+(30-window+', 30)')+' 小时　·　只取截点前收到的点击',muted,14);
    ['A','B','未归因'].forEach((name,i)=>{
      const cx=75+i*125, value=[...balances,other][i];
      s+=box(cx-60,199,120,58,owner===(i===2?'unknown':name)?gold:faint)+
        txt(cx,220,name+' · '+opens[i]+' 次')+txt(cx,244,(value>0?'+':'')+value+' 元',ink,17,700);
    });
    return panel('i41 的 98 元归谁？　·　金色为归属',s+note('首开合计 '+opens.reduce((x,y)=>x+y)+'　　全账余额 '+(balances[0]+balances[1]+other)+' 元'));
  }

  function cost(row) {
    const {ad,gross,refund,fee,service,contribution,investment,balance,spend,production}=row;
    let s=txt(200,57,'扣除退款 '+refund+'、渠道费 '+fee+'、服务费 '+service,muted);
    const width=n=>n*.204;
    const threshold=width(contribution)+94;
    for (const [i,[name,n,color]] of [['毛收款',gross,b],['贡献',contribution,green],['总投入',investment,a]].entries()) {
      const y=88+51*i;
      s+=txt(48,y+12,name)+bar(94,y,width(n),222,color)+txt(354,y+12,n,color,17,700);
    }
    s+=box(threshold-1,124,2,97,ink,0)+txt(200,248,'投入 = 媒体 '+spend+' + 制作 '+production,ink,16);
    return panel(ad+' 的七日账单　·　单位为元',s+note('余额 '+balance+' 元　　打平媒体费 '+(contribution-production)+' 元'));
  }

  function lift(row) {
    const {n,value,baseline,lift}=row;
    const scale=330/1080, split=35+baseline*scale;
    let s=txt(200,61,'保留组 '+n+' 人贡献 '+value+' 元',ink,16)+txt(200,88,'换算到 1,000 人　'+value+' × '+(1000/n)+' = '+baseline+' 元',muted);
    s+=box(35,111,baseline*scale,32,b,0)+box(split,111,lift*scale,32,green,0);
    s+=txt(118,169,'蓝 · 基线 '+baseline,b)+txt(282,169,'绿 · 增量 '+lift,green);
    s+=box(145,193,220,22,a,0)+txt(255,241,'新增投入 720 元',a,16,680)+box(144,101,2,49,ink,0)+box(144,181,2,39,ink,0);
    return panel('独立试验　·　投放组贡献 1,080 元',s+note('增量余额 '+(lift-720)+' 元　　ROI '+m.pct(row.incremental_roi)));
  }
  return {funnel,route,cost,lift};
})(typeof module!=='undefined'?require('./bid-model.js'):Trial);
if (typeof module!=='undefined') module.exports=Figures;
