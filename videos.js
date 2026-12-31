// Only canonical platform embeds may be loaded, never arbitrary HTML from JSON.
window.homeVideos = (() => {
  const panel = document.getElementById('home-videos')
  const storageKey = 'muzeneabi:last-video'
  let videos, active = false, rotation

  function parse(value) {
    try {
      const url = new URL(value)
      if (url.protocol !== 'https:') return
      const host = url.hostname.replace(/^www\./, '')
      if (host === 'instagram.com') {
        const code = url.pathname.match(/^\/(?:reels?|p)\/([\w-]{5,30})\/?$/)?.[1]
        if (!code) return
        const href = 'https://www.instagram.com/p/' + code + '/'
        return {href, src:href+'embed/', platform:'Instagram'}
      }
      let id
      if (host === 'youtu.be') id = url.pathname.slice(1)
      if (host === 'youtube.com' || host === 'm.youtube.com') {
        id = url.pathname === '/watch' ? url.searchParams.get('v') :
          url.pathname.match(/^\/shorts\/([\w-]+)\/?$/)?.[1]
      }
      if (!/^[\w-]{11}$/.test(id || '')) return
      return {href:'https://www.youtube.com/shorts/'+id,
        src:'https://www.youtube-nocookie.com/embed/'+id+'?playsinline=1&rel=0', platform:'YouTube'}
    } catch { return }
  }

  const player = document.getElementById('player')
  player.addEventListener('close', () => player.replaceChildren())
  player.addEventListener('click', event => {
    if (event.target === player) player.close()
  })

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')
  const search = document.getElementById('search')
  let timer, paused = reduced.matches, hovering = false
  const pauseKey = storageKey + ':paused'
  try { paused ||= localStorage.getItem(pauseKey) === '1' } catch {}
  const toggle = document.createElement('button')
  toggle.type = 'button'
  toggle.className = 'video-auto'
  function schedule() {
    clearTimeout(timer)
    toggle.textContent = paused ? '▶' : 'Ⅱ'
    toggle.setAttribute('aria-label', paused ? 'Otomatik geçişi başlat' : 'Otomatik geçişi durdur')
    toggle.title = toggle.getAttribute('aria-label')
    if (!active || paused || hovering || document.hidden || player.open ||
        videos?.length < 2 || !videos || search.contains(document.activeElement) ||
        (panel.contains(document.activeElement) && document.activeElement !== toggle)) return
    timer = setTimeout(() => next(1, true), 12000)
  }
  toggle.onclick = () => {
    paused = !paused
    try { localStorage.setItem(pauseKey, paused ? '1' : '0') } catch {}
    schedule()
  }
  reduced.addEventListener('change', () => { paused = reduced.matches; schedule() })
  document.addEventListener('visibilitychange', schedule)
  document.addEventListener('focusin', schedule)
  document.addEventListener('focusout', () => queueMicrotask(schedule))
  panel.addEventListener('pointerenter', e => {
    if (e.pointerType === 'mouse') { hovering = true; schedule() }
  })
  panel.addEventListener('pointerleave', () => { hovering = false; schedule() })
  player.addEventListener('close', schedule)

  function play(item) {
    clearTimeout(timer)
    const controls = document.createElement('div')
    controls.className = 'dialog-actions'
    const open = document.createElement('a')
    open.href = item.href
    open.target = '_blank'
    open.rel = 'noopener noreferrer'
    open.textContent = item.platform === 'Instagram' ? 'Instagram’da aç' : 'YouTube’da aç'
    const close = document.createElement('button')
    close.setAttribute('aria-label','Kapat')
    close.textContent = '✕'
    close.onclick = () => player.close()
    controls.append(open, close)
    const frame = document.createElement('iframe')
    frame.title = item.title || item.platform
    frame.referrerPolicy = 'strict-origin-when-cross-origin'
    frame.allow = 'fullscreen; picture-in-picture; encrypted-media'
    frame.allowFullscreen = true
    frame.src = item.src
    frame.className = item.platform.toLowerCase()
    player.replaceChildren(controls, frame)
    player.showModal()
    player.scrollTop = 0
  }

  function next(step=1, automatic=false) {
    if (!active || !videos?.length) return
    if (step > 0 && pendingVideos) {
      videos = pendingVideos
      pendingVideos = null
    }
    const keepFocus = document.activeElement === toggle
    const ids = videos.map(v => v.href)
    const key = storageKey + ':shuffle'
    let last
    try {
      last = localStorage.getItem(storageKey)
      rotation = JSON.parse(localStorage.getItem(key)) || rotation
    } catch {}
    if (!Array.isArray(rotation?.ids) || rotation.ids.join() !== ids.join() ||
        !Array.isArray(rotation.order) || !Number.isInteger(rotation.cursor)) {
      // Newly imported clips appear first on a returning visitor's next round.
      const fresh = Array.isArray(rotation?.ids) ? ids.filter(id => !rotation.ids.includes(id)) : []
      rotation = {ids, order:[], cursor:-1, fresh}
    }
    const {order} = rotation
    if (step < 0 && rotation.cursor > 0) {
      rotation.cursor--
    } else {
      if (rotation.cursor+1 >= order.length) {
        const batch = ids.slice()
        for (let i=batch.length-1; i>0; i--) {
          const j = Math.floor(Math.random()*(i+1))
          ;[batch[i],batch[j]] = [batch[j],batch[i]]
        }
        if (rotation.fresh?.length) {
          const fresh = new Set(rotation.fresh)
          batch.sort((a,b) => Number(fresh.has(b))-Number(fresh.has(a)))
          delete rotation.fresh
        }
        if (batch.length>1 && batch[0]===(order.at(-1) || last)) {
          batch.push(batch.shift())
        }
        if (order.length >= 2*ids.length) {
          order.splice(0,ids.length)
          rotation.cursor -= ids.length
        }
        order.push(...batch)
      }
      rotation.cursor++
    }
    const index = rotation.cursor % videos.length
    const item = videos.find(v=>v.href===order[rotation.cursor]) || videos[0]
    try {
      localStorage.setItem(storageKey,item.href)
      localStorage.setItem(key,JSON.stringify(rotation))
    } catch {}
    const bar = document.createElement('div')
    bar.className = 'bar'
    bar.innerHTML = '<span class="kicker">İngiltere ile ilgili videolar</span>'
    if (videos.length > 1) {
      const nav = document.createElement('div')
      nav.className = 'turns'
      const count = document.createElement('span')
      count.textContent = [index+1,videos.length].map(n=>String(n).padStart(2,'0')).join(' / ')
      nav.append(count)
      for (const delta of [-1,1]) {
        const button = document.createElement('button')
        button.disabled = delta < 0 && rotation.cursor === 0
        button.setAttribute('aria-label', delta===1 ? 'Sonraki video' : 'Önceki video')
        button.innerHTML = '<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>'
        if (delta===-1) button.firstChild.style.transform='rotate(180deg)'
        button.onclick = () => {
          next(delta)
          panel.querySelectorAll('.turns button')[delta===1?1:0].focus({preventScroll:true})
        }
        nav.append(button)
      }
      nav.append(toggle)
      bar.append(nav)
    }
    const preview = document.createElement('button')
    preview.className = 'preview'
    preview.dataset.video = item.src
    preview.onclick = () => play(item)
    if (item.cover) {
      const image = document.createElement('img')
      image.src = item.cover
      image.alt = ''
      image.onerror = () => image.remove()
      preview.append(image)
    }
    const copy = document.createElement('span')
    copy.innerHTML = '<small>@omerdarbaz</small><strong aria-live="polite"></strong><span class="play">Videoyu izle</span>'
    if (automatic) copy.querySelector('strong').removeAttribute('aria-live')
    copy.querySelector('strong').textContent = item.title || item.platform
    preview.append(copy)
    panel.replaceChildren(bar, preview)
    panel.hidden = false
    if (keepFocus) toggle.focus({preventScroll:true})
    schedule()
  }

  let loading, pendingVideos, lastCheck = 0
  function show() {
    active = true
    if (videos) next()
    refresh()
  }
  async function refresh() {
    if (loading || !active || document.hidden ||
        (videos && Date.now() - lastCheck < 15 * 60 * 1000)) return
    lastCheck = Date.now()
    loading = true
    try {
      const response = await fetch('data/videos.json',{cache:'no-cache'})
      if (!response.ok) return
      const rows = await response.json()
      const items = rows.map(row => {
        const item = parse(row?.url || row)
        if (item && row?.title) item.title = row.title
        if (item && /^covers\/[\w-]+\.jpg$/.test(row?.cover)) item.cover = row.cover
        return item
      }).filter(Boolean)
      if (!items.length) return
      const updated = [...new Map(items.map(v => [v.href,v])).values()]
      if (!videos) {
        videos = updated
        next()
      } else {
        // Swap only on the next forward transition, never during playback.
        pendingVideos = updated
      }
    } catch { /* Search remains usable when the video feed is offline. */ }
    finally { loading = false }
  }

  setInterval(refresh, 15 * 60 * 1000)
  document.addEventListener('visibilitychange', refresh)

  function hide() {
    if (player.open) player.close()
    clearTimeout(timer)
    hovering = false
    active = false
    panel.replaceChildren()
    panel.hidden = true
  }
  window.addEventListener('pageshow', event => {
    if (event.persisted && active) show()
  })
  return {show,hide}
})()
