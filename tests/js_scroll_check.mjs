import assert from 'node:assert/strict'
import { preserveScroll } from '../static/builder/scroll.js'

const target = { scrollTop: 240, scrollLeft: 10 }
let ran = false
const result = preserveScroll([target, null], () => {
  ran = true
  target.scrollTop = 0
  target.scrollLeft = 0
  return 42
})
assert.equal(ran, true)
assert.equal(result, 42)
assert.equal(target.scrollTop, 240)
assert.equal(target.scrollLeft, 10)

// Restores positions even when the render throws, then rethrows.
target.scrollTop = 100
assert.throws(
  () => preserveScroll([target], () => {
    target.scrollTop = 0
    throw new Error('boom')
  }),
  /boom/,
)
assert.equal(target.scrollTop, 100)

// Objects without scroll properties are ignored safely.
assert.equal(preserveScroll([{}], () => 7), 7)

console.log('JS scroll preservation check passed')
