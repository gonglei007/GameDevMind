// No external assets. The article and live lab render the same voyage and budget.
const BudgetArt=(()=>{
  const b=typeof module==='undefined'?Beacon:require('./budget-model.js');
  const sea='#123445',deep='#092737',light='#f2f8f0',mint='#7be3c9',gold='#ffda7e',red='#ffad91',quiet='#adc6d2';
  const label=(x,y,s,c=light,size=17,align='middle')=>
    `<text x="${x}" y="${y}" fill="${c}" font-size="${size}" text-anchor="${align}">${s}</text>`;
  const rect=(x,y,w,h,fill,r=0)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
  const svg=(title,h,content)=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 432 ${h}" role="img" font-family="sans-serif" aria-label="${title}"><title>${title}</title>${rect(0,0,432,h,sea)}${content}</svg>\n`;
  function map(p,keys){
    const r=b.replay(p,keys),route=b.stops(p),dx=384/route.length;
    let s=rect(0,0,432,39,deep)+label(14,26,b.names[p.map]+'  /  目标 '+p.goal+' 分',mint,18,'start')+
      label(416,26,'直航每段 1 格',light,16,'end');
    route.forEach((stop,i)=>{
      const x=24+i*dx,c=x+dx/2,next=x+dx;
      const lit=r.accepted[i]==='L',direct=r.accepted[i]==='D';
      const lamp=lit?gold:quiet;
      const path=(d,on,color)=>`<path d="${d}" fill="none" stroke="${on?color:'#688b9b'}" stroke-width="${on?5:2}" stroke-dasharray="${on?'none':'5 5'}" stroke-linejoin="round"/>`;
      s+=label(c,63,stop.name,lit?gold:light,19)+label(c,85,stop.cost+' 格 · '+stop.points+' 分',gold,16);
      s+=`<g transform="translate(${c} 127)">
        <path d="M-29 5l12-9 12 4 16-6 18 11Z" fill="#598191"/>
        <path d="M-11 1l4-23H7l4 23Z" fill="#e7dfc9"/>
        <path d="M-9-11H9l1 6h-20Z" fill="#cb6743"/>
        <path d="M-10-24L0-35L10-24Z" fill="${lamp}"/>
        <rect x="-7" y="-24" width="14" height="7" fill="${lit?gold:'#436573'}"/>
${lit?'<path d="M-12-21h-15M12-21h15" stroke="#ffda7e" stroke-width="3"/>':''}
      </g>`;
      s+=path(`M${x} 190L${c-15} 143H${c+15}L${next} 190`,lit,gold)+
        path(`M${x} 190H${next}`,direct,mint)+
        label(c,171,'多花 '+(stop.cost-1),lit?gold:quiet,15);
      s+=`<circle cx="${x}" cy="190" r="5" fill="${i<=r.leg?mint:quiet}"/>`;
    });
    const x=24+dx*r.leg;
    s+='<path d="M402 181v-22l18 6-18 6" stroke="#f4f8ee" fill="#e47950" stroke-width="2"/>';
    s+=`<g transform="translate(${x} 190)"><path d="M-18-5H18L9 7H-10Z" fill="${r.status==='sunk'?red:gold}" stroke="${deep}" stroke-width="2"/><path d="M-1-7v-21l13 18Z" fill="#fff6d6"/></g>`;
    s+=label(24,216,'起点',quiet,15)+label(408,216,'港口',quiet,15);
    const status={sunk:'搁浅',home:r.pass?'达标':'已返港',refused:'付不起',sailing:'航行中'}[r.status];
    s+=label(216,217,status+' · 暂存 '+r.bank+' · 结算 '+r.score,['sunk','refused'].includes(r.status)?red:light,17);
    s+=rect(0,230,432,82,deep);
    for(let i=0;i<p.fuel;i++){
      const color=i>=r.oil?'#365463':i<r.reserve?mint:gold;
      s+=rect(18+i*40,244,34,20,color,4);
    }
    s+=label(414,261,'余 '+r.oil+' 格',light,18,'end');
    const note=r.status==='home'?'余油不加分':r.free<0?'还差 '+(-r.free)+' 格':'可绕路 '+r.free+' 格';
    s+=label(18,294,'直航至少 '+r.reserve+' 格',mint,17,'start')+label(414,294,note,r.free<0?red:gold,17,'end');
    return svg(b.names[p.map]+' '+r.attempt+' '+status+'，余油 '+r.oil+'，结算 '+r.score+' 分',312,s);
  }
  function chart(p){
    const v=b.solve(p);
    const n=v.plans.at(-1).extra+1;
    let s=label(14,25,'额外油耗',quiet,16,'start')+label(414,25,'目标 '+p.goal+' 分 · 可多花 '+v.budget+' 格',gold,17,'end');
    for(let cost=0;cost<n;cost++){
      const y=38+cost*44,can=cost<=v.budget;
      s+=rect(10,y,412,40,can?'#215060':deep,5);
      s+=label(49,y+26,'+'+cost,can?mint:quiet,18);
      v.plans.filter(t=>t.extra===cost).forEach((t,i)=>{
        const best=v.winners.includes(t);
        const x=91+163*i;
        s+=rect(x,y+4,154,32,best?gold:can?'#356878':'#143344',5);
        s+=label(x+77,y+26,t.keys+' · '+t.points+' 分'+(v.pass.includes(t)?' ✓':''),best?deep:can?light:quiet,17);
      });
    }
    if(v.budget<n-1) s+=rect(12,79+44*v.budget,408,2,red);
    const end=38+44*n;
    s+=label(14,end+21,'金底为最高分 · ✓ 达标',gold,16,'start')+
      label(418,end+21,v.budget<n-1?'线下油不够':'全部能返港',v.budget<n-1?red:mint,16,'end');
    s+=label(216,end+48,'D 直航 · L 点灯 · 格内为计划灯分',light,16);
    return svg(b.names[p.map]+'，最高 '+v.best+' 分，达标 '+v.pass.length+' 条，最优 '+v.winners.map(t=>t.keys).join('、'),end+60,s);
  }
  return {map,chart};
})();
if(typeof module!=='undefined') module.exports=BudgetArt;
