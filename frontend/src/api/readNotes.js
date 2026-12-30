// Keep photo batches below the serverless request limit. Preserve original page order.
async function jpeg(canvas) {
  for (const quality of [0.9, 0.75, 0.55]) {
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', quality))
    if (blob && blob.size < 3300000) return blob
  }
  throw new Error('This page is too large to read. Try a closer crop.')
}

async function photo(file) {
  const bitmap = await createImageBitmap(file).catch(() => {
    throw new Error('Cannot open ' + file.name + '. Use JPEG, PNG or WebP.')
  })
  const canvas = document.createElement('canvas')
  const scale = Math.min(1, 2300 / Math.max(bitmap.width, bitmap.height))
  canvas.width = bitmap.width * scale
  canvas.height = bitmap.height * scale
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = 'white'
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
  bitmap.close()
  return jpeg(canvas)
}

async function pdfReader(file) {
  const pdfjs = await import('pdfjs-dist')
  const worker = await import('pdfjs-dist/build/pdf.worker.min.mjs?url')
  pdfjs.GlobalWorkerOptions.workerSrc = worker.default
  const pdf = await pdfjs.getDocument({ data: await file.arrayBuffer(), isEvalSupported: false }).promise
  const visual = new Set(['paintImageXObject', 'paintInlineImageXObject', 'paintImageMaskXObject',
    'paintImageXObjectRepeat', 'shadingFill'].map(name => pdfjs.OPS[name]))
  return {
    count: pdf.numPages,
    close: () => pdf.destroy(),
    async text(index) {
      const page = await pdf.getPage(index + 1)
      const content = await page.getTextContent()
      return content.items.map(item => (item.str || '') + (item.hasEOL ? '\n' : ' ')).join('').trim()
    },
    async get(index, text) {
      const page = await pdf.getPage(index + 1)
      try {
        const ops = await page.getOperatorList()
        const hasIllustration = ops.fnArray.some((op, index) => {
          if (visual.has(op)) return true
          if (op !== pdfjs.OPS.constructPath) return false
          const [paint, paths, bounds] = ops.argsArray[index]
          // Skip clipping rectangles, thin borders and underlines in printed notes.
          if (paint === pdfjs.OPS.endPath) return false
          if (!bounds || paths?.[0]?.length !== 13) return true
          return Math.min(bounds[2] - bounds[0], bounds[3] - bounds[1]) > 2
        })
        if (text && !text.includes('\uFFFD') && !hasIllustration) return { text }
        if (!text && !ops.fnArray.length) return { text: '' }
        const base = page.getViewport({ scale: 1 })
        const diagramsOnly = text.length > 400 && !text.includes('\uFFFD')
        const viewport = page.getViewport({ scale: (diagramsOnly ? 1550 : 2200) / Math.max(base.width, base.height) })
        const canvas = document.createElement('canvas')
        canvas.width = Math.ceil(viewport.width)
        canvas.height = Math.ceil(viewport.height)
        await page.render({ canvasContext: canvas.getContext('2d'), viewport }).promise
        return { text, image: await jpeg(canvas), diagramsOnly }
      } finally {
        page.cleanup()
      }
    },
  }
}

export async function prepareNotes(input, readImages, update, previewPages, session = {}) {
  const files = Array.isArray(input) ? input : [input]
  const first = files[0]
  const images = files.every(file => /\.(png|jpe?g|webp)$/i.test(file.name))
  if (!images && files.length > 1) throw new Error('Select one document or several photos of your notes.')
  if (!images && !/\.pdf$/i.test(first.name)) return first
  const reader = images
    ? { count: files.length, get: async i => ({ image: await photo(files[i]) }) }
    : await pdfReader(first)
  const pages = session.pages ||= Array(reader.count)
  const finished = session.finished ||= new Set()
  let cursor = 0
  let prepared = 0
  let done = 0
  let failed = false
  async function recognize(batch) {
    if (!batch.length) return
    try {
      const result = await readImages(batch.map(p => p.image), batch.every(p => p.diagramsOnly))
      if (result.pages?.length !== batch.length) throw new Error('Incomplete page response.')
      batch.forEach(({ index, text }, i) => {
        const visual = result.pages[i].trim()
        finished.add(index)
        pages[index] = text && !visual.includes(text) ? [text, visual].join('\n') : visual
      })
    } catch (err) {
      if (batch.every(page => page.text?.trim()) && err.status === 503) {
        batch.forEach(({ index, text }) => {
          pages[index] = text + '\n[Visual annotations unavailable on this page]'
        })
        return
      }
      if (batch.length > 1 && [413, 422].includes(err.status)) {
        for (const page of batch) await recognize([page])
        return
      }
      throw new Error('Page ' + (batch[0].index + 1) + ': ' + err.message)
    }
  }
  // Avoid waiting on remote OCR before looking for headings on later pages.
  async function readText() {
    while (cursor < reader.count) {
      const i = cursor++
      if (!finished.has(i)) pages[i] = await reader.text(i)
      prepared++
      if (prepared % 5 === 0 || prepared === reader.count) {
        update('Reading printed text · ' + prepared + ' of ' + reader.count + ' pages', Math.round(30 * prepared / reader.count))
      }
    }
  }
  const batches = []
  let active = []
  let bytes = 0
  const flush = () => {
    if (!active.length) return
    const current = active
    active = []
    bytes = 0
    const task = recognize(current).then(() => {
      done += current.length
      if (!failed) {
        update('Checked ' + done + ' of ' + reader.count + ' pages, including visuals', 30 + Math.round(done * 30 / reader.count))
        if (!reader.text || !prepared) previewPages?.(pages.slice())
      }
    }).catch(error => { failed ||= error })
    batches.push(task)
  }
  try {
    if (reader.text) {
      await Promise.all(Array.from({ length: 4 }, readText))
      previewPages?.(pages.slice())
      prepared = pages.filter(Boolean).length
      update('Text read · Checking diagrams and scans across ' + reader.count + ' pages', 30)
    }
    for (let i = 0; i < reader.count && !failed; i++) {
      if (finished.has(i)) { done++; continue }
      const { text, image, diagramsOnly } = await reader.get(i, pages[i])
      if (!image) { pages[i] = text; finished.add(i); done++; continue }
      if (bytes + image.size > 3400000 || active.length === 4 ||
          (active.length && active[0].diagramsOnly !== diagramsOnly)) flush()
      if (batches.length >= 4) await batches.shift()
      active.push({ index: i, text, image, diagramsOnly })
      bytes += image.size
    }
    if (!failed) flush()
    await Promise.all(batches)
    if (failed) throw failed
  } finally {
    await reader.close?.()
  }
  const text = pages.map((p, i) => p?.trim() ? '[Page ' + (i + 1) + ']\n' + p : '').filter(Boolean).join('\n\n')
  if (!text) throw new Error('No readable writing found. Try clearer photos in even light.')
  return new File([text], first.name.replace(/\.[^.]+$/, '') + '.txt', { type: 'text/plain' })
}
