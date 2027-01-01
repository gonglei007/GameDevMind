const ClueArt=(()=>{
  const model=typeof module!=='undefined'?require('./clue-model.js'):Clue;
  const base='#102e3d',sea='#194556',gold='#ffd27c',fog='#accbd0',aqua='#82e4ca',paper='#fff7dc';
  const label=(x,y,t,c=paper,size=16,align='middle')=>
    `<text x="${x}" y="${y}" fill="${c}" font-size="${size}" text-anchor="${align}">${t}</text>`;
  const line=(path,c,w=2,dash='none')=>
    `<path d="${path}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${dash}"/>`;
  const dot=(x,y,r,c)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`;
  const svg=(h,s)=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 392 ${h}" font-family="system-ui,sans-serif"><rect width="392" height="${h}" fill="${base}" rx="15"/>${s}</svg>`;
  const xs=[66,196,326];
  function map({book,path,step}){
    const reach=path==='LL'?0:2, at=Math.min(reach,step);
    let s=`<path fill="${sea}" d="M0 67 Q58 46 141 70 T300 56 L392 54 V217 Q301 198 232 218 T0 207Z"/>
      <path fill="#315865" d="M10 26 Q22 11 55 22 Q70 4 91 20 Q107 14 119 37 L115 48 L11 48 Z"/>`;
    s+=label(64,40,'雾中  ?',paper,17)+label(136,32,'两短只能报方位',fog,16,'start');
    s+=line('M56 56 Q66 62 76 56 M48 64 Q66 75 84 64',gold,2);
    s+=line('M13 142H379',fog,1,'3 6')+line('M13 142H'+xs[reach],aqua,3);
    s+=line('M23 114l9 -12 8 10 13 -20 13 23 12 -9 7 9M14 119H92',fog,2);
    s+=line('M171 111L191 96H227M171 118L191 103H227',fog,3);
    s+=line('M303 97h22v20h30V97h17 M310 84v6h55v-6',fog,3);
    for(const [i,x] of xs.entries()){
      const active=i<=reach;
      s+=label(x,91,model.places[i],active?paper:fog,17);
      s+=dot(x,142,6,active?aqua:fog)+dot(x,142,3,base);
      if(i===at){
        s+=`<path d="M${x-17} 133 h34 l-8 12 h-18Z" fill="${gold}" stroke="${base}"/>`;
        s+=line(`M${x} 130v-16l11 9h-11`,gold,2);
      }
      if(book===i){
        s+=line(`M${x} 154v11`,gold);
        s+=`<rect x="${x-45}" y="167" rx="6" width="90" height="30" fill="${gold}"/>`;
        s+=label(x,188,'值夜簿',base,16);
      }
    }
    const missed=book<3&&book>reach;
    const note=missed?'航线不到查簿处':book===3?'全程不查簿':book<=at?'已查簿 · 来船未确认':'尚未走到查簿处';
    return svg(273,s+label(16,239,model.routes[path],aqua,16,'start')+
      label(376,239,note,gold,16,'end')+label(196,261,'航向向右 · 实线为所选航线 · 位置示意',fog,14));
  }
  function graph({path,step,book}){
    const xy={L:[62,66],LL:[279,66],LD:[62,163],LDL:[279,163],LDD:[279,255]};
    let s=label(15,26,'绿线  所选航迹',aqua,15,'start')+label(375,26,'金框  已查簿',gold,15,'end');
    for(const [key,[x,y]] of Object.entries(xy)){
      const active=path.startsWith(key);
      const read=model.stages(key==='L'||key==='LD'?'LDL':key,book)[key.length-1].read;
      const tag={L:'暗礁',LL:'守灯待援',LD:'东堤',LDL:'留灯引航',LDD:'留油备航'}[key];
      if(key!=='L'){
        const edge={LL:'M109 66H213l-7 -5m7 5l-7 5',LD:'M62 89V139l-5 -7m5 7l5 -7',LDL:'M109 163H213l-7 -5m7 5l-7 5',LDD:'M62 187V255H213l-7 -5m7 5l-7 5'}[key];
        s+=line(edge,active?aqua:'#758f97',active?4:2);
        const [tx,ty]=key==='LD'?[91,118]:[157,y-9];
        s+=label(tx,ty,key.endsWith('L')?'点灯':'直航',active?paper:fog,15);
      }
      const w=key==='L'||key==='LD'?92:128;
      s+=`<rect x="${x-w/2}" y="${y-21}" width="${w}" height="42" rx="8" stroke="${read?gold:'#67868e'}" stroke-width="${read?3:1}" fill="${active?'#22595d':sea}"/>`;
      s+=label(x,y+6,tag,active?paper:fog,17);
      if(active&&step===key.length-1)s+=dot(x+w/2-9,y-12,4,paper);
    }
    const n=model.count(book);
    s+=label(196,309,`暗礁决定前 ${n.first}/3　东堤决定前 ${n.second}/2　结尾 ${n.endings}/3`,paper,15);
    return svg(341,s+label(196,330,'各时点已查簿的路线数 / 能到该时点的路线数',fog,14));
  }
  return {map,graph};
})();
if(typeof module!=='undefined')module.exports=ClueArt;
