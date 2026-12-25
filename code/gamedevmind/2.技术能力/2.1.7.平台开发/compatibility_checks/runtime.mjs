import common from './common.cjs';

const events = [];
let release;
const pending = new Promise(resolve => { release = resolve; });
const late = pending.then(() => events.push('side-effect'));
const winner = await Promise.race([late, Promise.resolve('deadline')]);
events.push(winner);
release();
await late;
console.log(JSON.stringify({node: process.versions.node, esm: typeof require, common, events}));
