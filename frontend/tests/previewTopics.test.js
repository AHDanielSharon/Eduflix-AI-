import test from 'node:test'
import assert from 'node:assert/strict'
import { previewTopics } from '../src/api/previewTopics.js'

test('reads headings throughout 33 pages and ignores repeated headers', () => {
  const pages = Array.from({ length: 33 }, (_, i) =>
    'EXAMPLE COLLEGE\nMODULE 1\n' + (i % 4 ? 'A sentence.' : 'Lesson Topic ' + i))
  const topics = previewTopics(pages)
  assert.equal(topics.length, 8)
  assert.ok(topics[0].page < 5)
  assert.ok(topics.at(-1).page > 27)
  assert.ok(topics.every(t => t.title.startsWith('Lesson Topic')))
})

test('handles incomplete scans without taking addresses as search terms', () => {
  const pages = Array(12)
  pages[5] = 'name@example.com\nElectric circuits and resistance'
  assert.deepEqual(previewTopics(pages).map(t => t.title), ['Electric circuits and resistance'])
})
