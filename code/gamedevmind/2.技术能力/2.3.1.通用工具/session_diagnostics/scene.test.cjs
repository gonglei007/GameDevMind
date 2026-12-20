const test = require('node:test');
const assert = require('node:assert/strict');

class Scene {
  open() {
    this.current = Symbol('entry');
    this.node = null;
  }
  exit() {
    this.current = null;
    this.node = null;
  }
  async load(promise) {
    const entry = this.current;
    try {
      const value = await promise;
      if (!entry || entry !== this.current) return 'stale';
      this.node = value;
      return 'shown';
    } catch (error) {
      if (!entry || entry !== this.current) return 'discarded-error';
      throw error;
    }
  }
}

test('show current result', async () => {
  const s = new Scene();
  s.open();
  assert.equal(await s.load(Promise.resolve(8)), 'shown');
  assert.equal(s.node, 8);
});

test('ignore success across reentry', async () => {
  const s = new Scene();
  s.open();
  const pending = s.load(Promise.resolve(80));
  s.exit();
  s.open();
  assert.equal(await pending, 'stale');
  assert.equal(s.node, null);
});

test('observe failure after exit', async () => {
  const s = new Scene();
  s.open();
  const pending = s.load(Promise.reject(new Error('late')));
  s.exit();
  assert.equal(await pending, 'discarded-error');
  assert.equal(s.node, null);
});

test('surface current failure', async () => {
  const s = new Scene();
  s.open();
  await assert.rejects(s.load(Promise.reject(new Error('offline'))), /offline/);
});
