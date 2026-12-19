import test from 'node:test';
import assert from 'node:assert/strict';
import { createLendingActionClient } from '../src/services/api/lendingActions.js';

const success = (id) => ({
  ok: true,
  headers: { get: () => 'application/json' },
  json: async () => ({ data: { id } }),
});

test('a failed submission retains the request key for a retry', async () => {
  const keys = [];
  let generated = 0;
  const post = createLendingActionClient({
    createKey: () => 'key-' + ++generated,
    getAccessToken: async () => 'test-access-token',
    fetchRequest: async (url, options) => {
      assert.equal(url, '/api/v1/applications');
      assert.equal(options.headers.Authorization, 'Bearer test-access-token');
      keys.push(options.headers['Idempotency-Key']);
      if (keys.length === 1) throw new Error('Connection interrupted');
      return success('application-1');
    },
  });
  await assert.rejects(post('/applications', { amount: 10000 }), /could not be reached/);
  assert.deepEqual(await post('/applications', { amount: 10000 }), { id: 'application-1' });
  assert.deepEqual(keys, ['key-1', 'key-1']);
  await post('/applications', { amount: 10000 });
  assert.deepEqual(keys, ['key-1', 'key-1', 'key-2']);
});

test('simultaneous submissions share one request and result', async () => {
  let calls = 0;
  let complete;
  const post = createLendingActionClient({
    createKey: () => 'key',
    getAccessToken: async () => 'test-access-token',
    fetchRequest: () => {
      calls++;
      return new Promise((resolve) => { complete = resolve; });
    },
  });
  const first = post('/applications', { amount: 10000 });
  const second = post('/applications', { amount: 10000 });
  assert.equal(first, second);
  await new Promise((resolve) => setImmediate(resolve));
  complete(success('application-1'));
  assert.deepEqual(await first, { id: 'application-1' });
  assert.equal(calls, 1);
});

test('an incomplete response retains the key for the next attempt', async () => {
  const keys = [];
  let generated = 0;
  const post = createLendingActionClient({
    createKey: () => 'key-' + ++generated,
    getAccessToken: async () => 'test-access-token',
    fetchRequest: async (_, options) => {
      keys.push(options.headers['Idempotency-Key']);
      return keys.length === 1 ? { ...success(''), json: async () => ({}) } : success('offer-1');
    },
  });
  await assert.rejects(post('/offers/offer-1/accept'), /incomplete response/);
  await post('/offers/offer-1/accept');
  assert.deepEqual(keys, ['key-1', 'key-1']);
});
