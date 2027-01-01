// The same geometry is used in Markdown and on the interactive page.
const ArmArt=(({wheel})=>{
  const ink='#173f50', jade='#006f66', orange='#ae411e', sand='#ffcf65';
  const unit=.52, x=n=>60+unit*n, y=n=>116-unit*n;
  const xy=point=>[x(point[0]),y(point[1])];
  const dash='stroke-dasharray="5 4"';
  const line=(a,b,color=ink,w=2,attr='')=>'<line x1="'+a[0]+'" y1="'+a[1]+'" x2="'+b[0]+'" y2="'+b[1]+'" stroke="'+color+'" stroke-width="'+w+'" stroke-linecap="round" '+attr+'/>';
  const dot=(p,r,fill,color=ink,w=2)=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+r+'" fill="'+fill+'" stroke="'+color+'" stroke-width="'+w+'"/>';
  const label=(a,b,s,color=ink,anchor='start',size=16)=>'<text x="'+a+'" y="'+b+'" font-size="'+size+'" text-anchor="'+anchor+'" fill="'+color+'">'+s+'</text>';
  const trail=(points,color,width,extra='')=>'<polyline points="'+points.join(' ')+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" stroke-linejoin="round" '+extra+'/>';
  function svg(h,s) {
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 '+h+'" font-family="system-ui,sans-serif" font-weight="600">'+
      '<rect width="420" height="'+h+'" rx="14" fill="#f1f5ee"/>'+s+'</svg>';
  }
  function diagram(p,series,f) {
    const r=series.rows[f-15], S=xy([p.shift,0]), E=xy(r.E), W=xy(r.W), T=xy(r.T), O=xy([wheel,0]);
    const radius=p.radius*unit;
    let s='';
    for(let i=0;i<8;i++) s+=line([x(i*100),34],[x(i*100),292],'#d9e4dd',1);
    for(let i=-3;i<=1;i++) s+=line([12,y(i*100)],[410,y(i*100)],'#d9e4dd',1);
    s+=label(14,23,'第 '+f+' 帧　每格 100 mm')+label(406,23,'相差 '+r.gap.toFixed(2)+' mm',orange,'end');
    s+=dot(O,radius,'#f8e9ce','#b99462',6);
    for(let i=0;i<6;i++){
      const a=Math.PI*((f-15)/30+i/3);
      s+=line(O,[O[0]+radius*Math.sin(a),O[1]-radius*Math.cos(a)],'#c59c68',5);
    }
    s+=dot(O,7,'#936536','#ffedc7')+line(S,T,ink,1.5,dash);
    // Show only the portion of the outer reach circle near the wheel.
    const edge=[];
    for(let j=-26;j<=26;j++){
      const t=j*Math.PI/180;
      const pt=xy([p.shift+(p.a+p.b)*Math.cos(t),(p.a+p.b)*Math.sin(t)]);
      if(pt[1]>30) edge.push(pt);
    }
    s+=trail(edge,'#718b89',2,dash);
    s+=trail(series.rows.map(row=>xy(row.T)),orange,3);
    s+=trail(series.rows.map(row=>xy(row.W)),jade,3,'stroke-dasharray="3 3"');
    // Shoulder and elbow centres follow the exact two-link solution.
    s+=line(S,E,ink,24)+line(S,E,'#45728a',18)+line(E,W,ink,21)+line(E,W,'#589a99',15);
    s+=dot(S,12,ink)+dot(S,5,'white')+dot(E,10,'white')+dot(E,4,jade);
    s+=label(S[0],S[1]-22,'肩',ink,'middle');
    s+=label(E[0]-21,Math.min(293,E[1]+25),'肘',ink,'middle');
    s+=line(W,T,'white',6)+line(W,T,orange,3,dash)+dot(T,10,sand,orange,3)+dot(W,6,jade,'white');
    s+=label(14,319,'向右 +x　向上 +y')+label(406,319,'肩到目标 '+r.d.toFixed(2)+' mm',ink,'end');
    return svg(334,s);
  }
  function chart(series,f) {
    const {rows,peak}=series;
    const max=Math.max(100,Math.ceil(peak/50)*50);
    const X=k=>48+(k-15)*11.6, Y=n=>143-104*n/max;
    let s=label(14,21,'握点偏差 · mm')+label(405,21,'峰值 '+peak.toFixed(2),ink,'end');
    for(const value of [0,max/2,max])
      s+=line([48,Y(value)],[396,Y(value)],'#afc7bf',1)+label(40,Y(value)+5,value,ink,'end',14);
    for(const k of [15,20,25,30,35,40,45]) s+=label(X(k),164,k,ink,'middle',14);
    s+=line([48,Y(10)],[396,Y(10)],orange,1.5,dash);
    s+=trail(rows.map(r=>[X(r.f),Y(r.gap)]),ink,2);
    for(const row of rows) {
      if(row.solved) s+=dot([X(row.f),Y(row.gap)],4,jade,'white',1);
    }
    const here=[X(f),Y(rows[f-15].gap)];
    s+=line([X(f),34],[X(f),143],orange,1.5)+dot(here,6,sand,orange);
    s+=label(14,192,'第 '+f+' 帧　'+rows[f-15].gap.toFixed(2)+' mm',orange)+label(405,192,'求解 '+series.count+' 次',jade,'end');
    return svg(204,s);
  }
  return {diagram,chart,xy,unit};
})(typeof module==='undefined'?Arm:require('./arm.js'));
if(typeof module!=='undefined') module.exports=ArmArt;
