// Switching the theme spills ink across the page from the switch, and the page in its new theme
// rises out of the ink just behind the spreading edge, so the content never disappears.
//
// Two layers do this. The browser's View Transitions API shows the old page and reveals the new
// one through a polygon that follows just behind the ink's edge. A canvas on top draws the ink
// itself: the frayed edge, the spots that bead up ahead of it, and a short fade where the new
// page emerges. The ink is the new theme's background colour, so it blends into the new page
// without a seam.
//
// The ink is drawn at a quarter of the screen's resolution and stretched to fit, which softens
// its edge the way ink bleeds into paper. When the ink reaches each point is worked out once per
// switch: the point's distance from the switch, scaled by a patch of random noise. Where the
// noise is high the ink arrives early, which frays the edge and makes spots bead up ahead of it.
// Every switch uses new noise.
// Browsers without view transitions, and visitors who ask for reduced motion, switch instantly.

const SPREAD = 2200 // ms for the ink to cover the page
const SCALE = 4 // screen pixels per canvas pixel
const SOFT = 1.4 // width of the ink's soft outer edge, in canvas pixels
const RIM = 5 // width of the darker rim along the outer edge, in canvas pixels
const EMERGE = 3 // how far behind the ink the new page fades in, in canvas pixels
const POINTS = 180 // corners of the polygon, one per wedge around the switch
const KEYFRAMES = 45 // polygons the browser blends between
const NEAR = (0.75 * POINTS) / (2 * Math.PI) // canvas pixels from the switch within which a point outgrows a wedge

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
let busy = false

// Smooth random noise between 0 and 1 over a w by h grid, made of a few layers of detail.
function noiseField(w, h, random) {
  const out = new Float32Array(w * h)
  let amp = 1
  let total = 0
  for (const cell of [34, 15, 6, 2.5]) {
    const gw = Math.ceil(w / cell) + 2
    const gh = Math.ceil(h / cell) + 2
    const grid = new Float32Array(gw * gh).map(() => random())
    for (let y = 0; y < h; y++) {
      const gy = y / cell
      const y0 = Math.floor(gy)
      let fy = gy - y0
      fy = fy * fy * (3 - 2 * fy)
      for (let x = 0; x < w; x++) {
        const gx = x / cell
        const x0 = Math.floor(gx)
        let fx = gx - x0
        fx = fx * fx * (3 - 2 * fx)
        const a = grid[y0 * gw + x0]
        const b = grid[y0 * gw + x0 + 1]
        const c = grid[(y0 + 1) * gw + x0]
        const d = grid[(y0 + 1) * gw + x0 + 1]
        out[y * w + x] += amp * (a + (b - a) * fx + (c - a + (a - b - c + d) * fx) * fy)
      }
    }
    total += amp
    amp *= 0.5
  }
  for (let i = 0; i < out.length; i++) out[i] /= total
  return out
}

// When the ink reaches each point, in units of the spill's radius, along with each point's
// distance from the switch and which wedge around the switch it lies in.
// Also returns the radius at which every point is covered.
export function inkReach(w, h, ox, oy, random = Math.random) {
  const noise = noiseField(w, h, random)
  const reach = new Float32Array(w * h)
  const dist = new Float32Array(w * h)
  const wedge = new Uint16Array(w * h)
  let last = 0
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = y * w + x
      const angle = Math.atan2(y - oy, x - ox) + Math.PI
      dist[i] = Math.hypot(x - ox, y - oy)
      wedge[i] = Math.floor((angle / (2 * Math.PI)) * POINTS) % POINTS
      // Contrast the noise so the edge frays more, then let it set how early the ink arrives.
      const n = Math.min(1, Math.max(0, (noise[i] - 0.5) * 1.4 + 0.5))
      const r = Math.hypot(x - ox, y - oy) / (0.8 + 0.4 * n)
      reach[i] = r
      if (r > last) last = r
    }
  }
  return { reach, dist, wedge, full: last + SOFT + RIM + 1 }
}

// Wells up slowly at the switch, spreads, and slows as it soaks outwards.
const soak = (t) => Math.sin((Math.PI / 2) * t) * Math.pow(t, 0.6)

const rgb = (hex) => {
  const v = parseInt(hex.trim().replace('#', ''), 16)
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255]
}

// How far each corner of the polygon has to go to pass the edge of the screen. Corners stop there:
// if they jumped further out, the new page would flare past the ink on the way.
function screenEdge(w, h, ox, oy) {
  return Float32Array.from({ length: POINTS }, (_, k) => {
    const a = (k / POINTS) * 2 * Math.PI - Math.PI
    const [cos, sin] = [Math.cos(a), Math.sin(a)]
    const toSide = Math.abs(cos) < 1e-6 ? Infinity : (cos > 0 ? w - ox : ox) / Math.abs(cos)
    const toEnd = Math.abs(sin) < 1e-6 ? Infinity : (sin > 0 ? h - oy : oy) / Math.abs(sin)
    return Math.max(0, Math.min(toSide, toEnd)) * 1.03 + 4 // enough to clear the screen's corners too
  })
}

// For a spill of radius R, how far out from the switch the new page can show at each corner of
// the polygon: up to the nearest point in the two neighbouring wedges that the ink has not yet
// fully covered. Each side of the polygon then stays inside the ink.
function edgeRadii(spill, R, open, out, scratch) {
  const { reach, dist, wedge } = spill
  scratch.fill(1e9)
  for (let i = 0; i < reach.length; i++) {
    if (reach[i] <= R - SOFT) continue
    const d = dist[i]
    const w = wedge[i]
    if (d < scratch[w]) scratch[w] = d
    // Close to the switch a point is wider than a wedge, so it blocks its neighbours too.
    // Otherwise wedges with no point of their own reach too far, and the drop starts as a star.
    if (d < NEAR) {
      const span = Math.min(POINTS / 2, Math.ceil(NEAR / Math.max(d, 0.5)))
      for (let j = 1; j <= span; j++) {
        const before = (w + POINTS - j) % POINTS
        const after = (w + j) % POINTS
        if (d < scratch[before]) scratch[before] = d
        if (d < scratch[after]) scratch[after] = d
      }
    }
  }
  for (let k = 0; k < POINTS; k++) out[k] = Math.min(open[k], scratch[k], scratch[(k + POINTS - 1) % POINTS])
  return out
}

// Draws the ink for a spill of radius R, given the polygon's corner radii.
export function paintInk(image, spill, R, corners, ink, rim) {
  const { reach, dist, wedge } = spill
  const px = image.data
  for (let i = 0, j = 0; i < reach.length; i++, j += 4) {
    const depth = R - reach[i] // how far inside the spill this point is
    const w = wedge[i]
    const inner = Math.min(corners[w], corners[(w + 1) % POINTS]) // where the new page shows
    const behind = inner - dist[i] // how far inside the new page this point is
    if (depth <= -SOFT || behind >= EMERGE) {
      px[j + 3] = 0
      continue
    }
    const k = depth >= RIM ? 1 : Math.max(0, depth) / RIM
    px[j] = rim[0] + (ink[0] - rim[0]) * k
    px[j + 1] = rim[1] + (ink[1] - rim[1]) * k
    px[j + 2] = rim[2] + (ink[2] - rim[2]) * k
    const edge = depth >= SOFT ? 1 : (depth + SOFT) / (2 * SOFT)
    const emerge = behind <= 0 ? 1 : 1 - behind / EMERGE
    px[j + 3] = 255 * edge * emerge
  }
}

const soakAt = (t) => soak(Math.min(1, Math.max(0, t)))

// Spills ink from origin (an element) while change() applies the new theme underneath.
// inkColour is the new theme's background and rimColour the darker edge of the stain.
// Returns false, changing nothing, if a spill is still running.
export function inkSwitch(origin, change, inkColour, rimColour) {
  if (busy) return false
  if (!document.startViewTransition || reduceMotion.matches || !origin || !inkColour) {
    change()
    return true
  }
  busy = true
  const root = document.documentElement
  const w = Math.ceil(window.innerWidth / SCALE)
  const h = Math.ceil(window.innerHeight / SCALE)
  const box = origin.getBoundingClientRect()
  const ox = (box.left + box.width / 2) / SCALE
  const oy = (box.top + box.height / 2) / SCALE
  const spill = inkReach(w, h, ox, oy)
  const radiusAt = (t) => 2 + (spill.full - 2) * soakAt(t)

  // The polygons the new page shows through, one per keyframe.
  const open = screenEdge(w, h, ox, oy)
  const scratch = new Float32Array(POINTS)
  const keyRadii = []
  const keyframes = []
  for (let f = 0; f <= KEYFRAMES; f++) {
    const radii = edgeRadii(spill, radiusAt(f / KEYFRAMES), open, new Float32Array(POINTS), scratch)
    keyRadii.push(radii)
    const points = []
    for (let k = 0; k < POINTS; k++) {
      const a = (k / POINTS) * 2 * Math.PI - Math.PI
      const r = radii[k] * SCALE
      points.push(`${Math.round(ox * SCALE + r * Math.cos(a))}px ${Math.round(oy * SCALE + r * Math.sin(a))}px`)
    }
    keyframes.push({ clipPath: `polygon(${points.join(',')})` })
  }

  const canvas = document.createElement('canvas')
  canvas.className = 'ink-spill'
  canvas.setAttribute('aria-hidden', 'true')
  canvas.width = w
  canvas.height = h
  canvas.style.width = `${w * SCALE}px`
  canvas.style.height = `${h * SCALE}px`
  const ctx = canvas.getContext('2d')
  const image = ctx.createImageData(w, h)
  const ink = rgb(inkColour)
  const rim = rgb(rimColour || inkColour)
  const corners = new Float32Array(POINTS)

  // Draws the ink at time t (0 to 1), matching the polygon the browser shows at that moment:
  // the browser blends each corner in a straight line between keyframes, and so does this.
  const draw = (t) => {
    const f = Math.min(KEYFRAMES - 1e-6, Math.max(0, t) * KEYFRAMES)
    const f0 = Math.floor(f)
    const a = f - f0
    const r0 = keyRadii[f0]
    const r1 = keyRadii[f0 + 1]
    for (let k = 0; k < POINTS; k++) corners[k] = r0[k] + (r1[k] - r0[k]) * a
    paintInk(image, spill, radiusAt(t), corners, ink, rim)
    ctx.putImageData(image, 0, 0)
  }

  root.classList.add('ink-switch')
  const transition = document.startViewTransition(() => {
    change()
    draw(0)
    document.body.append(canvas)
  })

  const done = () => {
    canvas.remove()
    root.classList.remove('ink-switch')
    busy = false
  }

  transition.ready
    .then(() => {
      const reveal = root.animate(keyframes, {
        duration: SPREAD,
        easing: 'linear',
        fill: 'both',
        pseudoElement: '::view-transition-new(root)',
      })
      const frame = () => {
        const t = (reveal.currentTime ?? 0) / SPREAD
        draw(t)
        if (t < 1 && reveal.playState === 'running') requestAnimationFrame(frame)
      }
      requestAnimationFrame(frame)
    })
    .catch(done)
  transition.finished.finally(done)
  return true
}
