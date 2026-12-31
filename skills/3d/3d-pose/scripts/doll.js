// Runs inside the Karada Pose page. Evaluate this whole file there; it sets globalThis.doll and returns the number of poses.
// view = degrees around the figure: 0 its front, 90 its left side, 180 its back. tilt = degrees the camera is above it.
(async () => {
  const T = await import('three')
  const at = p => import(new URL(p, document.baseURI).href)
  const [{ light }, { support }, { stick }] = await Promise.all([at('model/skin.js'), at('model/ground.js'), at('stick.js')])
  const read = name => fetch('data/' + name).then(r => { if (!r.ok) throw Error(name); return r.json() })
  const page = globalThis.karadaPose, { poses } = await read('poses.json')
  const D = Math.PI / 180, V = T.Vector3, fig = () => page.figure
  const round = (x, n = 0) => Math.round(x * 10 ** n) / 10 ** n
  const row = id => { const r = poses.find(p => p.id === id); if (!r) throw Error('no pose ' + id); return r }

  const LANDMARKS = ['nose', ...['L', 'R'].flatMap(s => ['shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle'].map(n => n + s))]
  const BONE = { shoulder: 'upperarm01.', elbow: 'lowerarm01.', wrist: 'wrist.', hip: 'upperleg01.', knee: 'lowerleg01.', ankle: 'foot.' }
  const landmarks = f => { f.body.solve(f.pose); const b = f.body; return Object.fromEntries(LANDMARKS.map(n => [n, n === 'nose' ? b.carry('head', b.H[b.ix.head].clone().add(new V(0, .055, .135))) : b.at(BONE[n.slice(0, -1)] + n.at(-1))])) }

  const facing = (view, tilt) => new V().setFromSphericalCoords(1, (90 - tilt) * D, view * D)
  /** Camera in that direction, as near as the whole figure allows. From ui.js. */
  function camera(view, tilt, aspect) {
    const c = new T.PerspectiveCamera(30, aspect, .05, 60), dir = facing(view, tilt), pts = fig().points(2), v = new V()
    c.position.copy(dir); c.lookAt(0, 0, 0); c.updateMatrixWorld()
    const right = new V().setFromMatrixColumn(c.matrixWorld, 0), up = new V().setFromMatrixColumn(c.matrixWorld, 1), y = Math.tan(15 * D) * .88, x = y * aspect
    let l = -Infinity, r = l, a = l, b = l, near = l
    for (let i = 0; i < pts.length; i += 3) { v.fromArray(pts, i); const z = v.dot(dir), h = v.dot(right) / x, k = v.dot(up) / y; l = Math.max(l, z - h); r = Math.max(r, z + h); a = Math.max(a, z - k); b = Math.max(b, z + k); near = Math.max(near, z) }
    const far = Math.max((l + r) / 2, (a + b) / 2, near + .1), o = new V().addScaledVector(right, (r - l) * x / 2).addScaledVector(up, (b - a) * y / 2)
    c.position.copy(o).addScaledVector(dir, far); c.lookAt(o); c.updateMatrixWorld(); return c
  }

  const scene = new T.Scene(), sun = new T.DirectionalLight(0xfff7ec, 2.1), canvas = document.createElement('canvas')
  scene.add(new T.HemisphereLight(0xffffff, 0xa4a4a8, 1.6), sun, sun.target); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0004; sun.shadow.normalBias = .012
  Object.assign(sun.shadow.camera, { left: -1.8, right: 1.8, top: 2.2, bottom: -1.8, near: .5, far: 12 })
  const gl = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true })
  gl.shadowMap.enabled = true; gl.shadowMap.type = T.PCFSoftShadowMap

  /** The figure from one side, as a canvas. */
  async function draw({ view = 0, tilt = 8, width = 1536, height = 2048, white = false, bones = false } = {}) {
    const f = fig(), home = f.mesh.parent, skin = f.skin.visible, had = f.bones?.visible
    if (bones) await f.addBones(read)
    const c = camera(view, tilt, width / height)
    try {
      f.skin.visible = !bones; if (f.bones) f.bones.visible = bones
      scene.add(f.mesh); f.update(); light(sun, c, f.body.at('root'))
      gl.setSize(width, height, false); gl.setClearColor(0xffffff, white ? 1 : 0); f.render([f], () => gl.render(scene, c))
    } finally { home.add(f.mesh); f.skin.visible = skin; if (f.bones) f.bones.visible = !!had; page.refresh() }
    return canvas
  }
  /** Several pictures side by side with a label under each. */
  async function grid(items, size, columns) {
    const o = document.createElement('canvas'), x = o.getContext('2d'), n = Math.min(columns, items.length)
    o.width = n * size; o.height = Math.ceil(items.length / n) * (size + 34); x.fillStyle = '#fff'; x.fillRect(0, 0, o.width, o.height); x.fillStyle = '#000'; x.font = '13px sans-serif'
    for (const [i, { label, make }] of items.entries()) {
      const X = i % n * size, Y = Math.floor(i / n) * (size + 34)
      x.drawImage(await make(), X, Y, size, size); label.forEach((t, k) => x.fillText(t, X + 4, Y + size + 13 + 15 * k, size - 8))
    }
    return o.toDataURL('image/png')
  }

  /** Lays seen points over reference points (moved and scaled, not turned). Gaps in cm on the figure. */
  function overlay(pts, ref, names) {
    const n = names.length, mid = o => names.reduce((s, k) => [s[0] + o[k][0] / n, s[1] + o[k][1] / n], [0, 0]), p = mid(pts), r = mid(ref)
    let up = 0, down = 0; for (const k of names) { const a = [pts[k][0] - p[0], pts[k][1] - p[1]], b = [ref[k][0] - r[0], ref[k][1] - r[1]]; up += a[0] * b[0] + a[1] * b[1]; down += a[0] ** 2 + a[1] ** 2 }
    const s = up / down; if (!(s > 0)) return { error: Infinity }
    const gap = {}; let sum = 0; for (const k of names) { const dx = (ref[k][0] - r[0]) / s - (pts[k][0] - p[0]), dy = (ref[k][1] - r[1]) / s - (pts[k][1] - p[1]); gap[k] = [dx * 100, dy * 100]; sum += dx * dx + dy * dy }
    return { error: Math.sqrt(sum / n) * 100, gap }
  }
  /** What a camera `far` metres from the hips sees: x to the right, y down, in metres at the hips. */
  function seen(marks, view, tilt, far) {
    const d = facing(view, tilt), rx = Math.cos(view * D), rz = -Math.sin(view * D), u = [-Math.sin(tilt * D) * Math.sin(view * D), Math.cos(tilt * D), -Math.sin(tilt * D) * Math.cos(view * D)], o = {}
    const hx = (marks.hipL.x + marks.hipR.x) / 2, hy = (marks.hipL.y + marks.hipR.y) / 2, hz = (marks.hipL.z + marks.hipR.z) / 2
    for (const k in marks) { const x = marks[k].x - hx, y = marks[k].y - hy, z = marks[k].z - hz, w = far / (far - (x * d.x + y * d.y + z * d.z)); o[k] = [(x * rx + z * rz) * w, -(x * u[0] + y * u[1] + z * u[2]) * w] }
    return o
  }
  const known = ref => { const n = Object.keys(ref), bad = n.filter(k => !LANDMARKS.includes(k)); if (bad.length) throw Error('unknown landmark ' + bad); if (n.length < 6) throw Error('give at least 6 landmarks'); return n }
  const swap = m => Object.fromEntries(Object.entries(m).map(([k, p]) => [k === 'nose' ? k : k.slice(0, -1) + (k.at(-1) === 'L' ? 'R' : 'L'), new V(-p.x, p.y, p.z)]))
  const VIEWS = Array.from({ length: 36 }, (_, i) => i * 10 - 180), TILTS = [-15, 0, 15, 35, 55]
  let shelf = null

  globalThis.doll = {
    /** Poses whose names or key words hold every word, English or Japanese. */
    find(text, top) { const words = text.toLowerCase().split(/\s+/).filter(Boolean); return poses.filter(p => (!top || p.top === top) && words.every(w => [p.en, p.ja, p.words].join(' ').toLowerCase().includes(w))).map(p => ({ id: p.id, en: p.en, top: p.top, ...(p.missing ? { notDrawn: p.missing.en } : {}) })) },
    /** One picture of several poses, given as ids or as the rows of like(), which bring their own camera. The figure keeps its pose. */
    async sheet(list, { view, size = 300, columns = 5 } = {}) {
      const f = fig(), kept = JSON.stringify(f)
      try { return await grid(list.map(p => p.id ? p : { id: p }).map(p => ({ label: [p.id + (p.mirror ? ' mirrored' : ''), row(p.id).en], make: () => { page.take(row(p.id), new URLSearchParams(p.mirror ? 'mirror=1' : '')); return draw({ view: view ?? p.view ?? row(p.id).view, tilt: p.tilt ?? 8, width: size, height: size, white: true }) } })), size, columns) } finally { f.open(JSON.parse(kept)); page.refresh() }
    },
    take(id, { mirror = false } = {}) { page.take(row(id), new URLSearchParams(mirror ? 'mirror=1' : '')); return this.state() },
    /** Turns one joint to an angle. Answers with what it reached and what stopped it. */
    set(part, name, degrees) { const f = fig(), c = f.controls(part).find(c => c.name === name); if (!c) throw Error(part + ' has ' + f.controls(part).map(c => c.name)); f.body.hits = []; c.set(degrees); page.refresh(); const got = round(f.controls(part).find(c => c.name === name).get()); return { asked: degrees, got, stoppedBy: f.stops } },
    /** Moves a handle by metres: x to the figure's left, y up, z to its front. */
    move(part, [x, y, z]) { const f = fig(), h = page.HANDLES.find(h => h.id === part); if (!h) throw Error('parts: ' + page.HANDLES.map(h => h.id)); f.body.solve(f.pose); const to = h.at(f.body).clone().add(new V(x, y, z)); f.drag(part, to.clone()); f.body.solve(f.pose); page.refresh(); return { missedByCm: round(h.at(f.body).distanceTo(to) * 100, 1), stoppedBy: f.stops } },
    hand(side, shape) { fig().pose.selectHand(side, shape); page.refresh(); return fig().pose.handName(side) },
    /** Angles, where the joints are in cm (to the figure's left, up, front), what touches the floor and whether the figure would stand. */
    state() {
      const f = fig(), m = landmarks(f), g = support(f.body), lowest = Math.min(...f.points().filter((_, i) => i % 3 === 1))
      return { angles: Object.fromEntries(page.HANDLES.map(h => [h.id, Object.fromEntries(f.controls(h.id).map(c => [c.name, round(c.get())]))])), jointsCm: Object.fromEntries(Object.entries(m).map(([k, p]) => [k, [p.x, p.y, p.z].map(v => round(v * 100))])), lowestCm: round(lowest * 100, 1), touches: g.list.map(c => c.id), balance: g.state, marginCm: round(g.margin * 100, 1) }
    },
    /** Poses from the whole shelf, both ways round, that look most like the reference. `ref` = { kneeL: [x, y], ... } in pixels of the picture. */
    async like(ref, { count = 10, far = 4 } = {}) {
      const names = known(ref), f = fig(), kept = JSON.stringify(f)
      if (shelf?.who !== f.who) { shelf = Object.assign([], { who: f.who }); try { for (const p of poses) { f.setPose(p, { quick: true }); shelf.push([p, landmarks(f)]); if (shelf.length % 50 === 0) await new Promise(r => setTimeout(r)) } } catch (e) { shelf = null; throw e } finally { f.open(JSON.parse(kept)); page.refresh() } }
      const best = []
      for (const [p, m] of shelf) for (const mirror of [false, true]) { const marks = mirror ? swap(m) : m; let b = { error: Infinity }; for (const tilt of TILTS) for (const view of VIEWS) { const { error } = overlay(seen(marks, view, tilt, far), ref, names); if (error < b.error) b = { error, view, tilt } } best.push({ id: p.id, en: p.en, mirror, view: b.view, tilt: b.tilt, errorCm: round(b.error, 1) }) }
      const once = new Set(); return best.sort((a, b) => a.errorCm - b.errorCm).filter(p => !once.has(p.id) && once.add(p.id)).slice(0, count)
    },
    /** The figure as it is now against the reference: best camera, and per landmark how far it has to go, in cm. */
    compare(ref, { view, tilt, far = 4 } = {}) {
      const names = known(ref), m = landmarks(fig()); let b = { error: Infinity }
      const try_ = (v, t) => { const o = overlay(seen(m, v, t, far), ref, names); if (o.error < b.error) b = { ...o, view: v, tilt: t } }
      for (const t of tilt === undefined ? Array.from({ length: 29 }, (_, i) => i * 3 - 24) : [tilt]) for (const v of view === undefined ? Array.from({ length: 120 }, (_, i) => i * 3 - 180) : [view]) try_(v, t)
      return { errorCm: round(b.error, 1), view: b.view, tilt: b.tilt, goCm: Object.fromEntries(Object.entries(b.gap ?? {}).map(([k, [x, y]]) => [k, { right: round(x), down: round(y) }])) }
    },
    async picture(o = {}) { return (await draw(o)).toDataURL('image/png') },
    /** The pose from several sides in one picture. */
    turn(views = [0, 45, 90, 180, 270], { size = 420, ...o } = {}) { return grid(views.map(v => ({ label: ['view ' + v], make: () => draw({ ...o, view: v, width: size, height: size, white: true }) })), size, 5) },
    /** 18-point stick figure on black, 768 x 1024. */
    stick({ view = 0, tilt = 8 } = {}) { return new Promise((ok, no) => stick(fig(), () => { fig().update(); return camera(view, tilt, .75) }, (tag, p) => Object.assign(document.createElement(tag), p), page.refresh, b => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(b) })) },
    /** For apply_pose.py: how each part is turned, counted from standing with hanging arms, where it points now, and what touches the floor. */
    bones() {
      const f = fig(), b = f.body, w = f.pose.world(), s0 = doll.state(); f.solve()
      const turned = n => b.R[b.ix[n]], way = (from, to) => b.at(to).clone().sub(b.at(from)).normalize().toArray()
      const o = { name: f.pose.source[0], turn: { pelvis: w.pelvis.toArray(), chest: w.chest.toArray(), head: w.head.toArray() }, now: {}, finger: {}, touches: s0.touches, lowest: s0.lowestCm / 100 }
      for (const s of 'LR') {
        o.turn['clavicle' + s] = turned('clavicle.' + s).toArray()
        for (const k of ['upperArm', 'foreArm', 'hand', 'thigh', 'shin', 'foot', 'toes']) o.turn[k + s] = w[k + s].toArray()
        for (const [k, a, c] of [['upperArm', 'upperarm01.', 'lowerarm01.'], ['foreArm', 'lowerarm01.', 'wrist.'], ['hand', 'wrist.', 'finger3-1.'], ['thigh', 'upperleg01.', 'lowerleg01.'], ['shin', 'lowerleg01.', 'foot.']]) o.now[k + s] = way(a + s, c + s)
        o.now['palm' + s] = way('finger5-1.' + s, 'finger2-1.' + s)
        const A = b.A['hand' + s] // the rest shape of the hand, seen from a hand that hangs straight down
        for (let n = 1; n < 6; n++) for (let k = 1; k < 4; k++) {
          const j = 'finger' + n + '-', at = Math.min(k, 2), H = i => b.H[b.ix[j + i + '.' + s]]
          o.turn[j + k + s] = turned(j + k + '.' + s).clone().multiply(A).toArray()
          if (k < 3) o.now[j + k + s] = way(j + k + '.' + s, j + (k + 1) + '.' + s)
          o.finger[j + k + s] = H(at + 1).clone().sub(H(at)).normalize().applyQuaternion(A.clone().invert()).toArray()
        }
      }
      return o
    },
    json: () => JSON.stringify(fig()),
    open(text) { fig().open(JSON.parse(text)); page.refresh(); return doll.state() }
  }
  return poses.length
})()
