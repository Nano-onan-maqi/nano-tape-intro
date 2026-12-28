// The preview page only ever loads the selected movie. Keep its fragment shareable.
;(() => {
  "use strict"
  const $ = (id) => document.getElementById(id)
  const film = $("screen")
  const quality = $("quality")
  const clips = [...document.querySelectorAll(".playlist a")]
  const reduced = matchMedia("(prefers-reduced-motion: reduce)")
  const movie = () => clips.find((a) => a.hash === location.hash) || clips[0]
  const high = (clip) => clip.dataset.hd
  const hasSound = () => current.dataset.audio === "yes"
  let preferred = navigator.connection?.saveData ? "720" : "1080"
  let current = movie()
  let revision = 0
  let messageTimer

  function notify(text) {
    clearTimeout(messageTimer)
    $("notice").textContent = text
    if (text) messageTimer = setTimeout(() => ($("notice").textContent = ""), 3600)
  }
  function updateAudio() {
    const muted = film.muted || film.volume === 0
    const audibleReplay = hasSound() && muted
    $("hear")
      .querySelector("use")
      .setAttribute("href", audibleReplay ? "#speaker" : "#again")
    $("hear").querySelector("span").textContent = audibleReplay ? "有声重播" : "重新播放"
    film.loop = !reduced.matches && (muted || !hasSound())
  }
  function play() {
    const request = revision
    film.play().catch((error) => {
      if (request !== revision || error.name === "AbortError" || film.error) return
      notify("点画面下方的播放键开始观看")
    })
  }
  function replay() {
    film.currentTime = 0
    play()
  }
  function load(resume, at = 0) {
    const request = ++revision
    const hd = quality.value === "1080" && high(current)
    const url = hd || current.dataset.src
    $("unavailable").hidden = true
    $("direct").href = current.dataset.src
    $("hear").disabled = false
    film.onerror = () => {
      if (request !== revision || !film.error) return
      if (hd) {
        quality.value = "720"
        notify("高清暂时不可用，已切换至 720p")
        load(resume, film.currentTime || at)
      } else {
        $("unavailable").hidden = false
        $("hear").disabled = true
      }
    }
    film.onloadedmetadata = () => {
      if (request === revision && at > 0)
        film.currentTime = Math.min(at, Math.max(0, film.duration - 0.04))
    }
    film.src = url
    if (resume) play()
  }
  function select(clip, resume) {
    current = clip
    const label = clip.querySelector("b").textContent
    for (const item of clips) {
      if (item === clip) item.setAttribute("aria-current", "true")
      else item.removeAttribute("aria-current")
    }
    document.title = label + " · Nano Motion 视频预览"
    $("clip-title").textContent = label
    $("description").textContent = clip.dataset.caption
    $("edit").href = "index.html#" + clip.dataset.editor
    $("edit").textContent = clip.dataset.editor === "tape" ? "换字试排" : "录制轨迹"
    $("get-movie").href = high(clip) || clip.dataset.src
    $("get-movie").querySelector("span").textContent = high(clip) ? "下载 1080p" : "下载 MP4"
    $("address").hidden = true
    quality.hidden = !high(clip)
    quality.value = high(clip) ? preferred : "720"
    film.setAttribute("aria-label", label)
    film.poster = clip.querySelector("img").src
    notify("")
    updateAudio()
    load(resume)
  }
  function follow(clip) {
    if (current === clip && !film.error) replay()
    else select(clip, true)
    const box = film.getBoundingClientRect()
    if (box.top < 0 || box.bottom > innerHeight) film.scrollIntoView({ block: "start" })
  }
  for (const clip of clips) {
    clip.addEventListener("click", (event) => {
      if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey || event.button !== 0) return
      event.preventDefault()
      if (location.hash !== clip.hash) history.pushState(null, "", clip.hash)
      follow(clip)
    })
  }
  window.addEventListener("hashchange", () => follow(movie()))
  film.addEventListener("volumechange", updateAudio)
  reduced.addEventListener?.("change", updateAudio)
  quality.addEventListener("change", () => {
    preferred = quality.value
    load(!film.paused, film.currentTime)
  })
  $("hear").addEventListener("click", () => {
    if (hasSound()) {
      film.muted = false
      if (film.volume === 0) film.volume = 1
    }
    replay()
  })
  $("retry").addEventListener("click", () => load(true))
  $("copy-url").addEventListener("click", async () => {
    const link =
      location.protocol === "file:"
        ? "https://nano-onan-maqi.github.io/nano-tape-intro/watch.html" + current.hash
        : location.origin + location.pathname + current.hash
    try {
      await navigator.clipboard.writeText(link)
      notify("已复制视频链接")
    } catch {
      $("address").hidden = false
      $("address").value = link
      $("address").select()
      notify("请复制下方链接")
    }
  })
  select(current, !reduced.matches)
})()
