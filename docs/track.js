// All screenshots and normalized hotspot coordinates stay in this tab.
window.createTrackPad = function (showPad, changed, notify) {
  "use strict"
  const $ = (id) => document.getElementById(id)
  const pad = $("pad"),
    ctx = pad.getContext("2d"),
    btn = $("record-track"),
    time = $("elapsed")
  const save = $("save-track"),
    replay = $("replay-track"),
    clear = $("clear-track"),
    choose = $("choose-bg")
  const input = $("backdrop"),
    size = $("size")
  const sprites = new Image(),
    desk = new Image()
  const initial = { x: 0.201, y: 0.493, shape: "point", press: 0, angle: 10 }
  let current = { ...initial },
    photo = desk,
    keys = [],
    duration = 0
  let state = "idle",
    start = null,
    request = null,
    last = null,
    playing = 0,
    active = false
  let down = false,
    pass = 0,
    hover = null,
    landed = 0
  function stamp(p, turn = p.shape === "arrow" ? 0 : 16) {
    const w = pad.width,
      h = pad.height
    if (!photo.naturalWidth || !sprites.naturalWidth) return
    ctx.clearRect(0, 0, w, h)
    ctx.drawImage(photo, 0, 0, w, h)
    if (p.opacity === 0) return
    const side = ((166 * Math.min(w, h)) / 720) * Number(size.value) * (1 - 0.119 * p.press)
    ctx.save()
    ctx.translate(w * p.x, h * p.y)
    ctx.rotate(((p.angle || 0) * Math.PI) / 180)
    ctx.scale(1 + 0.036 * p.press, 1 - 0.037 * p.press)
    ctx.shadowColor = "rgba(18,18,35,.37)"
    ctx.shadowBlur = side * (0.06 - 0.035 * p.press)
    ctx.shadowOffsetY = side * (0.08 - 0.055 * p.press)
    ctx.drawImage(
      sprites,
      (turn % 5) * 240,
      Math.floor(turn / 5) * 240,
      240,
      240,
      (-side * 160) / 416,
      (-side * 52) / 416,
      side,
      side,
    )
    ctx.restore()
  }
  function fit() {
    if (!photo.naturalWidth) return
    const aspect = photo.naturalWidth / photo.naturalHeight
    const k = Math.min(1600 / photo.naturalWidth, 1080 / photo.naturalHeight, 2)
    pad.width = Math.max(1, Math.round(photo.naturalWidth * k))
    pad.height = Math.max(1, Math.round(photo.naturalHeight * k))
    pad.style.width = 100 * Math.min(1, (aspect * 9) / 16) + "%"
    pad.style.height = 100 * Math.min(1, 16 / 9 / aspect) + "%"
    stamp(current)
  }
  sprites.onload = desk.onload = fit
  sprites.src = "media/turn.webp"
  desk.src = "media/desk.webp"
  function update() {
    const recording = state === "record",
      watching = state === "play"
    btn.querySelector("span").textContent = recording ? "结束录制" : "录制轨迹"
    $("rec-indicator").hidden = !recording
    $("rec-indicator").textContent = start === null ? "在画面内移动或点按" : "● REC"
    save.disabled = clear.disabled = replay.disabled = recording || !keys.length
    replay.querySelector("span").textContent = watching ? "停止" : "回放"
    btn.disabled = watching
    choose.disabled = recording
    size.disabled = recording
    changed()
  }
  const round = (t) => Math.round(t * 100000) / 100000
  const clamp = (x) => Math.min(1, Math.max(0, x))
  function elapsed() {
    return start === null ? 0 : (performance.now() - start) / 1000
  }
  function show(t) {
    time.textContent = t.toFixed(2) + " s"
  }
  function append(now, p, force = false) {
    const prev = keys[keys.length - 1]
    if (prev && !force && now - prev.t < 0.014) return
    let t = prev ? Math.max(round(now), round(prev.t + 0.0001)) : 0
    if (p.press && !prev?.press) landed = t
    // A tap shorter than one output frame must remain visible at 24–60 fps.
    if (prev?.press && !p.press) {
      const release = Math.max(landed + 0.055, t - 0.04)
      if (release > prev.t + 0.0002) keys.push({ ...prev, t: round(release) })
      t = round(Math.max(t, release + 0.04))
    } else if (prev && t - prev.t > 0.08) {
      keys.push({ ...prev, t: round(t - Math.min(0.055, (t - prev.t) / 2)) })
    }
    const k = {
      t,
      x: round(p.x),
      y: round(p.y),
      press: p.press,
      shape: p.shape,
      angle: p.angle,
      ease: "linear",
    }
    keys.push(k)
  }
  function finalize() {
    cancelAnimationFrame(request)
    clearTimeout(hover)
    if (state === "record" && keys.length) {
      const t = Math.max(elapsed(), keys[keys.length - 1].t)
      append(t, { ...current, press: 0 }, true)
      duration = round(keys[keys.length - 1].t + 0.15)
    }
    state = "idle"
    start = null
    down = false
    current = { ...current, press: 0 }
    show(duration)
    update()
    stamp(current)
  }
  function animate() {
    if (state === "record") {
      show(elapsed())
      if (elapsed() >= 60) {
        finalize()
        notify("已保存 60 秒轨迹，请导出 JSON。")
        return
      }
    } else if (state === "play") {
      const t = (performance.now() - playing) / 1000
      if (t >= duration) {
        current = { ...keys.at(-1) }
        finalize()
        return
      }
      let a = keys[last],
        b = keys[last + 1]
      while (b && t >= b.t) {
        a = b
        last++
        b = keys[last + 1]
      }
      const p = { ...a }
      if (b) {
        const u = clamp((t - a.t) / (b.t - a.t))
        for (const k of ["x", "y", "angle", "press"]) p[k] = a[k] + (b[k] - a[k]) * u
      }
      let index = a.shape === "point" ? 16 : 0
      for (let i = last + 1; i < keys.length && keys[i].t <= t + 0.16; i++) {
        if (keys[i].shape === a.shape) continue
        let prev = last
        while (prev > 0 && keys[prev - 1].shape === a.shape && keys[prev].t > keys[i].t - 0.16) prev--
        const t0 = Math.max(keys[prev].t, keys[i].t - 0.16)
        const x = clamp((t - t0) / (keys[i].t - t0))
        const k = x * x * (3 - 2 * x)
        index = Math.round(16 * (index ? 1 - k : k))
        break
      }
      stamp(p, index)
      show(t)
    } else return
    request = requestAnimationFrame(animate)
  }
  function capture(p, force = false) {
    if (!active || state === "play") return
    current = p
    stamp(current)
    if (state === "record") {
      if (start === null) {
        start = performance.now()
        $("rec-indicator").textContent = "● REC"
      }
      append(elapsed(), p, force)
    }
  }
  function move(e, kind) {
    if (!active || state === "play" || !e.isPrimary) return
    if (e.type === "pointerdown" && e.button !== 0) return
    e.preventDefault()
    clearTimeout(hover)
    const r = pad.getBoundingClientRect()
    if (kind === "down") {
      down = true
      pad.setPointerCapture(e.pointerId)
    }
    if (kind === "up") down = false
    const x = clamp((e.clientX - r.left) / r.width),
      y = clamp((e.clientY - r.top) / r.height)
    const point = kind === "up" || down
    if (kind === "down" && state === "record" && start === null) {
      capture({ x, y, angle: 8, shape: "point", press: 0 }, true)
    }
    capture(
      { x, y, angle: point ? 8 : -20, shape: point ? "point" : "arrow", press: down ? 1 : 0 },
      kind !== "move",
    )
    if (kind === "up") {
      hover = setTimeout(() => {
        if (!down && state !== "play" && active)
          capture({ x, y, angle: -20, shape: "arrow", press: 0 }, true)
      }, 210)
    }
  }
  for (const [name, k] of [
    ["pointerdown", "down"],
    ["pointerup", "up"],
    ["pointermove", "move"],
    ["pointercancel", "up"],
  ])
    pad.addEventListener(name, (e) => move(e, k))
  btn.onclick = () => {
    if (state === "record") {
      finalize()
      if (!keys.length) notify("没有录到动作。录制时在图上移动或点按。")
      return
    }
    if (state === "play") return
    clearTimeout(hover)
    keys = []
    duration = 0
    start = null
    state = "record"
    update()
    animate()
  }
  replay.onclick = () => {
    if (state === "play") {
      finalize()
      return
    }
    if (!keys.length || state === "record") return
    clearTimeout(hover)
    state = "play"
    last = 0
    playing = performance.now()
    update()
    animate()
  }
  clear.onclick = () => {
    finalize()
    keys = []
    duration = 0
    show(0)
    update()
  }
  function settings() {
    if (!keys.length || state === "record") return null
    return {
      fps: 60,
      duration,
      size: Number(size.value),
      follow: 0,
      shadow: 1,
      turn: 0.16,
      squeeze: 0.8,
      safe: false,
      keys,
    }
  }
  function scale() {
    $("size-value").textContent = (+size.value).toFixed(2) + " ×"
    size.style.setProperty("--at", (100 * (size.value - size.min)) / (size.max - size.min) + "%")
    stamp(current)
  }
  size.oninput = () => {
    if (!active) showPad()
    scale()
    changed()
  }
  choose.onclick = () => {
    input.value = ""
    input.click()
  }
  input.onchange = async () => {
    const f = input.files[0]
    if (!f) return
    if (!["image/png", "image/jpeg", "image/webp"].includes(f.type)) {
      notify("支持 PNG、JPEG 和 WebP 截图")
      return
    }
    const turn = ++pass,
      local = URL.createObjectURL(f)
    try {
      const img = new Image()
      img.src = local
      await img.decode()
      if (turn !== pass) return
      if (!img.naturalWidth || !img.naturalHeight) throw new Error("Image has no pixels")
      photo = img
      choose.textContent = f.name
      showPad()
      fit()
      notify("仅在本机显示，请点「录制轨迹」开始。")
    } catch {
      notify("读图失败，请换用 PNG 或 JPEG 截图。")
    } finally {
      URL.revokeObjectURL(local)
    }
  }
  $("reset-pad").onclick = () => {
    ++pass
    clear.onclick()
    photo = desk
    choose.textContent = "＋ 选择本地截图"
    size.value = "1.3"
    current = { ...initial }
    scale()
    fit()
    changed()
  }
  scale()
  return {
    enter() {
      active = true
      fit()
      update()
    },
    leave() {
      active = false
      if (state !== "idle") finalize()
      clearTimeout(hover)
    },
    settings,
    get recording() {
      return state === "record"
    },
  }
}
