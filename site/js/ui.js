/* Page behaviour: scroll-aware nav, mobile menu, typed text, copy button,
   live theme swatches and the buttons that open the picker and palette. */
(function () {
  'use strict'

  var BA = (window.BA = window.BA || {})
  var reduce = { get matches() { return BA.motion ? BA.motion.reduced() : true } }

  // ---------- nav: transparent over the hero, solid after it ----------

  var header = document.querySelector('[data-nav]')
  var hero = document.querySelector('[data-hero]')
  if (header && hero) {
    var watch = function () {
      var h = header.getBoundingClientRect().height
      if (watch.io) watch.io.disconnect()
      watch.io = new IntersectionObserver(function (entries) {
        if (entries[0].isIntersecting) header.setAttribute('data-nav-blend', '')
        else header.removeAttribute('data-nav-blend')
      // Go solid a little before the hero's bottom edge reaches the bar, so the
      // hint line at the bottom of the hero never shows through the nav.
      }, { rootMargin: '-' + (h + 110) + 'px 0px 0px 0px' })
      watch.io.observe(hero)
    }
    watch()
    new ResizeObserver(watch).observe(header)
  }

  // ---------- mobile menu ----------

  var toggle = document.querySelector('[data-nav-toggle]')
  var menu = document.getElementById('nav-menu')
  if (toggle && menu) {
    var setMenu = function (open) {
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false')
      menu.hidden = !open
    }
    setMenu(false)
    toggle.addEventListener('click', function () { setMenu(menu.hidden) })
    menu.addEventListener('click', function (e) { if (e.target.closest('a')) setMenu(false) })
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !menu.hidden) { setMenu(false); toggle.focus() }
    })
    document.addEventListener('click', function (e) {
      if (!menu.hidden && !menu.contains(e.target) && !toggle.contains(e.target)) setMenu(false)
    })
    window.matchMedia('(min-width: 721px)').addEventListener('change', function (m) { if (m.matches) setMenu(false) })
  }

  // ---------- buttons that open overlays ----------

  document.querySelectorAll('[data-open-picker]').forEach(function (b) {
    b.addEventListener('click', function () { window.dispatchEvent(new CustomEvent('ba-open-picker')) })
  })
  document.querySelectorAll('[data-open-palette]').forEach(function (b) {
    b.addEventListener('click', function () { window.dispatchEvent(new CustomEvent('ba-open-palette')) })
  })

  // ---------- typed text ----------

  function typeInto(el) {
    var full = el.textContent
    var isCode = el.tagName === 'CODE'
    el.textContent = ''
    var sr = document.createElement('span')
    sr.className = 'sr-only'
    sr.textContent = full
    var done = document.createElement('span')
    done.setAttribute('aria-hidden', 'true')
    var caret = document.createElement('span')
    caret.className = 'typed-caret'
    caret.setAttribute('aria-hidden', 'true')
    var rest = document.createElement('span')
    rest.setAttribute('aria-hidden', 'true')
    rest.style.visibility = 'hidden'
    rest.textContent = full
    el.appendChild(sr)
    el.appendChild(done)
    el.appendChild(caret)
    el.appendChild(rest)
    el.setAttribute('data-typing', '1')

    var i = 0
    var step = function () {
      if (i >= full.length) { el.setAttribute('data-typing', '0'); return }
      var ch = full[i]
      i++
      done.textContent = full.slice(0, i)
      rest.textContent = full.slice(i)
      var base = isCode ? 14 : 34
      var wait = ch === '\n' ? 260 : base + Math.random() * base
      setTimeout(step, wait)
    }
    step()
  }

  var typedEls = document.querySelectorAll('[data-typed]')
  if (typedEls.length && !reduce.matches && 'IntersectionObserver' in window) {
    typedEls.forEach(function (el) {
      // Reserve the final text so nothing reflows while it types.
      var io = new IntersectionObserver(function (entries) {
        if (!entries[0].isIntersecting) return
        io.disconnect()
        typeInto(el)
      }, { threshold: 0.6 })
      io.observe(el)
    })
  }

  // ---------- copy ----------

  var copyBtn = document.querySelector('[data-copy]')
  var copyStatus = document.getElementById('copy-status')
  var copySource = document.querySelector('[data-copy-source]')
  var copyTimer = 0

  function copyText() {
    var node = copySource
    if (!node) return Promise.reject()
    var srOnly = node.querySelector('.sr-only')
    var text = (srOnly ? srOnly.textContent : node.textContent).trim()
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text)
    return new Promise(function (resolve, reject) {
      var ta = document.createElement('textarea')
      ta.value = text
      ta.setAttribute('readonly', '')
      ta.style.position = 'fixed'
      ta.style.opacity = '0'
      document.body.appendChild(ta)
      ta.select()
      var ok = false
      try { ok = document.execCommand('copy') } catch (e) { ok = false }
      ta.remove()
      ok ? resolve() : reject()
    })
  }

  function doCopy() {
    if (!copyBtn) return
    copyText().then(function () {
      copyBtn.textContent = 'Copied'
      if (copyStatus) copyStatus.textContent = 'Install commands copied'
    }, function () {
      copyBtn.textContent = 'Press Ctrl+C'
      if (copyStatus) copyStatus.textContent = 'Copy failed. Select the text and copy it.'
    })
    clearTimeout(copyTimer)
    copyTimer = setTimeout(function () { copyBtn.textContent = 'Copy' }, 1800)
  }

  if (copyBtn) copyBtn.addEventListener('click', doCopy)
  window.addEventListener('ba-copy-install', function () {
    if (BA.palette) BA.palette.scrollTo('#install')
    setTimeout(doCopy, 120)
  })

  // ---------- theme swatches ----------

  var swatchHost = document.getElementById('theme-swatches')
  if (swatchHost && BA.theme) {
    BA.theme.list.forEach(function (t) {
      var b = document.createElement('button')
      b.type = 'button'
      b.className = 'swatch'
      b.setAttribute('data-theme', t.id)
      b.setAttribute('data-swatch', t.id)
      b.setAttribute('aria-pressed', 'false')
      b.innerHTML =
        '<span class="swatch-chips" aria-hidden="true"><i></i><i></i><i></i></span>' +
        '<span class="swatch-name"></span>'
      b.querySelector('.swatch-name').textContent = t.name
      b.addEventListener('click', function () { BA.theme.set(t.id) })
      swatchHost.appendChild(b)
    })
    var mark = function () {
      var cur = BA.theme.current()
      swatchHost.querySelectorAll('[data-swatch]').forEach(function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-swatch') === cur ? 'true' : 'false')
      })
    }
    mark()
    window.addEventListener('ba-theme', mark)
  }

  // ---------- reduced-motion note ----------

  var note = document.querySelector('[data-motion-note]')
  if (note && BA.motion) {
    var showNote = function () { note.hidden = !BA.motion.reduced() }
    showNote()
    window.addEventListener('ba-motion', showNote)
    note.querySelector('button').addEventListener('click', function () { BA.motion.set('on') })
  }

  // ---------- re-measure the hero once the intro has settled ----------

  var settle = function () { window.dispatchEvent(new CustomEvent('ba-quiet')) }
  window.addEventListener('load', function () { setTimeout(settle, 900) })
})()
