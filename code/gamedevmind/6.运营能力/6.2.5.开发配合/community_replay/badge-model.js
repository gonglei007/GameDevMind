// 同一批私下联系按不同键分组。公开帖子没有角色字段。
const Badge = (() => {
  const contacts = [
    ['c1','r1','G7','game',0], ['c2','r2','G7','game',2],
    ['c3','r1','G7','web',3], ['c4','r3','G7','game',4], ['c5','r2','P9','billing',5]
  ];
  function routing(mode = 'issue') {
    const keys = new Map();
    return contacts.map(row => {
      const [ref, role, subject] = row;
      const key = mode === 'issue' ? role + '/' + subject : mode === 'role' ? role : ref;
      if (!keys.has(key)) keys.set(key, keys.size + 1);
      return [...row, keys.get(key)];
    });
  }
  const discussion = shares => ({posts: 3 + shares, originals: 3, shares});
  const tickets = routing().filter((row, i, all) => all.findIndex(c => c[5] === row[5]) === i);
  function clock(now, limit) {
    const queue = {contacts: 5 + Number(now >= 30), tickets: tickets.length, open: 0,
      on_time: 0, overdue: 0, waiting: 0, reopens: 0};
    const rows = tickets.map(([,role,subject,,start,id], i) => {
      const first = [4,8,16,7][i];
      const waiting = now < first;
      const end = Math.min(now, first);
      const late = end - start > limit;
      const reopened = id === 1 && now >= 30;
      const closed = subject === 'G7' && now >= 25 && !reopened;
      if (!closed) queue.open++;
      if (reopened) queue.reopens++;
      if (waiting) queue.waiting++;
      if (late) queue.overdue++;
      else if (!waiting) queue.on_time++;
      return {id, role, start, end, waiting, late, closed, reopened, due: start + limit};
    });
    return {rows, queue};
  }

  const reported = new Set(tickets.filter(c => c[2] === 'G7').map(c => c[1]));
  const amounts = [[10,null,10,null,10], [10,10,10,10,10], [10,10,10,10,10], [10,5,10,15,10]];
  function snapshot(step) {
    return amounts[step].map((amount,i) => {
      const role = 'r' + (i+1);
      return {role, reported: reported.has(role), amount, visible: amount !== null && (i !== 2 || step >= 2)};
    });
  }
  function audit(rows, complete = true) {
    if (!complete || !rows.length) return {status: 'unknown'};
    const missing = [], silent = [], wrong = [], unverified = [];
    for (const {role, reported, amount, visible} of rows) {
      if (amount === null) {
        missing.push(role);
        if (!reported) silent.push(role);
      } else if (amount !== 10) wrong.push(role);
      else if (!visible) unverified.push(role);
    }
    const status = missing.length || wrong.length ? 'reconcile' : unverified.length ? 'verify' : 'review';
    return {status, missing, silent, wrong, unverified};
  }
  function bulletin({status}) {
    const stages = {unknown:'调查中', reconcile:'核对发放记录中', verify:'复查游戏内显示中', review:'等待恢复评审'};
    return {activity:'公会远征', stage:stages[status]};
  }
  const minutes = [14,15,16,25,30];
  function replay() {
    const checkpoints = [0,1,2].map(step => audit(snapshot(step)));
    const report = {discussion:discussion(5), checkpoints, routing:routing()};
    for (const now of minutes) report['at'+now] = clock(now,10).queue;
    report.offset = audit(snapshot(3));
    report.incomplete = audit(snapshot(2),false);
    report.open_subjects = clock(30,10).rows.filter(t => !t.closed).map(t => tickets[t.id-1][2]);
    report.public = checkpoints.map(bulletin);
    return report;
  }
  function matches(data, expected = replay()) {
    if (data === expected) return true;
    if (!data || !expected || typeof data !== 'object' || typeof expected !== 'object') return false;
    const keys = Object.keys(expected);
    return Array.isArray(data) === Array.isArray(expected) && keys.length === Object.keys(data).length &&
      keys.every(k => Object.hasOwn(data,k) && matches(data[k],expected[k]));
  }
  return {matches, routing, discussion, clock, snapshot, audit, bulletin, minutes, replay};
})();
if (typeof module !== 'undefined') module.exports = Badge;
