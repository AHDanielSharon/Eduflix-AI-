// Fetch a small number of sections concurrently. A failed section must not
// discard later successes or force a second request for an already taught topic.
export async function buildSections(saved, fetchSection, publish, stopped, sleep = ms => new Promise(r => setTimeout(r, ms))) {
  const failed = new Map()
  const load = async index => {
    if (saved[index]) return
    for (let attempt = 0; attempt < 3 && !stopped(); attempt++) {
      try {
        const part = await fetchSection(index)
        if (stopped()) return
        if (!part?.scenes?.length) throw new Error('Empty section')
        saved[index] = part
        publish(saved)
        return
      } catch (error) {
        if (attempt === 2 || [400, 401, 403, 404].includes(error.status)) {
          failed.set(index, error)
          return
        }
        await sleep(error.status === 429 ? 61000 : 1200 * (attempt + 1))
      }
    }
  }
  await load(0)
  if (!saved[0]) return failed
  const count = saved[0].section_count || 1
  let cursor = 1
  async function work() {
    while (cursor < count && !stopped()) await load(cursor++)
  }
  await Promise.all([work(), work(), work()])
  return failed
}
