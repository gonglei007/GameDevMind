// All seven diagrams share state with the controls. Four are also used in Markdown.
const BridgeArt=(()=>{
  const life=typeof module==='undefined'?Life:require('./bridge-model.js');
  const sea='#113949',deep='#092938',white='#fbf9ef',mint='#81e1c8',sun='#ffda82',red='#ffad92',gray='#a5c3cd',slate='#295465';
  const box=(x,y,w,h,c,r=5)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}" rx="${r}"/>`;
  const line=(x,y,u,v,c,w=2,d='none')=>`<path d="M${x} ${y}L${u} ${v}" fill="none" stroke="${c}" stroke-width="${w}" stroke-dasharray="${d}"/>`;
  const txt=(x,y,s,c=white,n=19,a='middle')=>`<text x="${x}" y="${y}" font-size="${n}" fill="${c}" text-anchor="${a}">${s}</text>`;
  const dot=(x,y,r,c)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`;
  const draw=(title,body,note,showTitle=true)=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 450 310" role="img" aria-label="${title}，${note}" font-family="sans-serif"><title>${title}，${note}</title>${box(0,0,450,310,sea,0)}${showTitle?txt(18,31,title,mint,21,'start'):''}${body}${box(0,266,450,44,deep,0)}${txt(225,295,note,sun,18)}</svg>\n`;

  function timeline(p,r){
    let s='';
    for(let i=0;i<20;i++){
      const x=17+i%5*84,y=50+Math.floor(i/5)*51;
      s+=box(x,y,78,42,i<p.days?sun:slate)+txt(x+39,y+28,i+1,i<p.days?deep:gray);
    }
    return draw('一个月按 20 个工作日演练',s,'首轮 '+p.days+' 天 · 尚未承诺 '+r+' 天');
  }

  function pairs(p,r){
    let s='';
    [...p.pairs].forEach((v,i)=>{
      const x=17+i%4*105,y=51+Math.floor(i/4)*102;
      const c={R:mint,F:sun,X:gray}[v];
      s+=box(x,y,99,93,deep);
      for(const offset of [32,67]){
        s+=dot(x+offset,y+23,9,c)+box(x+offset-13,y+35,26,17,c,8);
      }
      s+=txt(x+49,y+79,{R:'换位再开',F:'只过桥',X:'未过桥'}[v],c,18);
    });
    return draw('一格一对 · 共八对搭档',s,'过桥 '+r.cleared+' 对 · 换位再开 '+r.replayed+' 对 · 门槛 4 对');
  }

  function capacity(p,r){
    let s='';
    const scale=13.5,x=109,cut=x+scale*p.budget;
    for(let i=0;i<4;i++){
      const n=i?p.cost:6,start=i?6+(i-1)*p.cost:0;
      const y=61+i*47;
      const label=i?'第 '+i+' 关':'共用';
      const left=x+scale*start;
      for(let j=0;j<n;j++)s+=box(left+j*scale,y,12,30,start+j>=p.budget?red:i?mint:sun,2);
      s+=txt(17,y+22,label+' · '+n,white,17,'start');
    }
    const anchor=p.budget>17?'end':'start';
    s+=line(cut,47,cut,244,red,2,'5 4')+txt(cut+(anchor==='start'?6:-6),56,'预算 '+p.budget,red,17,anchor);
    return draw('每格一人日 · 每关包含验收',s,'三关要 '+r.requested_days+' 人日 · 最多交付 '+r.levels+' 关');
  }

  function regions(p,r){
    let s=txt(226,68,'甲区 · 新服')+txt(366,68,'乙区 · 旧档');
    ['四项基础检查','旧档升级','可独立开放','范围判断'].forEach((title,i)=>{
      const y=82+44*i;
      s+=txt(18,y+25,title,gray,18,'start');
      for(const [j,region] of ['A','B'].entries()){
        const label=['通过',j?(p.upgrade?'B2 通过':'仅 B1'):'不适用',p.isolated?'可以':'不可以',r[region].length?'暂缓':'可提审'][i];
        const bad=['暂缓','仅 B1','不可以'].includes(label);
        s+=box(161+140*j,y,130,35,deep)+txt(226+140*j,y+25,label,bad?red:mint,18);
      }
    });
    return draw('候选包 B2 · 逐区核对',s,!p.isolated?'不能分区，先复核发布边界':r.B.length?'乙区仍缺当前包的升级记录':'两区均可进入发布评审');
  }

  function forecast(p,r){
    const supply=[p.stock],promise=[0];
    for(const n of p.weeks){supply.push(supply.at(-1)+n);promise.push(promise.at(-1)+p.rate);}
    const ceiling=Math.max(4,Math.ceil(Math.max(...supply,...promise)/4)*4);
    const X=i=>48+i*89,Y=v=>199-v/ceiling*135;
    let s=txt(18,31,'● 累计可用',mint,18,'start')+txt(177,31,'□ 累计承诺',sun,18,'start')+txt(432,31,'单位 · 关',gray,16,'end');
    for(let i=0;i<=4;i++){
      const n=i*ceiling/4;
      s+=line(42,Y(n),423,Y(n),slate,1)+txt(30,Y(n)+6,n,gray,16,'end');
      if(i&&r[i-1].short)s+=box(X(i)-24,52,48,154,'#713f39',4);
    }
    for(let i=0;i<=4;i++){
      if(i){
        s+=line(X(i-1),Y(supply[i-1]),X(i),Y(supply[i]),mint,3);
        s+=line(X(i-1),Y(promise[i-1]),X(i),Y(promise[i]),sun,3,'6 4');
      }
      const x=X(i),y=Y(promise[i]);
      s+=`<rect x="${x-8}" y="${y-8}" width="16" height="16" stroke="${sun}" stroke-width="2" fill="${sea}"/>`+
        dot(x,Y(supply[i]),5,mint)+txt(x,229,i?'第 '+i+' 周':'期初',white,17);
      if(i){
        const w=r[i-1];
        s+=txt(x,253,w.short?'缺 '+w.short:'余 '+w.stock,w.short?red:gray,17);
      }
    }
    const first=r.find(w=>w.short);
    const note=(first?'第 '+first.week+' 周首次少发':'四周都够')+' · 期初至少备 '+life.needed(p.weeks,p.rate)+' 关';
    return draw('累计可用与承诺',s,note,false);
  }

  function files(p,r){
    let s='';
    ['新版先写','旧版移动','新版复读'].forEach((label,i)=>{
      const y=57+70*i,drop=i>0&&!p.keep;
      s+=box(16,y,416,49,deep)+txt(75,y+32,label,gray)+txt(215,y+32,'位置 '+(i?3:2))+
        txt(356,y+32,drop?'承重缺失':'承重 8',drop?red:mint);
      if(i<2)s+=txt(216,y+65,'↓',sun);
    });
    return draw('桥板移动一次，再存再读',s,r?'位置和承重都还在':'位置正确，承重丢了');
  }

  function receipt(p,r){
    let s=txt(139,76,'当前记录')+txt(343,76,'导出文件');
    for(let i=0;i<2;i++){
      const y=95+65*i;
      s+=txt(35,y+31,'O'+(i+1),gray);
      const current=i===0?'V1':p.step?'V2':'待处理';
      const archived=i===0?'V1':p.step===2?'V2':'空';
      s+=box(67,y,146,48,deep)+txt(140,y+31,current,current==='待处理'?red:mint);
      s+=line(217,y+23,265,y+23,current===archived?mint:red,3,current===archived?'none':'4 5');
      s+=box(270,y,146,48,deep)+txt(343,y+31,archived,archived==='空'?red:mint);
    }
    s+=txt(225,245,'停购后的新单 O3 已拒绝',gray,17);
    return draw('关服后的两笔旧单',s,{hold:'争议未结 · 暂缓',pending:'先补 O2 的处置凭据',mismatch:'凭据已到 · 旧档仍是空的',review:'逐笔一致 · 可送人工复核'}[r.check]);
  }

  function render(stage,p){
    return [null,timeline,pairs,capacity,regions,forecast,files,receipt][stage](p,life.calculate(stage,life.inputs(stage,p)));
  }
  return {render};
})();
if(typeof module!=='undefined') module.exports=BridgeArt;
