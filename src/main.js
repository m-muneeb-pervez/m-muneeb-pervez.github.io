import '@fontsource-variable/lora/wght.css'
import '@fontsource-variable/lora/wght-italic.css'
import './style.css'
import { initAnalytics } from './analytics.js'

initAnalytics()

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
  setTheme(dark)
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
// when it loads, so play each figure again from the start whenever it comes into view.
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

if ('IntersectionObserver' in window) {
  const watcher = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting && !reduceMotion.matches) replayFigure(entry.target)
      }
    },
    { threshold: 0.35 },
  )
  document.querySelectorAll('.figure img').forEach((img) => watcher.observe(img))
}
