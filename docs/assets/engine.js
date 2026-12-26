"use strict";
/* Small WebGL renderer for the CAD meshes. No libraries. Draws only when asked. */
const LOOK = { // part: [r, g, b, shine]
  hook_dribbler: [.62,.63,.61,.45], hook_dribbler_roller: [.86,.20,.13,.15], hook_dribbler_motor: [.34,.35,.33,.7], hook_dribbler_ball: [.93,.62,.12,.35],
  hook_mount: [.45,.46,.44,.5], hook_scoop: [.60,.61,.59,.35], hook_funnel: [.66,.67,.65,.4], hook_wedge: [.62,.63,.61,.35],
  body_top: [.86,.20,.13,.55], body_side: [.29,.30,.28,.5], body_side_left: [.29,.30,.28,.5],
  fender_face: [.86,.20,.13,.45], fender_cap: [.62,.14,.09,.45], brace_rear: [.29,.30,.28,.4],
  brace_rear_left: [.29,.30,.28,.4], brace_front: [.29,.30,.28,.4], brace_front_left: [.29,.30,.28,.4],
  body_shell: [.86,.20,.13,.55], motor_clamp: [.86,.20,.13,.35], saddle: [.86,.20,.13,.15], saddle_cap: [.86,.20,.13,.15],
  base_plate: [.74,.75,.72,.45], top_deck: [.55,.57,.55,.6], frame_channel: [.66,.67,.65,.5], outrigger: [.66,.67,.65,.5],
  bumper_hoop: [.80,.81,.79,.7], tyre: [.17,.175,.165,.08], wheel: [.24,.245,.235,.1], rim: [.82,.82,.80,.75],
  motor: [.56,.57,.55,.8], battery: [.30,.31,.29,.2], driver_board: [.23,.24,.23,.35], arduino: [.34,.36,.34,.2],
  receiver: [.20,.21,.20,.2], switch: [.86,.20,.13,.3], standoff: [.72,.70,.62,.7], shell_post: [.72,.70,.62,.7],
};
const LIFT = { base_plate: -40, outrigger: -90, front_bracket: -90, front_bracket_left: -90, rear_bracket: -90,
  rear_bracket_left: -90, bumper_hoop: -140, motor_clamp: 25, saddle: 5, motor: 55, saddle_cap: 95, battery: 15,
  wheel: 55, tyre: 55, rim: 55, frame_channel: 55, standoff: 110, top_deck: 150, driver_board: 190, arduino: 190,
  receiver: 190, switch: 190, shell_post: 230, body_shell: 300, body_top: 320, body_side: 270, body_side_left: 270,
  brace_rear: 240, brace_rear_left: 240, brace_front: 240, brace_front_left: 240, fender_face: 120, fender_cap: 190 };
const BODY = /^(body_|fender_|brace_|shell_post)/, SKIN = /^(body_|fender_)/;
const VIEWS = { iso: [2.45, 0.45], top: [0, 1.5708], front: [Math.PI, 0.02], side: [-1.5708, 0.02], rear: [0.6, 0.4] };
const cache = {};

function decode(b64) {
  const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  const q = new Int16Array(bytes.buffer), pos = new Float32Array(q.length), nor = new Float32Array(q.length);
  const min = [1e9,1e9,1e9], max = [-1e9,-1e9,-1e9], face = new Float32Array(q.length / 3), at = new Map();
  for (let i = 0; i < q.length; i++) { pos[i] = q[i] / 100; min[i%3] = Math.min(min[i%3], pos[i]); max[i%3] = Math.max(max[i%3], pos[i]); }
  for (let i = 0; i < pos.length; i += 9) {
    const a = [0,1,2].map((k) => pos[i+3+k]-pos[i+k]), b = [0,1,2].map((k) => pos[i+6+k]-pos[i+k]);
    const n = [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]], l = Math.hypot(...n) || 1;
    face.set(n.map((v) => v / l), i / 3);
    for (let v = 0; v < 3; v++) {
      const key = q[i+3*v] + "," + q[i+3*v+1] + "," + q[i+3*v+2];
      (at.get(key) || at.set(key, []).get(key)).push(i / 9);
    }
  }
  // smooth across gentle edges only, so cylinders look round and corners stay sharp
  for (let i = 0; i < pos.length; i += 3) {
    const t = Math.floor(i / 9) * 3, s = [0,0,0];
    for (const o of at.get(q[i] + "," + q[i+1] + "," + q[i+2])) {
      const j = o * 3;
      if (face[t]*face[j] + face[t+1]*face[j+1] + face[t+2]*face[j+2] > 0.8) { s[0] += face[j]; s[1] += face[j+1]; s[2] += face[j+2]; }
    }
    const l = Math.hypot(...s) || 1;
    nor.set(s.map((v) => v / l), i);
  }
  return { pos, nor, min, max };
}
const meshesOf = (v) => cache[v] || (cache[v] = window.VER[v].models.concat((v === "v3" && window.HOOKS?.models) || []).map((m) => ({ ...m, ...decode(m.mesh) })));

function createViewer(canvas, opts = {}) {
  const gl = canvas.getContext("webgl", { antialias: true, alpha: true, preserveDrawingBuffer: !!opts.keep });
  if (!gl) return null;
  const state = { version: "v3", hook: "scoop", part: "all", explode: 0, body: "on", yaw: VIEWS.iso[0], pitch: VIEWS.iso[1], zoom: 1, floor: true };
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, `attribute vec3 p,n;uniform mat3 R;uniform vec3 off,mid;uniform vec2 sc;uniform float rz,D,rad,flatZ;uniform mediump float flatOn;varying vec3 vn;
    void main(){float c=cos(rz),s=sin(rz);mat3 Z=mat3(c,s,0.,-s,c,0.,0.,0.,1.);vec3 q=Z*p+off;if(flatOn>.5)q.z=flatZ;
    vec3 w=R*(q-mid);vn=R*(Z*n);float cw=D-w.z,nr=D-rad,fr=D+rad;
    gl_Position=vec4(w.x*sc.x*D,w.y*sc.y*D,((fr+nr)*cw-2.*fr*nr)/(fr-nr),cw);}`));
  gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, `precision mediump float;varying vec3 vn;uniform vec4 col;uniform float shine;uniform mediump float flatOn;
    void main(){if(flatOn>.5){gl_FragColor=col;return;}vec3 n=normalize(vn);if(!gl_FrontFacing)n=-n;
    vec3 key=normalize(vec3(-.45,.7,.55)),fill=normalize(vec3(.8,.1,.45));
    float d=.30+.55*max(dot(n,key),0.)+.25*max(dot(n,fill),0.)+.08*max(n.y,0.);
    float sp=pow(max(dot(n,normalize(key+vec3(0,0,1))),0.),40.)*shine;
    gl_FragColor=vec4((col.rgb*d+sp)*col.a,col.a);}`));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.error("3D shader:", gl.getProgramInfoLog(prog)); return null; }
  gl.useProgram(prog);
  const U = Object.fromEntries(["R","off","mid","sc","rz","D","rad","flatZ","flatOn","col","shine"].map((u) => [u, gl.getUniformLocation(prog, u)]));
  const aP = gl.getAttribLocation(prog, "p"), aN = gl.getAttribLocation(prog, "n");
  gl.enableVertexAttribArray(aP);
  const buf = (data) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); return b; };
  const uploaded = {};
  const parts = (v) => uploaded[v] || (uploaded[v] = meshesOf(v).map((m) => ({ ...m, count: m.pos.length / 3, vb: buf(m.pos), nb: buf(m.nor) })));
  const grid = [];
  for (let i = -5; i <= 5; i++) grid.push(i*50,-250,0, i*50,250,0, -250,i*50,0, 250,i*50,0);
  const gridBuf = buf(new Float32Array(grid));
  gl.enable(gl.DEPTH_TEST);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);

  function bounds(list) {
    const lo = [1e9,1e9,1e9], hi = [-1e9,-1e9,-1e9], pts = [];
    for (const { m, rz, off } of list) for (let k = 0; k < 8; k++) {
      const p = [0,1,2].map((a) => ((k >> a) & 1 ? m.max[a] : m.min[a]));
      const c = Math.cos(rz), s = Math.sin(rz), q = [c*p[0]-s*p[1]+off[0], s*p[0]+c*p[1]+off[1], p[2]+off[2]];
      pts.push(q);
      for (let a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], q[a]); hi[a] = Math.max(hi[a], q[a]); }
    }
    return { lo, hi, pts };
  }

  function draw() {
    const dpr = Math.min(devicePixelRatio || 1, 2), w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    canvas.width = w * dpr; canvas.height = h * dpr;
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw), cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
    const R = [cy, sy*sp, -sy*cp,  -sy, cy*sp, -cy*cp,  0, cp, sp];
    const list = [];
    const whole = state.part === "all";
    for (const m of parts(state.version)) {
      if (!whole && m.name !== state.part) continue;
      if (whole && m.name.startsWith("hook_") && (state.hook === "none" || (m.name === "hook_mount" ? state.hook === "dribbler" : m.name !== "hook_" + state.hook && !m.name.startsWith("hook_" + state.hook + "_")))) continue;
      if (whole && state.body === "off" && BODY.test(m.name)) continue;
      for (const [rot, x, y, z] of whole ? m.inst : [[0,0,0,0]]) {
        const wheel = m.name === "tyre" || m.name === "rim" || m.name === "wheel";
        const out = whole && wheel ? (rot ? -1 : 1) * state.explode * 80 : 0;
        list.push({ m, rz: rot * Math.PI / 180, off: [x + out, y, z + (whole ? (LIFT[m.name] ?? (m.name.startsWith("hook_") ? -60 : 0)) * state.explode : 0)] });
      }
    }
    const b = bounds(list), mid = b.lo.map((v, a) => (v + b.hi[a]) / 2);
    const size = Math.hypot(...b.hi.map((v, a) => v - b.lo[a])) || 1;
    const D = size * 2.2, rad = size * 1.6;
    let ex = 1e-6, ey = 1e-6;
    for (const p of b.pts) {
      const q = p.map((v, a) => v - mid[a]);
      const k = D / (D - (R[2]*q[0] + R[5]*q[1] + R[8]*q[2]));
      ex = Math.max(ex, Math.abs(R[0]*q[0] + R[3]*q[1] + R[6]*q[2]) * k);
      ey = Math.max(ey, Math.abs(R[1]*q[0] + R[4]*q[1] + R[7]*q[2]) * k);
    }
    const px = Math.min(w / (2*ex), h / (2*ey)) * (opts.fill || 0.9) * state.zoom;
    gl.uniformMatrix3fv(U.R, false, R);
    gl.uniform3fv(U.mid, mid);
    gl.uniform2f(U.sc, 2*px/w, 2*px/h);
    gl.uniform1f(U.D, D); gl.uniform1f(U.rad, rad);
    const bindMesh = (m) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, m.vb); gl.vertexAttribPointer(aP, 3, gl.FLOAT, false, 0, 0);
      gl.enableVertexAttribArray(aN);
      gl.bindBuffer(gl.ARRAY_BUFFER, m.nb); gl.vertexAttribPointer(aN, 3, gl.FLOAT, false, 0, 0);
    };
    // floor grid and a flat shadow, only when looking down at the whole robot
    if (state.floor && whole && state.pitch > 0.08 && state.explode === 0) {
      const dark = document.documentElement.dataset.theme === "dark";
      gl.enable(gl.BLEND); gl.depthMask(false);
      gl.uniform1f(U.flatOn, 1); gl.uniform1f(U.flatZ, b.lo[2] - 0.5);
      gl.uniform1f(U.rz, 0); gl.uniform3f(U.off, 0, 0, 0);
      const ga = dark ? 0.07 : 0.09, gc = dark ? 1 : 0;
      gl.uniform4f(U.col, gc*ga, gc*ga, gc*ga, ga);
      gl.disableVertexAttribArray(aN);
      gl.bindBuffer(gl.ARRAY_BUFFER, gridBuf); gl.vertexAttribPointer(aP, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.LINES, 0, grid.length / 3);
      gl.disable(gl.BLEND);
      const s = dark ? [.035,.037,.033] : [.84,.84,.81];
      gl.uniform4f(U.col, ...s, 1);
      for (const { m, rz, off } of list) {
        gl.uniform3fv(U.off, off); gl.uniform1f(U.rz, rz); bindMesh(m); gl.drawArrays(gl.TRIANGLES, 0, m.count);
      }
      gl.depthMask(true);
    }
    gl.uniform1f(U.flatOn, 0);
    const clear = (m) => whole && state.body === "clear" && SKIN.test(m.name);
    for (const pass of [false, true]) {
      if (pass) { gl.enable(gl.BLEND); gl.depthMask(false); }
      for (const { m, rz, off } of list) {
        if (clear(m) !== pass) continue;
        const [r, g, bl, shine] = (state.version === "v3" && m.name === "bumper_hoop" ? [.40,.41,.39,.7] : LOOK[m.name]) || [.6,.6,.6,.2];
        gl.uniform4f(U.col, r, g, bl, pass ? 0.3 : 1);
        gl.uniform1f(U.shine, shine);
        gl.uniform3fv(U.off, off); gl.uniform1f(U.rz, rz);
        bindMesh(m);
        gl.drawArrays(gl.TRIANGLES, 0, m.count);
      }
    }
    gl.disable(gl.BLEND); gl.depthMask(true);
  }

  const api = {
    state,
    set(next) { Object.assign(state, next); draw(); },
    view(name) { [state.yaw, state.pitch] = VIEWS[name]; state.zoom = 1; draw(); },
    draw,
  };

  if (opts.interact) {
    let drag = null;
    const tilt = (v) => Math.max(-1.5708, Math.min(1.5708, v));
    const zoomBy = (f) => { state.zoom = Math.max(0.4, Math.min(6, state.zoom * f)); draw(); };
    canvas.addEventListener("pointerdown", (e) => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener("pointermove", (e) => {
      if (!drag) return;
      state.yaw += (e.clientX - drag[0]) * 0.01; state.pitch = tilt(state.pitch + (e.clientY - drag[1]) * 0.01);
      drag = [e.clientX, e.clientY]; draw();
    });
    for (const t of ["pointerup", "pointercancel"]) canvas.addEventListener(t, () => { drag = null; });
    canvas.addEventListener("wheel", (e) => {
      if (opts.interact !== "full" && !e.ctrlKey) return;       // leave page scroll alone
      e.preventDefault(); zoomBy(Math.exp(-e.deltaY * 0.001));
    }, { passive: false });
    canvas.addEventListener("keydown", (e) => {
      const k = { ArrowLeft: [-0.15,0], ArrowRight: [0.15,0], ArrowUp: [0,0.15], ArrowDown: [0,-0.15] }[e.key];
      if (k) { state.yaw += k[0]; state.pitch = tilt(state.pitch + k[1]); draw(); }
      else if (e.key === "+" || e.key === "=") zoomBy(1.2);
      else if (e.key === "-") zoomBy(1 / 1.2);
      else return;
      e.preventDefault();
    });
  }
  if (!opts.keep) { new ResizeObserver(draw).observe(canvas); addEventListener("themechange", draw); }
  return api;
}

/** Still pictures for tiles: one hidden context renders each shot to a PNG. */
function snapshots(shots) {
  const c = document.createElement("canvas");
  c.style.cssText = "position:fixed;left:-2000px;top:0;width:640px;height:440px";
  document.body.append(c);
  const v = createViewer(c, { keep: true, fill: 0.92 });
  if (!v) return c.remove();
  for (const [img, state] of shots) {
    v.set({ version: "v3", hook: "scoop", part: "all", explode: 0, body: "on", yaw: 2.45, pitch: 0.45, zoom: 1, floor: false, ...state });
    img.src = c.toDataURL();
  }
  c.remove();
}
