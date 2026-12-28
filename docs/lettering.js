// Live type proof. The lower half of proof.mp4 is the synchronous foreground matte.
// Rendered examples use the Python compositor. This fast version uses canvas glyphs.
;(() => {
  "use strict"
  const W = 960,
    H = 540
  function surface(w = W, h = H) {
    const c = document.createElement("canvas")
    c.width = Math.max(1, Math.ceil(w))
    c.height = Math.max(1, Math.ceil(h))
    return c.getContext("2d")
  }
  const type = surface(),
    protectedPart = surface(),
    brush = surface()
  const ink = new Image()
  ink.src = "media/ink.webp"
  const names = ["before", "after", "title"]
  const sizes = [
    [748, 181, -0.026],
    [547, 197, 0.02],
    [858, 162, -0.033],
  ]
  const math = Math,
    clamp = (x) => math.max(0, math.min(1, x))
  const smooth = (x, a, b) => {
    const u = clamp((x - a) / (b - a))
    return u * u * (3 - 2 * u)
  }
  const bell = (x, m, s) => math.exp(-(((x - m) / s) ** 2))
  function bounce(t, start, length = 15.41, damp = 5.42, cycles = 2.64) {
    const k = clamp((t - start) / length),
      angle = math.PI * cycles
    return (
      1 -
      math.exp(-k * damp) *
        (math.cos(k * angle) + (damp * math.sin(k * angle)) / angle) *
        (1 - smooth(k, 0.71, 1))
    )
  }
  function lines(text, role) {
    const word = window.tapeWords[names[role]]
    if (ink.naturalWidth && Object.prototype.hasOwnProperty.call(word, text)) {
      return word[text].glyphs.map(([x, y, w, h, u, v, sw, sh]) => ({
        x,
        y,
        w,
        h,
        src: ink,
        u,
        v,
        sw,
        sh,
      }))
    }
    const [maxW, maxH, spacing] = sizes[role]
    const font = '900 220px "Arial Black","Avenir Next","PingFang SC","Microsoft YaHei",sans-serif'
    brush.font = font
    const boxes = []
    let advance = 0
    for (const ch of Array.from(text)) {
      const m = brush.measureText(ch)
      const w = m.actualBoundingBoxRight + m.actualBoundingBoxLeft
      const h = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent
      if (ch.trim() && w > 0 && h > 0) {
        const g = surface(w + 4, h + 4)
        g.font = font
        g.fillStyle = "white"
        g.fillText(ch, 2 + m.actualBoundingBoxLeft, 2 + m.actualBoundingBoxAscent)
        boxes.push({
          x: advance - m.actualBoundingBoxLeft,
          y: -m.actualBoundingBoxAscent,
          w,
          h,
          src: g.canvas,
          u: 2,
          v: 2,
          sw: w,
          sh: h,
        })
      }
      advance += m.width + 220 * spacing
    }
    if (!boxes.length) return []
    const left = math.min(...boxes.map((g) => g.x)),
      right = math.max(...boxes.map((g) => g.x + g.w))
    const top = math.min(...boxes.map((g) => g.y)),
      bottom = math.max(...boxes.map((g) => g.y + g.h))
    const stretch = role === 1 ? 1.3 : 1
    const sy = math.min(maxW / (right - left) / stretch, maxH / (bottom - top))
    const sx =
      role === 1 && boxes.length === 2 ? math.min(maxW / (right - left), sy * 1.36) : sy * stretch
    return boxes.map((g) => ({
      ...g,
      x: (g.x + (g.w - left - right) / 2) * sx,
      y: ((top + bottom - g.h) / 2 - g.y) * sy,
      w: g.w * sx,
      h: g.h * sy,
    }))
  }
  const cache = {}
  function word(text, role) {
    if (cache[role]?.key !== text) cache[role] = { key: text, parts: lines(text, role) }
    return cache[role].parts
  }
  function point(m, x, y, z) {
    const apply = (row) => row[0] * x + row[1] * y + row[2] * z + row[3]
    const d = 2 * apply(m[2])
    return [apply(m[0]) / d, apply(m[1]) / d]
  }
  function draw(v, ctx, i, values) {
    if (v.readyState < 2 || !v.videoWidth) return
    const h = v.videoHeight / 2
    const backdrop = (p) => p.drawImage(v, 0, 0, v.videoWidth, h, 0, 0, W, H)
    backdrop(ctx)
    const info = window.tapeMotion[i]
    if (!info || (i >= 130 && i < 143) || i >= 183) return
    const target = info.plane,
      t = info.t,
      split = info.split
    function letter(role) {
      if ((role === 0 && split > 412) || (role === 1 && split < -406)) return
      type.clearRect(0, 0, W, H)
      const chars = word(values[role].trim(), role)
      const glyphs = []
      chars.forEach((g, j) => {
        let { x, y, w, h: hh } = g
        let z = 6.22,
          shear = 0,
          rx = 0
        const phase = j / math.max(1, chars.length - 1)
        if (role === 0) {
          const pulse = bell(t, 32.6 + j * 0.67, 2.36)
          y -= 3.1 * pulse
          hh *= 1 - 0.045 * pulse
        } else if (role === 1) {
          const rise = bounce(t, 42 + 5 * phase, 16, 4.2, 2.89)
          z = 10.6
          shear = 0.167
          y += 7.8 * (rise - 1)
          hh *= 0.91 + 0.09 * rise
        } else {
          const start = 88.62 + 2.464 * phase,
            e = bounce(t, start),
            spring = math.min(1, e * 1.7)
          if (e < 0.002) return
          x *= 0.47 + 0.53 * e
          y += -106 + 386 * e + 122 * smooth(t, 105, 118)
          z = 43.4 + 17 * e
          w *= (1 - 0.22 * bell(t, start + 4.28, 3.52)) * spring
          hh *= (1 + 0.19 * bell(t, start + 3.83, 2.66) - 0.071 * bell(t, start + 10, 2.01)) * spring
          rx = (72 * (e - 1) * math.PI) / 180
        }
        const cs = math.cos(rx),
          sn = math.sin(rx)
        glyphs.push((depth, dx, dy) => {
          const p = (a, b) =>
            point(
              target,
              x + w * a + shear * hh * b,
              y + hh * b * cs - sn * depth,
              z + hh * b * sn + cs * depth,
            )
          const [a, b] = p(-0.5, 0.5),
            [c, d] = p(0.5, 0.5),
            [e, f] = p(-0.5, -0.5)
          type.setTransform(c - a, d - b, e - a, f - b, a + dx, b + dy)
          type.drawImage(g.src, g.u, g.v, g.sw, g.sh, 0, 0, 1, 1)
        })
      })
      const paint = (from, to, step, color, dx = 0, dy = 0) => {
        for (let z = from; z <= to; z += step) for (const put of glyphs) put(z, dx, dy)
        type.resetTransform()
        type.globalCompositeOperation = "source-in"
        type.fillStyle = color
        type.fillRect(0, 0, W, H)
        type.globalCompositeOperation = "source-over"
        ctx.drawImage(type.canvas, 0, 0)
        type.clearRect(0, 0, W, H)
      }
      ctx.save()
      if (role < 2) {
        if (split > -405 && split < 406) {
          const far = role === 0 ? 1200 : -1200
          ctx.beginPath()
          for (const [x, y] of [
            [split, 950],
            [split, -950],
            [far, -950],
            [far, 950],
          ])
            ctx.lineTo(...point(target, x, y, 0))
          ctx.closePath()
          ctx.clip()
        }
        ctx.shadowColor = "rgba(10,8,22,.38)"
        ctx.shadowBlur = 4
        ctx.shadowOffsetY = 4
        ctx.shadowOffsetX = -2
        if (role === 1) paint(-5.4, -5.4, 1, "#f4f9da", 3.1, 3.4)
        paint(-5.4, -0.4, 2, "#201921")
        ctx.shadowColor = "transparent"
        paint(0, 0, 1, role === 0 ? "#070409" : "#061016")
      } else {
        const blur = 0.3 + math.min(4, 0.26 * math.max(0, t - 102)) + 0.69 * bell(t, 92, 2.49)
        if (blur > 0.68 && "filter" in ctx) ctx.filter = "blur(" + blur + "px)"
        paint(-88, -43, 5, "#716fb7")
        paint(-43, -1, 5, "#bcbdda")
        paint(0, 0, 1, "#efeffa")
      }
      ctx.restore()
    }
    if (i < 130) {
      letter(0)
      letter(1)
    } else letter(2)
    // Multiply each path by its own matte, then add in premultiplied space.
    const mask = (p) => p.drawImage(v, 0, h, v.videoWidth, h, 0, 0, W, H)
    ctx.globalCompositeOperation = "multiply"
    mask(ctx)
    const p = protectedPart
    p.fillStyle = "white"
    p.fillRect(0, 0, W, H)
    p.globalCompositeOperation = "difference"
    mask(p)
    p.globalCompositeOperation = "multiply"
    backdrop(p)
    p.globalCompositeOperation = "source-over"
    ctx.globalCompositeOperation = "lighter"
    ctx.drawImage(p.canvas, 0, 0)
    ctx.globalCompositeOperation = "source-over"
  }
  ink.onload = () => {
    for (const key in cache) delete cache[key]
    window.dispatchEvent(new Event("inkready"))
  }
  window.drawTypeProof = draw
})()
