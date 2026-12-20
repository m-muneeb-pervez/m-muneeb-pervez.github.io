import '@fontsource-variable/lora/wght.css'
import '@fontsource-variable/lora/wght-italic.css'
import './style.css'
import { initAnalytics } from './analytics.js'
import { inkSwitch } from './ink.js'
import { decodePhoto } from './photo-decode.js'
import { glitchName } from './name-glitch.js'

initAnalytics()
decodePhoto()
glitchName()

// Theme: light by default, dark only when the visitor switches it on.
// The saved choice is applied before first paint by a small inline script in index.html.
const root = document.documentElement
const toggle = document.querySelector('.theme-toggle')

function setTheme(dark) {
  if (dark) root.dataset.theme = 'dark'
  else delete root.dataset.theme
  toggle?.setAttribute('aria-pressed', String(dark))
}

setTheme(root.dataset.theme === 'dark')

toggle?.addEventListener('click', () => {
  const dark = root.dataset.theme !== 'dark'
  // The ink is the new theme's background (see --bg in style.css), with a darker rim.
  // A click while the ink is still spreading is ignored.
  const switched = inkSwitch(
    toggle.querySelector('.switch'),
    () => setTheme(dark),
    dark ? '#0f1115' : '#fbfbfc',
    dark ? '#000000' : '#e2e5ec',
  )
  if (!switched) return
  try {
    localStorage.setItem('theme', dark ? 'dark' : 'light')
  } catch {
    // Storage can be blocked; the switch still works for this visit.
  }
})

// Closed dropdowns do not print, so open them for printing.
window.addEventListener('beforeprint', () => {
  document.querySelectorAll('details').forEach((d) => {
    d.open = true
  })
})

// The paper figures are short animations (see figures/build_figures.py). An image plays once,
// when it loads, so play each figure again from the start when the reader gets to it.
// Visitors who ask for reduced motion keep the still, finished figure.
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
const figureText = new Map()

async function replayFigure(img) {
  const file = img.dataset.file || (img.dataset.file = img.getAttribute('src'))
  try {
    if (!figureText.has(file)) {
      figureText.set(
        file,
        fetch(file).then((r) => {
          if (!r.ok) throw new Error(String(r.status))
          return r.text()
        }),
      )
    }
    const text = await figureText.get(file)
    const url = URL.createObjectURL(new Blob([text], { type: 'image/svg+xml' }))
    const previous = img.dataset.blob
    img.addEventListener('load', () => previous && URL.revokeObjectURL(previous), { once: true })
    img.dataset.blob = url
    img.src = url
  } catch {
    // If the file can't be fetched, the figure simply stays as it is.
    figureText.delete(file)
  }
}

// A figure plays when most of it is on screen, so the reader sees each step as it happens.
// It plays again only after it has left the screen completely: scrolling a little while
// reading never restarts it halfway through. Opening a paper's Details loads its figure,
// which starts playing by itself; if that happened a moment ago, it is not restarted.
const loadedAt = new WeakMap()
const shown = new WeakSet()

document.querySelectorAll('.figure img').forEach((img) => {
  img.addEventListener('load', () => {
    if (!img.src.startsWith('blob:')) loadedAt.set(img, performance.now())
  })
})

if ('IntersectionObserver' in window) {
  const watcher = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        const img = entry.target
        if (entry.intersectionRatio >= 0.6) {
          if (shown.has(img)) continue
          shown.add(img)
          const fresh = performance.now() - (loadedAt.get(img) ?? -Infinity) < 1200
          if (!fresh && !reduceMotion.matches) replayFigure(img)
        } else if (!entry.isIntersecting) {
          shown.delete(img)
        }
      }
    },
    { threshold: [0, 0.6] },
  )
  document.querySelectorAll('.figure img').forEach((img) => watcher.observe(img))
}
