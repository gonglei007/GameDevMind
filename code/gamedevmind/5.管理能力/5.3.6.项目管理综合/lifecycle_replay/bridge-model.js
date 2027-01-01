const Life=(()=>{
  const fresh=()=>({days:2,pairs:'RRRFFFXX',budget:16,cost:4,upgrade:false,isolated:true,
    stock:3,rate:2,weeks:[1,1,1,1],keep:false,step:0,dispute:false});
  const names=['立项','原型','制作','发行','运营','迭代','收尾'];
  const inputs=(stage,p)=>[null,[p.days],[p.pairs],[p.budget,p.cost],[p.upgrade,p.isolated],
    [p.stock,p.rate,p.weeks],[p.keep],[p.step,p.dispute]][stage];

  function calculate(stage,values){
    const [a,b,c]=values;
    switch(stage){
      case 1:return 20-a;
      case 2:{
        const pairs=a.length,cleared=[...a].filter(v=>v!=='X').length,replayed=[...a].filter(v=>v==='R').length;
        return {pairs,cleared,replayed,slice_trial:replayed>=4};
      }
      case 3:{
        const levels=Math.min(3,Math.floor((a-6)/b));
        return {requested_days:6+3*b,levels,days_left:levels?a-6-levels*b:a};
      }
      case 4:{
        const A=[],B=a?[]:['upgrade'];
        if(!b){A.push('isolation');B.push('isolation');}
        return {A,B};
      }
      case 5:{
        let stock=a;
        return c.map((incoming,i)=>{
          const shipped=Math.min(stock+incoming,b);
          stock+=incoming-shipped;
          return {week:i+1,shipped,stock,short:b-shipped};
        });
      }
      case 6:{
        const save={position:2,load_limit:8};
        const old=readOldSave(save,a);
        old.position++;
        const restored=JSON.parse(JSON.stringify(old));
        return restored.position===3&&restored.load_limit===8;
      }
      case 7:{
        const current={O1:'V1',O2:a>0?'V2':null};
        const file={O1:'V1',O2:a===2?'V2':null};
        const check=b?'hold':!current.O2?'pending':file.O2!==current.O2?'mismatch':'review';
        return {new_order:'rejected',check,retry:a?'duplicate':null};
      }
    }
  }

  function readOldSave(save,preserve){
    const copy=JSON.parse(JSON.stringify(save));
    return preserve?copy:{position:copy.position};
  }

  // Smallest initial stock that covers every deadline, even if the last batch is large.
  function needed(incoming,rate){
    let gap=0,peak=0;
    for(const n of incoming){gap+=rate-n;peak=Math.max(peak,gap);}
    return peak;
  }

  const key=(stage,values)=>JSON.stringify([stage,values]);
  function verify(records){
    const seen=new Set();
    if(!Array.isArray(records)||records.length!==18) throw Error('missing cases');
    for(const {stage,inputs:args,result} of records){
      const id=key(stage,args);
      if(stage<2||stage>7||seen.has(id)||JSON.stringify(calculate(stage,args))!==JSON.stringify(result))
        throw Error('replay differs');
      seen.add(id);
    }
    return seen;
  }
  return {names,inputs,fresh,calculate,needed,key,verify};
})();
if(typeof module!=='undefined') module.exports=Life;
