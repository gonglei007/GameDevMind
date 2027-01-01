// Numbers follow Quay.shader and Display.shader. Distances in this teaching model are mm.
const QuayModel = (() => {
  const rad = deg => deg*Math.PI/180;
  const degrees = r => r*180/Math.PI;
  const ground = degrees(Math.acos(.84/Math.hypot(-.8,.84,-.4)));
  const facing = angle => Math.max(0, angle === 90 ? 0 : Math.cos(rad(angle)));
  const fmt = (x,places=2) => Number(x.toFixed(places)).toString();
  const tint = [226,196,157], fill = [.22,.29,.44], sun = [2.6,2.16,1.54];
  function light(angle, visible) {
    if (!Number.isFinite(angle) || angle<0 || angle>90 || typeof visible!=='boolean')
      throw Error('无效的光照条件');
    const c = facing(angle);
    const linear = tint.map((v,i)=>(v/255)**2.2*(fill[i]+(visible?sun[i]*c:0)));
    const encode = value => Math.round(255*Math.min(1,value)**(1/2.2));
    return {angle,c,visible,linear,raw:linear.map(encode),mapped:linear.map(x=>encode(x/(1+x)))};
  }
  const initial = {angle:80, span:28, resolution:2048, offset:45, fixed:35, adaptive:false};
  function compare({angle,span,resolution,offset,fixed,adaptive}) {
    if (![angle,span,resolution,offset,fixed].every(Number.isFinite) || angle<0 || angle>89 ||
        span<=0 || resolution<=0 || Math.abs(offset)>=50 || fixed<0)
      throw Error('无效的阴影条件');
    const pitch=1000*span/resolution, diagonal=pitch*Math.SQRT2;
    const d=diagonal*offset/100, slope=Math.tan(rad(angle)), delta=d*slope;
    const auto=Math.min(150,Math.max(15,11/Math.max(facing(angle),.05)));
    const bias=adaptive?auto:fixed;
    // Two distinct probes. The second compares against a real blocker at a fixed gap.
    return {pitch,diagonal,d,slope,delta,auto,bias,lit:delta<=bias,cast:80>bias};
  }
  return {light,compare,initial,ground,fmt,rad,degrees,tint,fill,sun};
})();
if(typeof module!=='undefined') module.exports=QuayModel;
