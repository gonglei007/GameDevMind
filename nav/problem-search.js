// Static, deterministic search. Document title filters are independent of this index.
function createProblemSearch(problems) {
  function normalize(text) {
    return text.normalize('NFKC').toLowerCase().trim()
      .replace(/账号|帐户|账户/g, '帐号')
      .replace(/没(?:有)?到帐|没有到账|未到[帐账]|不到账/g, '没到账')
      .replace(/登陆/g, '登录')
      .replace(/进不了游戏|进不去游戏/g, '进不去')
      .replace(/越来越卡/g, '越玩越卡')
      .replace(/低帧率/g, '帧率低')
      .replace(/切换地图|换地图|切地图|切换场景|换场景/g, '切场景')
      .replace(/重新打开|再打开/g, '重开')
      .replace(/热更新/g, '热更')
      .replace(/帧数|fps/g, '帧率')
      .replace(/发奖品|发奖励/g, '发奖')
      .replace(/重复发放/g, '重复发奖')
      .replace(/导表/g, '配置导出')
      .replace(/回滚/g, '回退')
      .replace(/掉线/g, '断线')
      .replace(/重新连接/g, '重连')
      .replace(/伺服器|服务端/g, '服务器');
  }

  const index = problems.map(problem => {
    const title = normalize(problem.title);
    const terms = problem.terms.map(normalize);
    const symptoms = normalize(problem.symptoms);
    const related = problem.related.map(normalize);
    return {problem, title, terms, symptoms, related};
  });

  // Only split a joined phrase if every part has support in the same problem.
  // Never silently drop an unknown keyword or match a single character at a time.
  function joined(row, word) {
    if (word.length < 4 || word.length > 48) return false;
    const reachable = new Set([0]);
    for (const start of reachable) {
      for (const term of row.terms) {
        if (term.length < 2 || !word.startsWith(term, start)) continue;
        const end = start + term.length;
        if (end === word.length) return true;
        reachable.add(end);
        if ('后时又就的了'.includes(word[end])) reachable.add(end + 1);
      }
    }
    return false;
  }

  function score(row, word) {
    if (row.title === word) return 12;
    if (row.terms.includes(word)) return 10;
    if (row.title.includes(word)) return 9;
    if (row.symptoms.includes(word)) return 8;
    if (row.terms.some(term => term.includes(word))) return 5;
    if (joined(row, word)) return 4;
    if (row.related.some(label => label.includes(word))) return 2;
    return 0;
  }

  return query => {
    if (!query.trim()) return problems;
    const phrase = normalize(query).replace(/^(请问|为什么|怎么解决)/, '')
      .replace(/(怎么办|怎么处理|怎么解决|咋办)[?？!！。]*$/, '');
    const words = [...new Set(phrase.split(/[\s,、;:!?。/]+/).filter(Boolean))];
    if (!words.length) return [];
    const results = [];
    for (const row of index) {
      const scores = words.map(word => score(row, word));
      if (scores.every(Boolean)) {
        results.push({problem:row.problem, score:scores.reduce((a,b)=>a+b,0)});
      }
    }
    return results.sort((a,b)=>b.score-a.score).map(result=>result.problem);
  };
}
