const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const b = require('./badge-model.js');
const art = require('./badge-art.js');

function check(write = false) {
  const saved = JSON.parse(fs.readFileSync(path.join(__dirname,'badge-replay.json'),'utf8'));
  assert.deepEqual(b.replay(),saved);
  assert.ok(b.matches(saved));
  for (const [mode,ids] of Object.entries({contact:'12345',role:'12132',issue:'12134'}))
    assert.equal(b.routing(mode).map(c=>c[5]).join(''),ids);
  for (let shares=0; shares<=10; shares++)
    assert.deepEqual(b.discussion(shares),{posts:3+shares, originals:3, shares});

  for (let now=5; now<=30; now++) {
    for (let limit=5; limit<=15; limit++) {
      const q = b.clock(now,limit).queue;
      assert.equal(q.overdue, Number(now>2+limit && limit<6)+Number(now>4+limit && limit<12));
      assert.equal(q.waiting, [4,8,16,7].filter(t=>now<t).length);
      assert.equal(q.on_time, 1+Number(now>=7)+Number(now>=8 && limit>=6)+Number(now>=16 && limit>=12));
      assert.equal(q.open, now<25?4:now===30?2:1);
    }
  }
  // 每个角色独立取缺记录、错额、显示待查、正常四种状态。
  for (let code=0; code<1024; code++) {
    const rows = b.snapshot(2);
    const groups = [[],[],[],[]];
    rows.forEach((r,i)=>{
      const state = code >> (2*i) & 3;
      groups[state].push(r.role);
      r.amount = [null,0,10,10][state];
      r.visible = state===3;
    });
    const [missing,wrong,unverified,good] = groups;
    const status = good.length===5?'review':good.length+unverified.length===5?'verify':'reconcile';
    const silent = missing.filter(id=>['r4','r5'].includes(id));
    assert.deepEqual(b.audit(rows),{status,missing,silent,wrong,unverified});
    assert.deepEqual(b.audit(rows,false),{status:'unknown'});
    assert.deepEqual(Object.keys(b.bulletin(b.audit(rows))),['activity','stage']);
  }
  const figures = {
    contacts:art.contacts(b.routing(),5), clock:art.clock(b.clock(15,10),15),
    missing:art.matrix(b.snapshot(0),true), offset:art.matrix(b.snapshot(3),true)
  };
  for (const [name,svg] of Object.entries(figures)) {
    const file = path.join(__dirname,'badge-'+name+'.svg');
    if (write) fs.writeFileSync(file,svg);
    assert.equal(fs.readFileSync(file,'utf8').replaceAll('\r\n','\n'),svg);
  }
}
module.exports = check;
if (require.main===module) check(process.argv.includes('--write'));
