/* Hero canvas: a drifting dithered pixel field, the BEARARCHY wordmark drawn on the
   same cell grid, pointer glow, press-and-hold stamps, an idle autopilot cursor and a
   set of pixel reveal ("etch") effects. Decorative only: the canvas is aria-hidden and
   the real heading text lives in the page. Static when reduced motion is requested. */
(function () {
  'use strict'

  var BA = (window.BA = window.BA || {})
  var W = window.BA_WORDMARK
  var hero = document.querySelector('[data-hero]')
  var wordEl = hero && hero.querySelector('[data-hero-wordmark]')
  if (!W || !hero || !wordEl) return

  var canvas = document.createElement('canvas')
  canvas.className = 'hero-canvas'
  canvas.setAttribute('aria-hidden', 'true')
  var ctx = canvas.getContext('2d', { alpha: false })
  if (!ctx) return
  hero.insertBefore(canvas, hero.firstChild)
  document.documentElement.classList.add('has-field')

  // Follows the system setting unless the visitor overrode it on this page (see theme.js).
  var reduce = { get matches() { return BA.motion ? BA.motion.reduced() : true } }
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)')

  // ---------- constants ----------

  var NOISE = 128
  var BANDS = [].concat(rep('crest', 5), rep('hover', 2), rep('lit', 4), rep('mid', 3), rep('dim', 5))
  var QUIET_SEL = '.pill, .hero-copy h1, .hero-copy p, .actions .btn, .hero-hint, header a, header button'
  var QUIET_MAX = 150 // css px of calm around text on wide screens
  var POINTER_REACH = 96
  var FRAME_MS = 28

  // A bear-head stamp, 15 x 15. 1 = lit.
  var STAMP = [
    '001100000001100',
    '011110000011110',
    '011111111111110',
    '111111111111111',
    '111111111111111',
    '111101111101111',
    '111101111101111',
    '111111111111111',
    '111111000111111',
    '111110111011111',
    '111110111011111',
    '111111000111111',
    '011111111111110',
    '001111111111100',
    '000011111110000',
  ]
  var STAMP_N = STAMP.length

  function rep(v, n) { var a = []; for (var i = 0; i < n; i++) a.push(v); return a }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v }

  // ---------- colour ----------

  var P = readPalette()

  function readPalette() {
    var cs = getComputedStyle(document.documentElement)
    var g = function (n, d) { return (cs.getPropertyValue(n).trim() || d) }
    return {
      bg: g('--field-bg', '#0f1517'),
      dim: g('--field-dim', '#2b4a32'),
      mid: g('--field-mid', '#4c8a58'),
      lit: g('--field-lit', '#7fcf8e'),
      hover: g('--field-hover', '#aee3b8'),
      crest: g('--field-crest', '#d6f3db'),
    }
  }

  function hexRgb(h) {
    var m = /^#([0-9a-f]{6})$/i.exec(h)
    if (!m) return [128, 128, 128]
    var n = parseInt(m[1], 16)
    return [n >> 16, (n >> 8) & 255, n & 255]
  }
  function mixHex(a, b, t) {
    var A = hexRgb(a), B = hexRgb(b)
    return 'rgb(' + [0, 1, 2].map(function (i) { return Math.round(A[i] + (B[i] - A[i]) * t) }).join(',') + ')'
  }

  // ---------- noise ----------

  function lcg(seed) {
    var s = seed >>> 0
    return function () { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296 }
  }

  function makeNoise(seed) {
    var r = lcg(seed)
    var a = new Float32Array(NOISE * NOISE)
    for (var i = 0; i < a.length; i++) a[i] = r()
    for (var pass = 0; pass < 2; pass++) {
      var b = new Float32Array(a.length)
      for (var y = 0; y < NOISE; y++) {
        for (var x = 0; x < NOISE; x++) {
          var s = 0
          for (var dy = -1; dy <= 1; dy++) {
            for (var dx = -1; dx <= 1; dx++) {
              s += a[((y + dy + NOISE) % NOISE) * NOISE + ((x + dx + NOISE) % NOISE)]
            }
          }
          b[y * NOISE + x] = s / 9
        }
      }
      a = b
    }
    var lo = Infinity, hi = -Infinity
    for (var k = 0; k < a.length; k++) { if (a[k] < lo) lo = a[k]; if (a[k] > hi) hi = a[k] }
    var span = hi - lo || 1
    for (var j = 0; j < a.length; j++) a[j] = (a[j] - lo) / span
    return a
  }

  function sampleNoise(a, x, y) {
    var xi = Math.floor(x), yi = Math.floor(y)
    var fx = x - xi, fy = y - yi
    var x0 = ((xi % NOISE) + NOISE) % NOISE, y0 = ((yi % NOISE) + NOISE) % NOISE
    var x1 = (x0 + 1) % NOISE, y1 = (y0 + 1) % NOISE
    var sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy)
    var top = a[y0 * NOISE + x0] * (1 - sx) + a[y0 * NOISE + x1] * sx
    var bot = a[y1 * NOISE + x0] * (1 - sx) + a[y1 * NOISE + x1] * sx
    return top * (1 - sy) + bot * sy
  }

  var noise = makeNoise(10407530)
  var rnd = (function () {
    var r = lcg(663316), a = new Float32Array(4096)
    for (var i = 0; i < a.length; i++) a[i] = r()
    return a
  })()
  var bayer = (function () {
    var m = [[0]]
    while (m.length < 8) {
      var n = m.length, o = []
      for (var y = 0; y < n * 2; y++) {
        o.push([])
        for (var x = 0; x < n * 2; x++) {
          var base = 4 * m[y % n][x % n]
          o[y].push(base + (y < n ? (x < n ? 0 : 2) : (x < n ? 3 : 1)))
        }
      }
      m = o
    }
    var flat = new Float32Array(64)
    for (var yy = 0; yy < 8; yy++) for (var xx = 0; xx < 8; xx++) flat[yy * 8 + xx] = (m[yy][xx] + 0.5) / 64
    return flat
  })()

  // ---------- layout ----------

  var dpr = 1, cw = 10, ox = 0, oy = 0, qr = QUIET_MAX
  var W_, H_, col0, row0, nCols, nRows
  var mask = new Float32Array(0)
  var quiet = []
  var visible = true

  function layout() {
    var r = hero.getBoundingClientRect()
    if (r.width < 1 || r.height < 1) return false
    dpr = Math.min(window.devicePixelRatio || 1, 2)
    var w = Math.round(r.width * dpr), h = Math.round(r.height * dpr)
    if (w !== W_ || h !== H_) { W_ = w; H_ = h; canvas.width = w; canvas.height = h }
    canvas.style.width = r.width + 'px'
    canvas.style.height = r.height + 'px'

    // Narrow screens would be nothing but quiet zone at full size, so scale it down.
    qr = clamp(r.width * 0.09, 40, QUIET_MAX)
    var wr = wordEl.getBoundingClientRect()
    cw = (wr.width * dpr) / W.cols
    ox = (wr.left - r.left) * dpr
    oy = (wr.top - r.top) * dpr
    col0 = -Math.ceil(ox / cw) - 1
    row0 = -Math.ceil(oy / cw) - 1
    nCols = Math.ceil((W_ - ox) / cw) - col0 + 1
    nRows = Math.ceil((H_ - oy) / cw) - row0 + 1

    quiet = []
    document.querySelectorAll(QUIET_SEL).forEach(function (el) {
      var b = el.getBoundingClientRect()
      if (b.width < 1 || b.height < 1) return
      quiet.push({ l: (b.left - r.left) * dpr, t: (b.top - r.top) * dpr, r: (b.right - r.left) * dpr, b: (b.bottom - r.top) * dpr })
    })

    mask = new Float32Array(nCols * nRows)
    for (var y = 0; y < nRows; y++) {
      var cy = oy + (row0 + y + 0.5) * cw
      var ny = (cy / H_) * 2 - 1
      var top = clamp((cy / dpr - 24) / 130, 0.16, 1)
      for (var x = 0; x < nCols; x++) {
        var cx = ox + (col0 + x + 0.5) * cw
        var nx = (cx / W_) * 2 - 1
        var s = Math.sqrt(nx * nx + ny * ny * 0.82)
        var v = clamp((s - 0.42) / 0.85, 0, 1)
        mask[y * nCols + x] = v * v * top * quietAt(cx, cy, qr)
      }
    }
    snapElements(wr)
    return true
  }

  // 0..1: how far a canvas point is from any text (1 = free field).
  function quietAt(x, y, reachCss) {
    var reach = reachCss * dpr
    var best = Infinity
    for (var i = 0; i < quiet.length; i++) {
      var q = quiet[i]
      var dx = Math.max(q.l - x, 0, x - q.r)
      var dy = Math.max(q.t - y, 0, y - q.b)
      var d = Math.sqrt(dx * dx + dy * dy)
      if (d < best) best = d
    }
    if (best >= reach) return 1
    var t = best / reach
    return t * t * t
  }

  // Nudge flagged elements onto the wordmark's cell grid.
  function snapElements(wr) {
    var els = document.querySelectorAll('[data-px-snap]')
    var cell = cw / dpr
    els.forEach(function (el) { el.style.translate = '' })
    els.forEach(function (el) {
      var b = el.getBoundingClientRect()
      var dx = Math.round((b.left - wr.left) / cell) * cell + wr.left - b.left
      var dy = el.dataset.pxSnap === 'x' ? 0 : Math.round((b.top - wr.top) / cell) * cell + wr.top - b.top
      el.style.translate = dx.toFixed(2) + 'px ' + dy.toFixed(2) + 'px'
    })
  }

  // ---------- interaction state ----------

  var pointer = { x: -1e4, y: -1e4, strength: 0, target: 0, last: -1e9 }
  var ghost = { x: -1e4, y: -1e4, strength: 0, next: 0 }
  var stamps = []
  var charging = null
  var wordPress = false

  function inWord(x, y) {
    return x >= ox && y >= oy && x < ox + W.cols * cw && y < oy + W.rows * cw
  }

  function toCanvas(e) {
    var r = hero.getBoundingClientRect()
    return {
      inside: e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom,
      x: (e.clientX - r.left) * dpr,
      y: (e.clientY - r.top) * dpr,
    }
  }

  function interactive(target) {
    return target instanceof Element && target.closest('a, button, input, select, textarea, label, [role="button"], header, [data-no-stamp]') !== null
  }

  function addStamp(x, y, charge, now) {
    var from = 0.3 + 0.9 * charge
    var to = (from + 0.8 + 1.7 * charge) * (0.92 + Math.random() * 0.16)
    var life = (0.65 + 0.55 * charge) * (0.92 + Math.random() * 0.16)
    stamps = stamps.slice(-3).concat([{ x: x, y: y, born: now, from: from, to: to, life: life }])
  }

  function chargeOf(now) { return Math.min((now - charging.start) / 1000 / 1.1, 1) }

  function onMove(e) {
    if (!visible) return
    var p = toCanvas(e)
    pointer.last = performance.now()
    if (!p.inside) { pointer.target = 0; kick(); return }
    pointer.x = p.x
    pointer.y = p.y
    if (!charging) pointer.target = quietAt(p.x, p.y, POINTER_REACH)
    hero.style.cursor = inWord(p.x, p.y) ? 'pointer' : ''
    kick()
  }

  function onDown(e) {
    if (!visible) return
    var p = toCanvas(e)
    if (!p.inside || interactive(e.target) || document.documentElement.hasAttribute('data-modal')) return
    pointer.x = p.x
    pointer.y = p.y
    pointer.last = performance.now()
    if (inWord(p.x, p.y)) { wordPress = true; return }
    pointer.target = 0
    charging = { x: p.x, y: p.y, start: performance.now() }
    kick()
  }

  function onUp(e) {
    if (wordPress) {
      wordPress = false
      var q = toCanvas(e)
      if (q.inside && inWord(q.x, q.y)) play()
      return
    }
    if (!charging) return
    var now = performance.now()
    addStamp(charging.x, charging.y, chargeOf(now), now)
    charging = null
    var p = toCanvas(e)
    pointer.target = p.inside && finePointer.matches ? quietAt(p.x, p.y, POINTER_REACH) : 0
    kick()
  }

  function onCancel() { charging = null; wordPress = false }

  window.addEventListener('pointermove', onMove, { passive: true })
  window.addEventListener('pointerdown', onDown, { passive: true })
  window.addEventListener('pointerup', onUp, { passive: true })
  window.addEventListener('pointercancel', onCancel, { passive: true })
  window.addEventListener('contextmenu', onCancel, { passive: true })

  // ---------- etch effects ----------

  var EFFECTS = ['print', 'wipe', 'middleout', 'scatter', 'rain', 'expand', 'diagonal', 'slide', 'laser', 'decrypt']
  var DURATION = { print: 1500, wipe: 1300, middleout: 1400, scatter: 1600, rain: 1700, expand: 1400, diagonal: 1500, slide: 1700, laser: 2200, decrypt: 2000 }
  var etch = null
  var lastEffect = ''

  function order(name) {
    var o = new Float32Array(W.rows * W.cols)
    var colStart = []
    for (var c0 = 0; c0 < W.cols; c0++) colStart.push(Math.random())
    for (var y = 0; y < W.rows; y++) {
      for (var x = 0; x < W.cols; x++) {
        var j = Math.random()
        var fx = x / (W.cols - 1), fy = y / (W.rows - 1)
        var v
        switch (name) {
          case 'wipe': v = fx * 0.9 + j * 0.1; break
          case 'middleout': v = Math.abs(fx - 0.5) * 1.8 * 0.9 + j * 0.1; break
          case 'scatter': v = j * 0.95; break
          case 'rain': v = colStart[x] * 0.55 + fy * 0.4 + j * 0.05; break
          case 'expand': v = Math.max(Math.abs(fx - 0.5) * 2, Math.abs(fy - 0.5) * 2) * 0.9 + j * 0.1; break
          case 'diagonal': v = (fx * 0.6 + fy * 0.4) * 0.9 + j * 0.1; break
          case 'slide': v = (y % 2 ? fx : 1 - fx) * 0.75 + fy * 0.2 + j * 0.05; break
          case 'laser': v = fx * 0.95 + j * 0.03; break
          case 'decrypt': v = j * 0.7 + fx * 0.3; break
          default: v = fy * 0.8 + fx * 0.2 + j * 0.02 // print
        }
        o[y * W.cols + x] = clamp(v, 0, 0.98)
      }
    }
    return o
  }

  function pickEffect(forced) {
    if (forced && EFFECTS.indexOf(forced) >= 0) return forced
    var pool = EFFECTS.filter(function (e) { return e !== lastEffect })
    return pool[Math.floor(Math.random() * pool.length)]
  }

  function play(name) {
    if (reduce.matches) { draw(performance.now()); return }
    var effect = pickEffect(name)
    lastEffect = effect
    etch = { name: effect, start: performance.now(), dur: DURATION[effect] || 1500, order: order(effect) }
    BA.etchName = effect
    kick()
  }

  function etchParam() {
    try {
      var v = new URLSearchParams(window.location.search).get('etch')
      return v && EFFECTS.indexOf(v) >= 0 ? v : ''
    } catch (e) { return '' }
  }

  // ---------- drawing ----------

  function stampAmp(x, y, now) {
    var amp = 0
    for (var i = 0; i < stamps.length; i++) {
      var s = stamps[i]
      var n = (now - s.born) / 1000 / s.life
      if (n >= 1) continue
      var size = cw * (s.from + (s.to - s.from) * (1 - Math.pow(1 - n, 3)))
      var a = Math.pow(1 - n, 1.7)
      var cx = Math.floor((x - s.x) / size + STAMP_N / 2)
      var cy = Math.floor((y - s.y) / size + STAMP_N / 2)
      if (cx >= 0 && cy >= 0 && cx < STAMP_N && cy < STAMP_N && STAMP[cy][cx] === '1' && a > amp) amp = a
    }
    if (charging) {
      var c = chargeOf(now)
      var sz = cw * (0.3 + 0.9 * c)
      var hx = Math.floor((x - charging.x) / sz + STAMP_N / 2)
      var hy = Math.floor((y - charging.y) / sz + STAMP_N / 2)
      if (hx >= 0 && hy >= 0 && hx < STAMP_N && hy < STAMP_N && STAMP[hy][hx] === '1' && amp < 0.9) amp = 0.9
    }
    return amp
  }

  function glowAt(x, y, glows) {
    var best = 0
    for (var i = 0; i < glows.length; i++) {
      var g = glows[i]
      var dx = x - g.x, dy = y - g.y
      var d = Math.sqrt(dx * dx + dy * dy)
      if (d < g.reach) {
        var t = 1 - d / g.reach
        var v = t * t * g.strength
        if (v > best) best = v
      }
    }
    return best
  }

  function px(v) { return Math.round(v) }

  function draw(now) {
    var animate = !reduce.matches
    var ts = animate ? now / 1000 : 0

    // autopilot cursor: wanders when the real pointer has been quiet for a while
    var idle = !finePointer.matches || now - pointer.last > 3500
    if (animate) {
      var a = 0.44 * (1 + 0.1 * Math.sin(ts * 0.11)), b = 0.38 * (1 + 0.1 * Math.sin(ts * 0.09 + 2))
      ghost.x = W_ * (0.5 + a * Math.sin(ts * 0.65))
      ghost.y = H_ * (0.48 + b * Math.sin(ts * 0.39 + 1.1))
      var gt = idle && !etch ? quietAt(ghost.x, ghost.y, POINTER_REACH) * 0.7 : 0
      ghost.strength += (gt - ghost.strength) * 0.08
      if (idle && !etch && !charging) {
        if (!ghost.next) ghost.next = now + 1000 + Math.random() * 1000
        if (now >= ghost.next) {
          // Only stamp in open field, never on top of the nav or the copy.
          if (quietAt(ghost.x, ghost.y, qr + 50) >= 1) addStamp(ghost.x, ghost.y, Math.random() * 0.2, now)
          ghost.next = now + 2000 + Math.random() * 1000
        }
      } else {
        ghost.next = 0
      }
    }
    pointer.strength += (pointer.target - pointer.strength) * 0.3
    stamps = stamps.filter(function (s) { return (now - s.born) / 1000 < s.life })

    var glows = []
    var reach = function (s) { return 12 * cw * (0.45 + 0.55 * s) }
    if (pointer.strength > 0.01) glows.push({ x: pointer.x, y: pointer.y, strength: pointer.strength, reach: reach(pointer.strength) })
    if (ghost.strength > 0.01) glows.push({ x: ghost.x, y: ghost.y, strength: ghost.strength, reach: reach(ghost.strength) })

    ctx.fillStyle = P.bg
    ctx.fillRect(0, 0, W_, H_)

    // field
    var hasInter = glows.length > 0 || stamps.length > 0 || !!charging
    for (var y = 0; y < nRows; y++) {
      var row = row0 + y
      var py = oy + row * cw
      var y0 = px(py), hh = px(py + cw) - y0
      var cy = py + cw / 2
      for (var x = 0; x < nCols; x++) {
        var col = col0 + x
        if (row >= 0 && row < W.rows && col >= 0 && col < W.cols && W.data[row].charCodeAt(col) === 49) continue
        var m = mask[y * nCols + x]
        var h = 0
        if (m > 0.002) {
          var nx = col / 9, ny = row / 9
          var n = 0.6 * sampleNoise(noise, nx + ts * 0.14, ny - ts * 0.055) + 0.4 * sampleNoise(noise, nx * 0.55 - ts * 0.08, ny * 0.55 + ts * 0.06)
          var tw = 0.5 + 0.5 * Math.sin(ts * 1.1 + rnd[(row * 37 + col * 11) & 4095] * 6.283)
          h = m * (0.3 + 0.52 * n * n + 0.18 * tw) * 0.78
        }
        var cx = ox + col * cw + cw / 2
        var inter = 0
        if (hasInter) {
          var gl = glowAt(cx, cy, glows)
          var st = stamps.length || charging ? stampAmp(cx, cy, now) : 0
          inter = Math.max(gl, st)
          h += gl * 0.6 + st * 1.15
        }
        var th = 0.78 * bayer[(row & 7) * 8 + (col & 7)] + 0.22 * rnd[((row & 63) * 64 + (col & 63)) & 4095]
        if (h <= th) continue
        // Strong cells step up a tone so the field has depth, not one flat colour.
        ctx.fillStyle = inter > 0.34 ? P.lit : inter > 0.1 || h > th + 0.42 ? P.mid : P.dim
        var x0 = px(ox + col * cw)
        ctx.fillRect(x0, y0, px(ox + (col + 1) * cw) - x0, hh)
      }
    }

    // wordmark
    var wordGlows = glows.filter(function (g) {
      return g.x > ox - g.reach && g.x < ox + W.cols * cw + g.reach && g.y > oy - g.reach && g.y < oy + W.rows * cw + g.reach
    })
    var eP = -1
    if (etch) {
      eP = (now - etch.start) / etch.dur
      if (eP > 1.25) { etch = null; eP = -1 }
    }
    for (var wy = 0; wy < W.rows; wy++) {
      var line = W.data[wy]
      var band = P[BANDS[Math.floor((wy / W.rows) * BANDS.length)]]
      var wy0 = px(oy + wy * cw), wh = px(oy + (wy + 1) * cw) - wy0
      var wcy = oy + wy * cw + cw / 2
      for (var wx = 0; wx < W.cols; wx++) {
        if (line.charCodeAt(wx) !== 49) continue
        var wcx = ox + wx * cw + cw / 2
        var color = band
        if (eP >= 0) {
          var r = etch.order[wy * W.cols + wx]
          if (eP < r) continue
          var since = eP - r
          if (etch.name === 'decrypt' && since < 0.18) {
            var pool = [P.crest, P.hover, P.lit, P.mid, P.dim]
            color = pool[Math.floor(now / 70 + wx * 7 + wy * 13) % pool.length]
          } else if (since < (etch.name === 'laser' ? 0.16 : 0.07)) {
            color = P.crest
          } else if (since < 0.2) {
            color = mixHex(P.crest, band, (since - 0.07) / 0.13)
          }
        } else if (hasInter) {
          var v = Math.max(glowAt(wcx, wcy, wordGlows), stamps.length || charging ? stampAmp(wcx, wcy, now) : 0)
          if (v > 0.45) color = P.crest
          else if (v > 0.12) color = P.hover
        }
        ctx.fillStyle = color
        var wx0 = px(ox + wx * cw)
        ctx.fillRect(wx0, wy0, px(ox + (wx + 1) * cw) - wx0, wh)
      }
    }
  }

  // ---------- loop ----------

  var raf = 0
  var lastFrame = 0

  // Under reduced motion the ambient drift, ghost cursor and reveal stay off, but what the
  // visitor does with the pointer still answers. The loop then runs only while that lasts.
  function interacting() {
    return pointer.target > 0.01 || pointer.strength > 0.01 || stamps.length > 0 || !!charging
  }

  function needsLoop() {
    return visible && !document.hidden && (!reduce.matches || interacting())
  }

  function tick(t) {
    if (t - lastFrame >= FRAME_MS) {
      lastFrame = t
      draw(t)
    }
    raf = needsLoop() ? requestAnimationFrame(tick) : 0
  }

  function kick() {
    if (!raf && needsLoop()) raf = requestAnimationFrame(tick)
  }

  function refresh() {
    if (!layout()) return
    kick()
    if (reduce.matches) draw(performance.now())
  }

  var ro = new ResizeObserver(refresh)
  ro.observe(hero)
  ro.observe(wordEl)

  new IntersectionObserver(function (entries) {
    visible = entries[0].isIntersecting
    if (visible) kick()
  }, { rootMargin: '64px' }).observe(hero)

  document.addEventListener('visibilitychange', kick)
  window.addEventListener('ba-motion', function () {
    etch = null
    stamps = []
    charging = null
    refresh()
    if (reduce.matches) draw(0)
    else play()
  })

  window.addEventListener('ba-theme', function () {
    P = readPalette()
    if (reduce.matches) draw(0)
    else play()
  })
  window.addEventListener('ba-etch', function (e) { play(e.detail) })
  window.addEventListener('ba-quiet', refresh)

  BA.etch = { play: play, effects: EFFECTS }

  // First paint. The reveal plays once on load unless reduced motion is requested.
  if (layout()) {
    if (reduce.matches) draw(0)
    else play(etchParam())
  }
  // Fonts shift text; re-measure once they settle so quiet zones line up.
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(refresh)
})()
