import test from 'node:test'
import assert from 'node:assert/strict'
import { buildSections } from '../src/api/sections.js'

test('section 10 fails, later lessons still finish and retry only fills gaps', async () => {
  const saved = []
  const calls = []
  const part = i => ({ section_count: 13, scenes: [{ title: String(i) }] })
  const run = fetch => buildSections(saved, fetch, () => {}, () => false, async () => {})
  const missing = await run(async i => {
    calls.push(i)
    if (i === 9) throw Object.assign(new Error('Busy'), { status: 503 })
    return part(i)
  })
  assert.deepEqual([...missing.keys()], [9])
  assert.equal(calls.filter(i => i === 9).length, 3)
  assert.equal(saved[12].scenes[0].title, '12')
  calls.length = 0
  await run(async i => { calls.push(i); return part(i) })
  assert.deepEqual(calls, [9])
  assert.equal(saved.filter(Boolean).length, 13)
})
