// This renderer also produces the article's diagrams without a browser.
const drawWharf = (({cells, xy, mud}) => {
  const x = i => 55 + (xy(i)[0] - 1) * 80, y = i => 52 + (xy(i)[1] - 1) * 76;
  const text = (a,b,s,size=14,color='#344d51') =>
    '<text x="'+a+'" y="'+b+'" font-size="'+size+'" fill="'+color+'">'+s+'</text>';
  return (map, frame, failed = false) => {
    const {current, closed, open, score, route, next} = frame;
    let tiles = '', marks = '';
    for (const i of cells) {
      const a = x(i), b = y(i), [col,row] = xy(i);
      if (row === 1) marks += text(a,13,col);
      if (col === 1) marks += text(8,b+5,row);
      const wall = map.walls.has(i), wet = i === mud && map.weight > 1;
      const fill = wall ? '#425660' : wet ? 'url(#silt)' : closed.has(i) ? '#bee1db' : '#fffdf5';
      const line = current === i ? '#b23819' : open.has(i) ? '#116b80' : '#b8c8c2';
      tiles += '<rect x="'+(a-38)+'" y="'+(b-35)+'" width="76" height="70" rx="8" fill="'+fill+
        '" stroke="'+line+'" stroke-width="'+(current===i?3:open.has(i)?2:1)+'"'+
        (open.has(i)?' stroke-dasharray="5 3"':'')+'/>';
      if (wall) {
        marks += '<path d="M'+(a-21)+' '+(b-20)+'l42 40m0 -40l-42 40" stroke="#86989d" stroke-width="4"/>';
        continue;
      }
      if (i === map.start || i === map.goal)
        marks += text(a-23,b-15,i===map.start?'起':'终',16,'#154a53');
      if (wet) marks += text(a+15,b+28,'泥'+map.weight,14,'#783e0f');
      if (i === next && current !== map.goal) marks += text(a+22,b-16,'▼',15,'#006681');
      if (Number.isFinite(score[i])) {
        const dark = i === current || (!failed && route.includes(i));
        marks += '<circle cx="'+a+'" cy="'+b+'" r="15" fill="'+
          (i===current?'#a63718':dark?'#125952':'#ffffff')+'"/>';
        marks += text(a,b+6,score[i],18,dark?'white':'#143d44');
      }
    }
    const trace = failed || route.length < 2 ? '' : '<polyline points="'+
      route.map(i=>x(i)+','+y(i)).join(' ')+'" fill="none" stroke="#125952" stroke-linejoin="round" stroke-width="6"/>';
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 416 244" font-family="system-ui,sans-serif" font-weight="650" text-anchor="middle">'+
      '<defs><pattern id="silt" patternUnits="userSpaceOnUse" width="9" height="9"><rect width="9" height="9" fill="#fae4af"/><path d="M0 9L9 0" stroke="#ebca85" stroke-width="2"/></pattern></defs>'+
      '<rect width="416" height="244" rx="10" fill="#f2f5ec"/>'+tiles+trace+marks+'</svg>';
  };
})(typeof module !== 'undefined' ? require('./search.js') : Wharf);
if (typeof module !== 'undefined') module.exports = drawWharf;
