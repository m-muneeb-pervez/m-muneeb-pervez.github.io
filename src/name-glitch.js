// Clicking the name sets off a glitch, in the same style as the logo's hover effect.
// It hits hard: the name splits into red and cyan copies and tears into shifted slices.
// Then its letters scramble into terminal symbols that lock back into place from left to
// right. The glitch dies away, kicks once more, and the
// name comes back clean.
// The glitch moves in steps rather than smoothly, the way a broken signal does.
// Visitors who ask for reduced motion get no glitch.

const DURATION = 1150 // ms
const STEP = 42 // ms between glitch frames
const SLICES = 5
const GLYPHS = '!<>/\\|[]{}=+*^?#%&@$01_~'

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)')

// How violent the glitch is at time t (ms): a hard hit, a restless middle, a fade,
// and one last kick just before it ends.
function intensity(t) {
  if (t < 140) return 1
  if (t < 820) return 0.45 + 0.25 * Math.sin(t / 37) * Math.sin(t / 91)
  if (t < 1010) return 0.4 * (1 - (t - 820) / 190)
  if (t < 1080) return 0.9
  return 0
}

const pick = (s) => s[Math.floor(Math.random() * s.length)]
const span = (cls) => {
  const el = document.createElement('span')
  el.className = cls
  el.setAttribute('aria-hidden', 'true')
  return el
}

export function glitchName() {
  const link = document.querySelector('.name a')
  if (!link) return
  const name = link.textContent
  let playing = false

  link.addEventListener('click', () => {
    if (playing || reduceMotion.matches) return
    playing = true

    // Hold the name's width so the scrambled letters never shift the layout.
    link.style.width = `${link.getBoundingClientRect().width}px`
    link.setAttribute('aria-label', name)
    link.classList.add('glitching')

    const main = document.createElement('span')
    main.className = 'ng-text'
    const red = span('ng-layer ng-r')
    const cyan = span('ng-layer ng-c')
    const slices = Array.from({ length: SLICES }, () => span('ng-slice'))
    link.replaceChildren(main, red, cyan, ...slices)

    // Each letter locks back into place at its own moment, roughly from left to right.
    const lockAt = [...name].map((ch, i) => (ch === ' ' ? 0 : 170 + (i / name.length) * 560 + Math.random() * 140))

    const begin = performance.now()
    let lastStep = -1

    const frame = (now) => {
      const t = now - begin
      if (t >= DURATION) {
        link.replaceChildren(name)
        link.classList.remove('glitching')
        link.style.removeProperty('width')
        link.removeAttribute('aria-label')
        playing = false
        return
      }
      const step = Math.floor(t / STEP)
      if (step !== lastStep) {
        lastStep = step
        const k = intensity(t)

        // The letters: symbols until each locks, with the odd flicker back after a hard kick.
        const text = [...name]
          .map((ch, i) => (t < lockAt[i] || (k > 0.8 && Math.random() < 0.18) ? (ch === ' ' ? ' ' : pick(GLYPHS)) : ch))
          .join('')
        for (const el of [main, red, cyan, ...slices]) el.textContent = text

        // The colour split: red and cyan copies pulled apart, further when it is more violent.
        const dx = (2 + 9 * k) * (0.6 + Math.random() * 0.4)
        red.style.transform = `translate(${-dx}px, ${(Math.random() - 0.5) * 3 * k}px)`
        cyan.style.transform = `translate(${dx}px, ${(Math.random() - 0.5) * 3 * k}px)`

        // The tears: bands of the name cut out and shifted sideways.
        for (const s of slices) {
          if (Math.random() > 0.25 + 0.6 * k) {
            s.style.visibility = 'hidden'
            continue
          }
          const top = Math.random() * 85
          const height = 4 + Math.random() * (10 + 22 * k)
          s.style.visibility = 'visible'
          s.style.clipPath = `inset(${top}% 0 ${Math.max(0, 100 - top - height)}% 0)`
          s.style.transform = `translateX(${(Math.random() - 0.5) * 34 * k}px)`
          s.style.color = Math.random() < 0.3 ? (Math.random() < 0.5 ? 'var(--alert)' : 'var(--cyan)') : ''
        }

        // The whole name jolts now and then.
        main.style.transform =
          Math.random() < k * 0.6
            ? `translateX(${(Math.random() - 0.5) * 8 * k}px) skewX(${(Math.random() - 0.5) * 14 * k}deg)`
            : ''
      }
      requestAnimationFrame(frame)
    }
    requestAnimationFrame(frame)
  })
}
