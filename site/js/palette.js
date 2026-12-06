/* Command palette. Open with Ctrl/Cmd+K or "/". Jump to a section, a difference,
   switch theme, or run an action. */
(function () {
  'use strict'

  var BA = (window.BA = window.BA || {})
  var root = document.documentElement
  var page = document.getElementById('page')
  var reduce = { get matches() { return BA.motion ? BA.motion.reduced() : true } }

  var dlg = null
  var input = null
  var listEl = null
  var liveEl = null
  var items = []
  var shown = []
  var active = 0
  var opener = null
  var lastPointer = { x: -1, y: -1 }

  function slug(s) {
    return s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
  }

  function scrollTo(target) {
    var node = typeof target === 'string' ? document.querySelector(target) : target
    if (!node) return
    node.scrollIntoView({ behavior: reduce.matches ? 'auto' : 'smooth', block: 'start' })
    if (typeof target === 'string' && history.replaceState) history.replaceState(null, '', target)
  }

  function collect() {
    var out = [
      { label: 'Home', group: 'Go', run: function () { scrollTo('#top') } },
      { label: 'What is different', group: 'Go', run: function () { scrollTo('#differences') } },
      { label: 'Themes', group: 'Go', run: function () { scrollTo('#themes') } },
      { label: 'Install', group: 'Go', run: function () { scrollTo('#install') } },
    ]
    document.querySelectorAll('.diff-list > div').forEach(function (row) {
      var dt = row.querySelector('dt')
      var dd = row.querySelector('dd')
      if (!dt) return
      if (!row.id) row.id = 'diff-' + slug(dt.textContent)
      out.push({
        label: dt.textContent.trim(),
        group: 'Differences',
        keywords: dd ? dd.textContent : '',
        run: function () { scrollTo(row) },
      })
    })
    out.push(
      { label: 'Open theme picker', group: 'Actions', keywords: 'themes colors t', hint: 'T', run: function () { window.dispatchEvent(new CustomEvent('ba-open-picker')) }, after: true },
      { label: 'Replay wordmark animation', group: 'Actions', keywords: 'etch hero logo', run: function () { scrollTo('#top'); window.dispatchEvent(new CustomEvent('ba-etch')) } },
      { label: 'Copy install commands', group: 'Actions', keywords: 'clone git', run: function () { window.dispatchEvent(new CustomEvent('ba-copy-install')) } },
      reduce.matches
        ? { label: 'Turn animations on', group: 'Actions', keywords: 'motion reduce accessibility effects', run: function () { BA.motion.set('on') } }
        : { label: 'Turn animations off', group: 'Actions', keywords: 'motion reduce accessibility effects', run: function () { BA.motion.set('off') } }
    )
    if (BA.motion && BA.motion.pref()) {
      out.push({ label: 'Animations: follow system setting', group: 'Actions', keywords: 'motion reset', run: function () { BA.motion.set('') } })
    }
    ;(BA.theme ? BA.theme.list : []).forEach(function (t) {
      out.push({ label: 'Theme: ' + t.name, group: 'Themes', keywords: t.id, themeId: t.id })
    })
    out.push({ label: 'Omarchy (upstream)', group: 'Links', keywords: 'omarchy.org', href: 'https://omarchy.org' })
    return out
  }

  function score(item, tokens) {
    var label = item.label.toLowerCase()
    var hay = label + ' ' + item.group.toLowerCase() + ' ' + (item.keywords || '').toLowerCase()
    var s = 0
    for (var i = 0; i < tokens.length; i++) {
      var at = hay.indexOf(tokens[i])
      if (at < 0) return -1
      s += label.indexOf(tokens[i]) === 0 ? 3 : label.indexOf(tokens[i]) > 0 ? 2 : 1
    }
    return s
  }

  function filter(q) {
    var tokens = q.toLowerCase().split(/\s+/).filter(Boolean)
    if (!tokens.length) return items.filter(function (i) { return i.group !== 'Themes' })
    return items
      .map(function (it, order) { return { it: it, s: score(it, tokens), order: order } })
      .filter(function (r) { return r.s >= 0 })
      .sort(function (a, b) { return b.s - a.s || a.order - b.order })
      .map(function (r) { return r.it })
      .slice(0, 40)
  }

  function renderList() {
    shown = filter(input.value)
    active = Math.min(active, Math.max(shown.length - 1, 0))
    listEl.textContent = ''
    if (!shown.length) {
      var none = document.createElement('p')
      none.className = 'pal-none'
      none.textContent = 'Nothing matches "' + input.value.trim() + '".'
      listEl.appendChild(none)
      liveEl.textContent = 'No matches'
      input.removeAttribute('aria-activedescendant')
      return
    }
    var ul = document.createElement('ul')
    ul.setAttribute('role', 'listbox')
    ul.setAttribute('aria-label', 'Results')
    shown.forEach(function (it, i) {
      var li = document.createElement('li')
      var b = document.createElement('button')
      b.type = 'button'
      b.tabIndex = -1
      b.id = 'pal-opt-' + i
      b.setAttribute('role', 'option')
      b.setAttribute('aria-selected', i === active ? 'true' : 'false')
      var label = document.createElement('span')
      label.className = 'pal-label'
      label.textContent = it.label
      var group = document.createElement('span')
      group.className = 'pal-group'
      group.textContent = it.hint || it.group
      b.appendChild(label)
      b.appendChild(group)
      b.addEventListener('pointerdown', function (e) { e.preventDefault() })
      b.addEventListener('click', function () { run(it) })
      b.addEventListener('pointermove', function (e) {
        if (e.clientX === lastPointer.x && e.clientY === lastPointer.y) return
        lastPointer = { x: e.clientX, y: e.clientY }
        setActive(i)
      })
      li.appendChild(b)
      ul.appendChild(li)
    })
    listEl.appendChild(ul)
    input.setAttribute('aria-activedescendant', 'pal-opt-' + active)
    liveEl.textContent = shown.length + (shown.length === 1 ? ' result' : ' results')
  }

  function setActive(i) {
    if (i === active || !shown.length) return
    var prev = document.getElementById('pal-opt-' + active)
    var next = document.getElementById('pal-opt-' + i)
    if (prev) prev.setAttribute('aria-selected', 'false')
    active = i
    if (next) {
      next.setAttribute('aria-selected', 'true')
      next.scrollIntoView({ block: 'nearest' })
    }
    input.setAttribute('aria-activedescendant', 'pal-opt-' + i)
  }

  function run(it) {
    if (it.themeId) {
      BA.theme.set(it.themeId, { onApply: function () { close(true) } })
      return
    }
    close(true)
    if (it.href) { window.location.href = it.href; return }
    // Let focus settle back on the page before the action moves things around.
    setTimeout(function () { it.run && it.run() }, 0)
  }

  function onKey(e) {
    if (e.key === 'Escape') {
      e.preventDefault()
      if (input.value) { input.value = ''; active = 0; renderList() } else close()
    } else if (e.key === 'ArrowDown') {
      e.preventDefault()
      setActive(Math.min(active + 1, shown.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActive(Math.max(active - 1, 0))
    } else if (e.key === 'Enter') {
      e.preventDefault()
      if (shown[active]) run(shown[active])
    } else if (e.key === 'Tab') {
      e.preventDefault() // keep focus in the input
    }
  }

  function open() {
    if (dlg || root.hasAttribute('data-modal')) return
    opener = document.activeElement
    items = collect()
    dlg = document.createElement('div')
    dlg.className = 'pal'
    dlg.setAttribute('role', 'dialog')
    dlg.setAttribute('aria-modal', 'true')
    dlg.setAttribute('aria-label', 'Search Beararchy')
    var scrim = document.createElement('div')
    scrim.className = 'pal-scrim'
    scrim.setAttribute('aria-hidden', 'true')
    scrim.addEventListener('click', function () { close() })
    var box = document.createElement('div')
    box.className = 'pal-box'
    input = document.createElement('input')
    input.type = 'search'
    input.className = 'pal-input'
    input.placeholder = 'Search, jump, switch theme…'
    input.setAttribute('aria-label', 'Search Beararchy')
    input.setAttribute('role', 'combobox')
    input.setAttribute('aria-expanded', 'true')
    input.setAttribute('aria-controls', 'pal-list')
    input.autocomplete = 'off'
    input.spellcheck = false
    input.addEventListener('input', function () { active = 0; renderList() })
    listEl = document.createElement('div')
    listEl.className = 'pal-list'
    listEl.id = 'pal-list'
    liveEl = document.createElement('div')
    liveEl.className = 'sr-only'
    liveEl.setAttribute('aria-live', 'polite')
    box.appendChild(input)
    box.appendChild(listEl)
    dlg.appendChild(scrim)
    dlg.appendChild(box)
    dlg.appendChild(liveEl)
    dlg.addEventListener('keydown', onKey)
    document.body.appendChild(dlg)
    root.setAttribute('data-modal', 'palette')
    if (page) page.inert = true
    active = 0
    renderList()
    input.focus()
  }

  function close(skipFocus) {
    if (!dlg) return
    dlg.remove()
    dlg = null
    root.removeAttribute('data-modal')
    if (page) page.inert = false
    if (!skipFocus && opener && opener.focus) opener.focus({ preventScroll: true })
  }

  function typing(t) {
    return t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)
  }

  window.addEventListener('keydown', function (e) {
    if (dlg) return
    var chord = (e.metaKey || e.ctrlKey) && e.key && e.key.toLowerCase() === 'k'
    var slash = e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey && !typing(e.target)
    if (!chord && !slash) return
    if (root.hasAttribute('data-modal')) return
    e.preventDefault()
    open()
  })
  window.addEventListener('ba-open-palette', open)

  BA.palette = { open: open, close: close, scrollTo: scrollTo }
})()
