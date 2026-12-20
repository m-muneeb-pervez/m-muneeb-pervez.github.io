// The first time the photo appears in a visit, it starts as a block of random symbols that
// settle, cell by cell from the top down, into an ASCII rendering of the photo, which then
// fades into the photo itself. index.html decides whether to play it (once per browser session,
// never for reduced motion) by adding the class "decode-photo" before the page paints.

const NOISE = '01<>/\\|{}[]()#$%&*+=?!@ABCDEFGHKMNPRSTVXYZ' // what the cells cycle through
const RAMP = ' .:-=+*#%@' // from empty to dense
const SETTLE_END = 1350 // ms: every cell has settled by now
const FADE = 550 // ms: crossfade from the ASCII picture to the photo

// Random but repeatable numbers, so a cell keeps the same timing for the whole animation.
function rng(seed) {
  let s = seed >>> 0
  return () => {
    s = (s + 0x6d2b79f5) >>> 0
    let t = s
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

// Reads the photo into a grid of cells: each has a colour, its final glyph, and its timings.
export function buildCells(img, cols, dark, seed = 7) {
  const sample = document.createElement('canvas')
  sample.width = cols
  sample.height = cols
  const c = sample.getContext('2d', { willReadFrequently: true })
  c.drawImage(img, 0, 0, cols, cols)
  const data = c.getImageData(0, 0, cols, cols).data
  const random = rng(seed)
  // Stretch the photo's brightness to the full range, so the ASCII picture has clear contrast.
  let lo = 1
  let hi = 0
  const lum = []
  for (let i = 0; i < data.length; i += 4) {
    const v = (0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]) / 255
    lum.push(v)
    lo = Math.min(lo, v)
    hi = Math.max(hi, v)
  }
  const cells = []
  for (let row = 0; row < cols; row++) {
    for (let col = 0; col < cols; col++) {
      const i = (row * cols + col) * 4
      const [r, g, b] = [data[i], data[i + 1], data[i + 2]]
      const light = (lum[row * cols + col] - lo) / Math.max(0.01, hi - lo)
      // On a light page, dark parts of the photo get dense glyphs; on a dark page, light parts do.
      const weight = dark ? light : 1 - light
      const glyph = RAMP[Math.min(RAMP.length - 1, Math.floor(Math.pow(weight, 0.75) * RAMP.length))]
      cells.push({
        row,
        col,
        glyph,
        color: `rgb(${r} ${g} ${b})`,
        appear: random() * 260, // when the cell first shows a symbol
        settle: 300 + (row / cols) * 650 + random() * 400, // when it locks onto its glyph
        offset: Math.floor(random() * NOISE.length),
      })
    }
  }
  return cells
}

// Draws the grid as it looks t ms into the animation.
export function drawFrame(ctx, cells, cols, size, t, noiseColor) {
  const cell = size / cols
  ctx.clearRect(0, 0, size, size)
  ctx.font = `600 ${(cell * 1.12).toFixed(2)}px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  const tick = Math.floor(t / 55) // the noise changes about 18 times a second
  // Cells still cycling share one colour, so draw them together, then the settled cells.
  ctx.fillStyle = noiseColor
  for (const c of cells) {
    if (t < c.appear || t >= c.settle) continue
    ctx.fillText(NOISE[(c.offset + tick * 7 + c.col * 3) % NOISE.length], (c.col + 0.5) * cell, (c.row + 0.5) * cell)
  }
  for (const c of cells) {
    if (t < c.settle || c.glyph === ' ') continue
    ctx.fillStyle = c.color
    ctx.fillText(c.glyph, (c.col + 0.5) * cell, (c.row + 0.5) * cell)
  }
}

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)')

export function decodePhoto() {
  const root = document.documentElement
  const figure = document.querySelector('.portrait')
  const img = figure?.querySelector('img')
  if (!img) return
  let playing = false

  const reveal = () => root.classList.remove('decode-photo')

  const start = () => {
    // The safety timer in index.html may already have shown the photo; then there is nothing to do.
    if (!root.classList.contains('decode-photo')) return
    const size = img.getBoundingClientRect().width
    if (!size) return reveal()

    const dark = root.dataset.theme === 'dark'
    const cols = Math.max(16, Math.min(34, Math.round(size / 6)))
    let cells
    try {
      cells = buildCells(img, cols, dark, Math.floor(Math.random() * 1e9))
    } catch {
      return reveal()
    }

    playing = true
    const ratio = window.devicePixelRatio || 1
    const canvas = document.createElement('canvas')
    canvas.className = 'decode'
    canvas.setAttribute('aria-hidden', 'true')
    canvas.width = Math.round(size * ratio)
    canvas.height = Math.round(size * ratio)
    const ctx = canvas.getContext('2d')
    ctx.scale(ratio, ratio)
    figure.append(canvas)

    const noiseColor = getComputedStyle(root).getPropertyValue('--accent').trim() || '#1d3f8f'
    const begin = performance.now()
    let faded = false

    let drawn = -1
    const frame = (now) => {
      const t = now - begin
      // Redraw about 30 times a second: the symbols change no faster than that.
      const step = Math.floor(t / 33)
      if (step !== drawn) {
        drawn = step
        drawFrame(ctx, cells, cols, size, Math.min(t, SETTLE_END + 200), noiseColor)
      }
      if (t >= SETTLE_END + 150 && !faded) {
        faded = true
        reveal() // the photo fades in (see style.css) while the symbols fade out
        canvas.classList.add('gone')
        setTimeout(() => {
          canvas.remove()
          playing = false
        }, FADE + 100)
      }
      if (!faded) requestAnimationFrame(frame)
    }
    requestAnimationFrame(frame)
  }

  // Clicking the photo plays it again.
  figure.addEventListener('click', () => {
    if (playing || reduceMotion.matches || !img.complete || !img.naturalWidth) return
    root.classList.add('decode-photo')
    start()
  })

  if (!root.classList.contains('decode-photo')) return
  if (img.complete && img.naturalWidth) start()
  else {
    img.addEventListener('load', start, { once: true })
    img.addEventListener('error', reveal, { once: true })
  }
}
