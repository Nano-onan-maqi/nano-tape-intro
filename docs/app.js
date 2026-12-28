;(() => {
  "use strict"
  const $ = (id) => document.getElementById(id)
  const all = (q) => Array.from(document.querySelectorAll(q))
  const repo = "https://github.com/Nano-onan-maqi/nano-tape-intro"
  const downloads = repo + "/releases/latest/download/"
  const player = $("player"),
    video = $("film"),
    progress = $("progress"),
    play = $("start")
  const surface = $("surface"),
    paper = $("paper"),
    ctx = paper.getContext("2d", { alpha: false })
  const size = $("size"),
    format = $("format"),
    trackButton = $("use-track")
  const roles = ["before", "after", "title"],
    fields = ["before", "after", "title-input"].map($)
  const defaults = ["replay", "回放", "Nano Play"]
  const labels = ["起始词", "框选后", "弹出片名"]
  const tape = {
    id: "nano-tape-intro",
    title: "录像带片头",
    text: "像素手框选变字，拉环滑脱后再次发力。带盒翻转、片名弹出，画面从放映窗推入你的正片。",
    badge: "N° 01  /  VIDEO INTRO",
    button: "下载片头 Skill",
  }
  const pixel = {
    id: "nano-pixel-cursor",
    title: "像素指针",
    text: "箭头绕同一个触点翻成像素手。点按时指尖下压，拖动结束后松开回弹。可叠加到录屏，也能单独导出透明层。",
    badge: "N° 02  /  PIXEL CURSOR",
    button: "下载指针 Skill",
  }
  const clips = {
    tape: {
      n: 372,
      fps: 30,
      frames: [0, 49, 80, 155, 204, 250],
      names: ["起笔", "框选", "回弹", "片名", "入机", "放映"],
      tip: "轻弹版 · 点关键帧听框选和回弹。第 236 帧接入指针演示，第 274 帧铺满画面。",
      sound: true,
    },
    original: {
      n: 236,
      fps: 30,
      frames: [0, 49, 80, 155, 204, 230],
      names: ["起笔", "框选", "回弹", "片名", "入机", "点亮"],
      tip: "《HappyWan》原版机械段 · 7.87 秒。静音，止于正片开始前一帧。",
    },
    pixel: {
      n: 272,
      fps: 60,
      frames: [0, 49, 67, 126, 174, 215],
      names: ["箭头", "翻转", "按下", "握住", "拖动", "松开"],
      tip: "轻弹版 · 播放键按下时轻扣，滑块加速时触点声变密。点击关键帧定位动作。",
      sound: true,
    },
    layers: {
      n: 491,
      fps: 30,
      frames: [52, 154, 330, 470],
      starts: [0, 81, 207, 441],
      names: ["框选", "拉环", "选片", "推带"],
      tip: "四条透明 MOV 依次叠在棋盘格上展示。下载的 ProRes 4444 素材保留透明通道，不含底图。",
    },
  }
  clips.proof = {
    ...clips.tape,
    tip: "实时试排使用示例正片。自定义字体和立体边缘以本机渲染为准。导出配置后交给 Skill 即可换入自己的视频。",
  }
  const views = ["demo", "original", "proof", "track", "layers"]
  let skill = "",
    mode = "",
    active = null,
    src = "",
    desired = 0,
    frameId = null,
    handle = null,
    notice = 0,
    loadId = 0
  const values = () => fields.map((field, i) => field.value.trim() || defaults[i])
  const textConfig = () => Object.fromEntries(roles.map((name, i) => [name, values()[i]]))
  function valid() {
    const i = fields.findIndex(
      (input) => !input.value.trim() || /[\u0000-\u001F\u007F\u200B-\u200F\uFEFF]/.test(input.value),
    )
    if (i < 0) return true
    fields[i].focus()
    toast("请填写可见的" + labels[i] + "，仅支持一行。")
    return false
  }
  function icon(el, id) {
    el.querySelector("use").setAttribute("href", "#" + id)
  }
  function aria(el, title) {
    el.setAttribute("aria-label", title)
    el.title = title
  }
  function toast(text) {
    const bar = $("toast")
    clearTimeout(notice)
    bar.textContent = text
    bar.classList.add("open")
    notice = setTimeout(() => bar.classList.remove("open"), 3000)
  }
  function save(data, file) {
    if (!data) return
    const blob = new Blob([JSON.stringify(data, null, 2) + "\n"], { type: "application/json" })
    const url = URL.createObjectURL(blob),
      a = document.createElement("a")
    a.href = url
    a.download = file
    document.body.append(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 2000)
    toast("已生成 " + file)
  }
  async function copy(node) {
    try {
      if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(node.textContent)
      else {
        const area = document.createElement("textarea")
        area.value = node.textContent
        document.body.append(area)
        area.select()
        const ok = document.execCommand("copy")
        area.remove()
        if (!ok) throw new Error("no clipboard")
      }
      toast("已复制")
    } catch {
      const s = getSelection(),
        range = document.createRange()
      range.selectNodeContents(node)
      s.removeAllRanges()
      s.addRange(range)
      toast("内容已选中，请手动复制。")
    }
  }
  const shell = (s) => "'" + s.replaceAll("'", "'\\''") + "'"
  function updateUse() {
    let prompt,
      cmd = "uv run --script scripts/render.py "
    if (skill === "tape") {
      const [a, b, c] = values()
      prompt =
        "用 $nano-tape-intro 做录像带片头。纸上先写「" +
        a +
        "」，框选后变为「" +
        b +
        "」，带盒后面弹出「" +
        c +
        "」。从放映窗接入我附的视频，保留正片全长和声音，导出 1080p。"
      cmd +=
        "-i 正片.mp4 --before " +
        shell(a) +
        " --after " +
        shell(b) +
        " --title " +
        shell(c) +
        " --full -o 含片头全片.mp4"
    } else {
      const loaded = recorder.settings()
      prompt = loaded
        ? "用 $nano-pixel-cursor 读取我的 nano-track.json，把像素手按轨迹叠到附件里的画面。保留录屏的原速和声音，另交一条同尺寸透明 MOV。"
        : "用 $nano-pixel-cursor 给这段录屏加立体像素指针。先移动箭头，在按钮上翻成食指，按下再松开。大小设为 " +
          Number(size.value).toFixed(2) +
          " 倍，保留原声，另交一条透明 MOV。"
      cmd += loaded
        ? "-i 录屏.mp4 -t nano-track.json -o 合成.mp4"
        : "--alpha 1920x1080 --fps 30 -t assets/select.json --size " + size.value + " -o 框选.mov"
    }
    $("prompt").textContent = prompt
    $("cmd").textContent = cmd
  }
  $("copy-prompt").onclick = () => copy($("prompt"))
  $("copy-cmd").onclick = () => copy($("cmd"))
  function clock(t) {
    const n = Math.max(0, Math.round(t * 100))
    const two = (i) => String(i).padStart(2, "0")
    return two(Math.floor(n / 6000)) + ":" + two(Math.floor(n / 100) % 60) + "." + two(n % 100)
  }
  function ui() {
    const playing = !video.paused && !video.ended
    icon(play, playing ? "pause" : "play")
    aria(play, playing ? "暂停" : "播放")
    $("bigplay").hidden =
      playing ||
      mode === "track" ||
      video.error !== null ||
      (!video.ended && video.currentTime > 0.01) ||
      src === "proof"
    $("audio").disabled = !active?.sound
    const muted = video.muted || !active?.sound
    aria($("audio"), !active?.sound ? "本段无声音" : muted ? "开启声音" : "静音")
    icon($("audio"), muted ? "mute" : "volume")
  }
  function render(t) {
    if (src === "proof" && video.readyState >= 2)
      window.drawTypeProof(video, ctx, Math.floor(t * 30 + 0.0005), values())
  }
  function progressAt(t) {
    if (!active) return
    const duration = active.n / active.fps
    t = Math.min(duration, Math.max(0, t))
    $("current").textContent = clock(t)
    progress.value = t
    progress.style.setProperty("--at", (t * 100) / duration + "%")
    progress.setAttribute("aria-valuetext", clock(t))
    const marks = active.starts || active.frames
    let i = 0
    for (let j = 0; j < marks.length; j++) if (marks[j] <= t * active.fps + 0.001) i = j
    for (const node of $("chapters").children) {
      const val = String(node.dataset.i === String(i))
      if (node.getAttribute("aria-pressed") !== val) node.setAttribute("aria-pressed", val)
    }
  }
  function stopLoop() {
    if (frameId != null) video.cancelVideoFrameCallback?.(frameId)
    if (handle != null) cancelAnimationFrame(handle)
    frameId = null
    handle = null
  }
  function loop() {
    stopLoop()
    if (video.paused || video.ended) return
    if (video.requestVideoFrameCallback) {
      frameId = video.requestVideoFrameCallback((_, metadata) => {
        render(metadata.mediaTime)
        progressAt(metadata.mediaTime)
        loop()
      })
    } else {
      handle = requestAnimationFrame(() => {
        render(video.currentTime)
        progressAt(video.currentTime)
        loop()
      })
    }
  }
  // Some local static servers do not support byte ranges. On the first
  // nonzero seek, use a Blob URL when the server exposes no seekable data.
  let localClip = null,
    pending = null
  async function bufferClip() {
    if (pending || localClip || !/^https?:/.test(video.src)) return
    const id = loadId,
      controller = new AbortController()
    pending = controller
    try {
      const res = await fetch(video.src, { signal: controller.signal })
      if (!res.ok) throw new Error("Cannot load preview")
      const file = await res.blob()
      if (id !== loadId) return
      const resume = !video.paused
      localClip = URL.createObjectURL(file)
      video.src = localClip
      video.preload = "auto"
      video.load()
      if (resume) start()
    } catch (err) {
      if (err.name !== "AbortError") toast("无法跳转到这一帧，请检查网络后重试。")
    } finally {
      if (id === loadId) pending = null
    }
  }
  function seek(t) {
    if (!active) return
    desired = Math.min(Math.max(0, t), (active.n - 0.05) / active.fps)
    if (video.readyState >= 1) {
      if (
        desired > 0 &&
        video.seekable.length &&
        video.seekable.end(0) === 0 &&
        /^https?:/.test(video.src)
      )
        bufferClip()
      else if (Math.abs(video.currentTime - desired) < 0.0001) {
        render(desired)
      } else video.currentTime = desired
    }
    progressAt(desired)
  }
  async function start() {
    if (mode === "track") return
    const id = loadId
    if (video.ended || video.currentTime >= video.duration - 0.001) seek(0)
    try {
      await video.play()
    } catch (err) {
      if (err.name === "AbortError" || loadId !== id) return
      toast("请点播放键重试，或下载视频观看。")
    }
  }
  const toggle = () => (video.paused ? start() : video.pause())
  function chapters() {
    const parent = $("chapters")
    parent.replaceChildren()
    if (!active) return
    for (const [i, f] of active.frames.entries()) {
      const b = document.createElement("button"),
        image = new Image()
      const sec = f / active.fps
      b.title = active.names[i] + " · F" + f + " · " + sec.toFixed(2) + " 秒"
      b.dataset.i = i
      image.alt = ""
      image.src = "media/" + (src === "proof" ? "tape" : src) + "-" + f + ".webp"
      const name = document.createElement("b"),
        time = document.createElement("span")
      name.textContent = active.names[i]
      time.textContent = sec.toFixed(2) + "s"
      b.append(image, name, time)
      b.onclick = () => {
        video.pause()
        seek(sec + 0.2 / active.fps)
        ui()
      }
      parent.append(b)
    }
  }
  function view(next, t = 0) {
    if (!views.includes(next)) return
    if (mode === next && mode !== "track") {
      video.pause()
      seek(t)
      ui()
      return
    }
    if (mode === next) return
    loadId++
    if (pending) {
      pending.abort()
      pending = null
    }
    if (localClip) {
      URL.revokeObjectURL(localClip)
      localClip = null
    }
    if (mode === "track") recorder.leave()
    video.pause()
    stopLoop()
    mode = next
    src = next === "demo" ? skill : next
    active = clips[src]
    const track = mode === "track",
      proof = mode === "proof"
    for (const b of all("[data-mode]")) b.setAttribute("aria-pressed", String(b.dataset.mode === mode))
    $("transport").hidden = track
    $("track-transport").hidden = !track
    $("pad").hidden = !track
    $("chapters").hidden = track
    video.hidden = track
    paper.hidden = !proof
    $("film-error").hidden = true
    surface.classList.toggle("tracking", track)
    surface.classList.toggle("is-proof", proof)
    desired = t
    chapters()
    if (track) {
      $("bigplay").hidden = true
      format.textContent = "JSON  ·  60 FPS"
      $("caption").textContent =
        "点「录制轨迹」后在画面内移动、点按或拖动，最长 60 秒。截图保留在本机，JSON 只包含动作参数。"
      recorder.enter()
      return
    }
    format.textContent =
      (active.n / active.fps).toFixed(2).replace(/0$/, "") + " S  ·  " + active.fps + " FPS"
    $("caption").textContent = active.tip
    $("total").textContent = clock(active.n / active.fps)
    progress.max = active.n / active.fps
    $("fallback").href = "media/" + (proof ? "tape" : src) + ".mp4"
    if (proof) {
      ctx.fillStyle = "#121219"
      ctx.fillRect(0, 0, paper.width, paper.height)
    }
    video.poster = proof ? "" : "media/" + src + "-poster.webp"
    video.preload = proof ? "auto" : "metadata"
    video.src = "media/" + src + ".mp4"
    video.load()
    ui()
    progressAt(t)
  }
  function focusViewer() {
    const b = surface.getBoundingClientRect()
    if (b.top < 0 || b.bottom > innerHeight)
      $("player").scrollIntoView({
        block: "center",
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
      })
  }
  const usePad = () => {
    view("track")
    focusViewer()
  }
  const recorder = window.createTrackPad(usePad, updateUse, toast)
  function switchSkill(next) {
    if (next === skill && mode === "demo") return
    const isTape = next === "tape"
    skill = next
    const data = isTape ? tape : pixel
    for (const a of all("[data-skill]")) {
      if (a.dataset.skill === next) a.setAttribute("aria-current", "page")
      else a.removeAttribute("aria-current")
    }
    for (const el of all("[data-for]")) el.hidden = el.dataset.for !== skill
    $("title").textContent = data.title
    $("intro").textContent = data.text
    $("issue").textContent = data.badge
    $("package").textContent = data.id
    $("watch-link").href = "watch.html#" + next
    $("download-skill").href = downloads + data.id + ".zip"
    $("download-skill").querySelector("span").textContent = data.button
    $("extra").href = isTape ? "watch.html#tape" : downloads + "nano-pixel-cursor-overlays.zip"
    $("extra").querySelector("span").textContent = isTape ? "播放 1080p" : "透明素材包"
    $("guide").href = repo + "/blob/main/skills/" + data.id + "/references/usage.md"
    if (mode === "demo") mode = ""
    view("demo")
    updateUse()
  }
  for (const btn of all("[data-mode]"))
    btn.onclick = () => view(btn.dataset.mode, btn.dataset.mode === "proof" ? 155.2 / 30 : 0)
  for (const a of all("[data-skill],.brand"))
    a.onclick = (e) => {
      if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return
      e.preventDefault()
      const dest = a.dataset.skill || "tape"
      if (location.hash !== "#" + dest) history.pushState(null, "", "#" + dest)
      switchSkill(dest)
      window.scrollTo(0, 0)
    }
  window.addEventListener("hashchange", () => {
    if (["#pixel", "#tape", ""].includes(location.hash))
      switchSkill(location.hash === "#pixel" ? "pixel" : "tape")
  })
  for (const [i, field] of fields.entries()) {
    const inspect = () => {
      view("proof", [0.2, 55.2, 155.2][i] / 30)
      render(video.currentTime)
      updateUse()
    }
    field.addEventListener("focus", inspect)
    field.addEventListener("input", inspect)
    field.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.isComposing) $("play-proof").click()
    })
  }
  $("save-type").onclick = () => {
    if (valid()) save(textConfig(), "nano-intro.json")
  }
  $("reset-type").onclick = () => {
    fields.forEach((field, i) => (field.value = defaults[i]))
    updateUse()
    view("demo")
  }
  $("play-proof").onclick = () => {
    if (!valid()) return
    view("proof")
    seek(0)
    start()
    focusViewer()
  }
  trackButton.onclick = usePad
  $("save-track").onclick = () => save(recorder.settings(), "nano-track.json")
  video.onloadedmetadata = () => {
    if (mode !== "track" && desired > 0) seek(desired)
  }
  video.onloadeddata = () => {
    render(video.currentTime)
    ui()
  }
  video.onseeked = () => {
    render(video.currentTime)
    progressAt(video.currentTime)
    ui()
  }
  video.onplay = () => {
    ui()
    loop()
  }
  video.onpause = () => {
    stopLoop()
    progressAt(video.currentTime)
    render(video.currentTime)
    ui()
  }
  video.onended = () => {
    ui()
    progressAt(video.duration)
  }
  video.onerror = () => {
    if (mode !== "track" && video.error) {
      $("film-error").hidden = false
      ui()
    }
  }
  video.onvolumechange = ui
  window.addEventListener("inkready", () => render(video.currentTime))
  $("audio").onclick = () => {
    video.muted = !video.muted
    ui()
  }
  progress.oninput = () => {
    video.pause()
    seek(Number(progress.value))
  }
  surface.onclick = (e) => {
    if (mode !== "track" && $("film-error").hidden && e.target !== $("fallback")) toggle()
  }
  play.onclick = toggle
  $("expand").onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen()
      else if (player.requestFullscreen) await player.requestFullscreen()
      else if (video.webkitEnterFullscreen && src !== "proof") video.webkitEnterFullscreen()
      else player.classList.toggle("expanded")
    } catch {
      player.classList.toggle("expanded")
    }
    aria(
      $("expand"),
      document.fullscreenElement || player.classList.contains("expanded") ? "退出全屏" : "全屏",
    )
  }
  document.addEventListener("fullscreenchange", () =>
    aria($("expand"), document.fullscreenElement ? "退出全屏" : "全屏"),
  )
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") player.classList.remove("expanded")
    if (
      mode === "track" ||
      e.target.closest("button, input, a, summary") ||
      e.altKey ||
      e.ctrlKey ||
      e.metaKey
    )
      return
    if (e.code === "Space" && surface.getBoundingClientRect().bottom > 0) {
      e.preventDefault()
      toggle()
    }
    if ((e.code === "ArrowRight" || e.code === "ArrowLeft") && active) {
      e.preventDefault()
      video.pause()
      seek(
        (Math.floor(video.currentTime * active.fps + 0.0001) +
          (e.code === "ArrowRight" ? 1 : -1) +
          0.1) /
          active.fps,
      )
    }
  })
  switchSkill(location.hash === "#pixel" ? "pixel" : "tape")
})()
