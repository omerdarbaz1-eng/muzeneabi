// Only canonical platform embeds may be loaded, never arbitrary HTML from JSON.
window.homeVideos = (() => {
  const panel = document.getElementById('home-videos')
  const storageKey = 'muzeneabi:last-video'
  let videos, active = false, last = ''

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

  function next() {
    if (!active || !videos?.length) return
    try { last = localStorage.getItem(storageKey) || last } catch {}
    const index = videos.findIndex(v => v.href === last)
    const item = videos[index < 0 ? Math.floor(Math.random()*videos.length) : (index+1)%videos.length]
    last = item.href
    try { localStorage.setItem(storageKey, last) } catch {}
    const frame = document.createElement('iframe')
    frame.title = 'Müze ne abi? · '+item.platform
    frame.referrerPolicy = 'strict-origin-when-cross-origin'
    frame.allow = 'fullscreen; picture-in-picture; encrypted-media'
    frame.allowFullscreen = true
    frame.src = item.src
    frame.className = item.platform.toLowerCase()
    const footer = document.createElement('div')
    const open = document.createElement('a')
    open.href = item.href
    open.target = '_blank'
    open.rel = 'noopener noreferrer'
    open.textContent = item.platform === 'Instagram' ? 'Instagram’da aç' : 'YouTube’da aç'
    footer.append(open)
    if (videos.length > 1) {
      const button = document.createElement('button')
      button.type = 'button'
      button.textContent = 'Sonraki video →'
      button.onclick = next
      footer.append(button)
    }
    panel.replaceChildren(frame, footer)
    panel.hidden = false
  }

  let loading
  async function show() {
    active = true
    if (videos) return next()
    if (loading) return
    loading = true
    try {
      const response = await fetch('data/videos.json',{cache:'no-cache'})
      if (!response.ok) return
      const rows = await response.json()
      const items = rows.map(parse).filter(Boolean)
      videos = [...new Map(items.map(v => [v.href,v])).values()]
      next()
    } catch { /* Search remains usable when the video feed is offline. */ }
    finally { loading = false }
  }

  function hide() {
    active = false
    panel.replaceChildren()
    panel.hidden = true
  }
  window.addEventListener('pageshow', event => {
    if (event.persisted && active) show()
  })
  return {show,hide}
})()
