/* Theme picker: a carousel of live theme miniatures.
   Open with T or from the nav. Left/Right browse, Enter applies, Esc closes. */
(function () {
  'use strict'

  var BA = (window.BA = window.BA || {})
  var themes = (BA.theme && BA.theme.list) || []
  if (!themes.length) return

  var root = document.documentElement
  var page = document.getElementById('page')

  var dlg = null
  var index = 0
  var opener = null
  var swipe = { id: -1, from: 0, moved: 0 }

  // A fixed scatter of "field" pixels for the miniature, in container-width units.
  var DOTS = (function () {
    var s = 7331, out = []
    var r = function () { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296 }
    while (out.length < 70) {
      var x = r() * 98, y = r() * 54
      var centre = x > 14 && x < 84 && y > 12 && y < 50 // keep the wordmark area clear
      var edge = Math.max(Math.abs(x - 49) / 49, Math.abs(y - 27) / 27)
      if (!centre && r() < edge * edge) out.push({ x: Math.round(x / 1.4) * 1.4, y: Math.round(y / 1.4) * 1.4, lit: r() > 0.72 })
    }
    return out
  })()
  var DOT_SHADOW = DOTS.map(function (d) {
    return d.x.toFixed(1) + 'cqw ' + d.y.toFixed(1) + 'cqw 0 var(' + (d.lit ? '--field-mid' : '--field-dim') + ')'
  }).join(',')

  function el(tag, cls, attrs) {
    var n = document.createElement(tag)
    if (cls) n.className = cls
    if (attrs) Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]) })
    return n
  }

  function card(t) {
    var c = el('div', 'pk-card', { 'data-theme': t.id })
    var scr = el('div', 'pk-screen')
    var dots = el('i', 'pk-dots')
    dots.style.boxShadow = DOT_SHADOW
    scr.appendChild(dots)
    scr.appendChild(el('div', 'pk-nav'))
    scr.appendChild(el('div', 'pk-word'))
    scr.appendChild(el('div', 'pk-head'))
    scr.appendChild(el('div', 'pk-line'))
    var b = el('div', 'pk-btns')
    b.appendChild(el('b', 'pk-btn-a'))
    b.appendChild(el('b', 'pk-btn-b'))
    scr.appendChild(b)
    c.appendChild(scr)
    return c
  }

  function build() {
    dlg = el('div', 'pk', { role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Theme picker', tabindex: '-1' })
    var scrim = el('div', 'pk-scrim', { 'aria-hidden': 'true' })
    scrim.addEventListener('click', close)
    var stage = el('div', 'pk-stage')
    var track = el('div', 'pk-track')
    themes.forEach(function (t, i) {
      var wrap = el('div', 'pk-slot', { 'aria-hidden': 'true' })
      var btn = el('button', 'pk-card-btn', { type: 'button', tabindex: '-1', 'aria-label': 'Show ' + t.name })
      btn.appendChild(card(t))
      btn.addEventListener('click', function () {
        if (i === index) apply()
        else go(shortest(i - index))
      })
      wrap.appendChild(btn)
      track.appendChild(wrap)
    })
    var name = el('button', 'pk-name', { type: 'button' })
    name.appendChild(el('span'))
    name.addEventListener('click', apply)
    var prev = el('button', 'pk-arrow pk-prev', { type: 'button', 'aria-label': 'Previous theme' })
    prev.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2"/></svg>'
    prev.addEventListener('click', function (e) { e.stopPropagation(); go(-1) })
    var next = el('button', 'pk-arrow pk-next', { type: 'button', 'aria-label': 'Next theme' })
    next.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2"/></svg>'
    next.addEventListener('click', function (e) { e.stopPropagation(); go(1) })
    var live = el('div', 'sr-only', { 'aria-live': 'polite' })
    var hint = el('p', 'pk-hint')
    hint.textContent = 'Left and right to browse. Enter to apply. Esc to close.'

    stage.appendChild(track)
    stage.appendChild(name)
    stage.appendChild(prev)
    stage.appendChild(next)
    dlg.appendChild(scrim)
    dlg.appendChild(stage)
    dlg.appendChild(hint)
    dlg.appendChild(live)

    dlg.addEventListener('keydown', onKey)
    dlg.addEventListener('pointerdown', function (e) {
      if (e.pointerType === 'touch') swipe = { id: e.pointerId, from: e.clientX, moved: 0 }
    })
    dlg.addEventListener('pointermove', function (e) {
      if (e.pointerId === swipe.id) swipe.moved = e.clientX - swipe.from
    })
    dlg.addEventListener('pointerup', function (e) {
      if (e.pointerId !== swipe.id) return
      var moved = swipe.moved
      swipe.id = -1
      if (Math.abs(moved) > 44) go(moved < 0 ? 1 : -1)
    })
    dlg.addEventListener('click', function (e) {
      if (Math.abs(swipe.moved) > 44) { swipe.moved = 0; e.preventDefault(); e.stopPropagation() }
    }, true)
  }

  function shortest(d) {
    var n = themes.length
    if (d > n / 2) return d - n
    if (d < -n / 2) return d + n
    return d
  }

  function render(announce) {
    var slots = dlg.querySelectorAll('.pk-slot')
    slots.forEach(function (slot, i) {
      var a = shortest(i - index)
      var o = Math.abs(a)
      if (o > 2) { slot.hidden = true; return }
      slot.hidden = false
      var shift = a === 0 ? 0 : Math.sign(a) * (6 + o * 12)
      slot.style.transform = 'translateX(' + shift + '%) scale(' + (o === 0 ? 1 : 0.88) + ')'
      slot.style.zIndex = String(10 - o)
      slot.classList.toggle('is-active', a === 0)
      slot.setAttribute('aria-hidden', a === 0 ? 'false' : 'true')
      slot.firstChild.tabIndex = -1
    })
    var t = themes[index]
    var name = dlg.querySelector('.pk-name')
    name.setAttribute('data-theme', t.id)
    name.setAttribute('aria-label', 'Use ' + t.name)
    name.firstChild.textContent = t.name
    if (announce) dlg.querySelector('[aria-live]').textContent = t.name
  }

  function go(d) {
    var n = themes.length
    index = (index + d + n) % n
    render(true)
  }

  function apply() {
    var id = themes[index].id
    if (id === BA.theme.current()) { close(); return }
    BA.theme.set(id, { onApply: function () { close(true) } })
  }

  function onKey(e) {
    if (e.key === 'ArrowLeft') { e.preventDefault(); go(-1) }
    else if (e.key === 'ArrowRight') { e.preventDefault(); go(1) }
    else if (e.key === 'Home') { e.preventDefault(); index = 0; render(true) }
    else if (e.key === 'End') { e.preventDefault(); index = themes.length - 1; render(true) }
    else if (e.key === 'Escape') { e.preventDefault(); close() }
    else if (e.key === 'Enter' && !(e.target.closest && e.target.closest('.pk-arrow'))) { e.preventDefault(); apply() }
    else if (e.key === 'Tab') {
      // Keep focus on the three real controls.
      var ctrls = [dlg.querySelector('.pk-prev'), dlg.querySelector('.pk-name'), dlg.querySelector('.pk-next')]
      var i = ctrls.indexOf(document.activeElement)
      e.preventDefault()
      var nextI = e.shiftKey ? (i <= 0 ? ctrls.length - 1 : i - 1) : (i + 1) % ctrls.length
      ctrls[nextI].focus()
    }
  }

  function open() {
    if (dlg || root.hasAttribute('data-modal')) return
    opener = document.activeElement
    var cur = BA.theme.current()
    index = Math.max(0, themes.findIndex(function (t) { return t.id === cur }))
    build()
    render(false)
    document.body.appendChild(dlg)
    root.setAttribute('data-modal', 'picker')
    if (page) page.inert = true
    dlg.querySelector('.pk-name').focus()
  }

  function close() {
    if (!dlg) return
    dlg.remove()
    dlg = null
    root.removeAttribute('data-modal')
    if (page) page.inert = false
    if (opener && opener.focus) opener.focus({ preventScroll: true })
  }

  function typing(t) {
    return t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)
  }

  window.addEventListener('keydown', function (e) {
    var chord = e.code === 'Space' && e.metaKey && e.ctrlKey && e.shiftKey
    var plain = e.key && e.key.toLowerCase() === 't' && !e.metaKey && !e.ctrlKey && !e.altKey && !typing(e.target)
    if (!chord && !plain) return
    if (!dlg && root.hasAttribute('data-modal')) return
    e.preventDefault()
    if (dlg) close(); else open()
  })
  window.addEventListener('ba-open-picker', open)

  BA.picker = { open: open, close: close }
})()
