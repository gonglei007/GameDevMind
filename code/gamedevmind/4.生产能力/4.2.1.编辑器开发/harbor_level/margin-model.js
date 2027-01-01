// A replay stops before pickup. Distances are exact on the unit-cost, two-way grid.
const Tide = (() => {
  const tracks = {main:'RRRRRRRR', south:'RDDRRRRUURRR'};
  const defaults = {profile:'open',track:'main',step:5,budget:16};
  function build(data,id) {
    const {grid,radius,profiles}=data;
    const profile=profiles.find(p=>p.id===id);
    const width=grid[0].length, cells=grid.join('');
    const pass=profile.gap>2*radius;
    const moves={U:-width,L:-1,R:1,D:width};
    const start=cells.indexOf('S'),lamp=cells.indexOf('B'),port=cells.indexOf('G');
    const neighbors=p=>Object.values(moves).map(n=>n+p)
      .filter(n=>cells[n] && cells[n]!=='#' && (cells[n]!=='X'||pass));
    // Breadth first from the destination. Choose only edges descending by one.
    function field(target) {
      const dist=new Map([[target,0]]), queue=[target];
      for(const p of queue) for(const n of neighbors(p)) {
        if(dist.has(n))continue;
        dist.set(n,dist.get(p)+1);
        queue.push(n);
      }
      function paths(p){
        if(p===target)return [[p]];
        return neighbors(p).filter(n=>dist.get(n)===dist.get(p)-1)
          .flatMap(n=>paths(n).map(tail=>[p,...tail]));
      }
      return {dist,paths};
    }
    const pickup=field(lamp),home=field(port);
    const returns=home.paths(lamp),back=home.dist.get(lamp);
    const min=pickup.dist.get(start)+back;
    const routes=pickup.paths(start).length*returns.length;
    function trace(track,budget){
      let p=start;
      return Array.from({length:tracks[track].length+1},(_,step)=>{
        if(step)p+=moves[tracks[track][step-1]];
        const toLamp=pickup.dist.get(p),need=toLamp+back;
        return {step,p,toLamp,need,margin:budget-step-need};
      });
    }
    return {cells,width,pass,profile,min,routes,radius,back,returns,trace,pickup};
  }

  function replay(data,state){
    const {profile,track,step,budget}=state;
    const level=build(data,profile);
    const trail=level.trace(track,budget);
    const here=trail[step];
    const firstLost=trail.findIndex(r=>r.margin<0);
    return {...level,...state,profile:level.profile,trail,here,firstLost,
      history:trail.slice(0,step+1).map(r=>r.p),options:level.pickup.paths(here.p)};
  }

  function verify(data,csv) {
    const rows=data.profiles.map(({id})=>{
      const {pass,profile,min}=build(data,id);
      return [id,Number(pass),Number(!profile.curtain),min].join(',');
    });
    if(rows.length!==4 || ['profile,pass,visible,steps',...rows].join('\n')!==csv.trim().replaceAll('\r',''))
      throw Error('capture does not match the map');
    return true;
  }

  function query(data,params){
    const profile=params.get('profile'), track=params.get('track');
    const budget=Number(params.get('budget')), step=Number(params.get('step'));
    if(!Object.hasOwn(tracks,track)||!data.profiles.some(p=>p.id===profile)||
       !params.has('step')||!Number.isInteger(step)||step<0||step>tracks[track].length||
       !Number.isInteger(budget)||budget<12||budget>22||budget<build(data,profile).min) return null;
    return {profile,track,budget,step};
  }
  function encode({profile,track,budget,step}){
    return new URLSearchParams({profile:profile.id??profile,track,budget,step}).toString();
  }
  return {tracks,defaults,build,replay,verify,query,encode};
})();
if(typeof module!=='undefined')module.exports=Tide;
