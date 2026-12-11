// Flow lock: keeps the mural glued to the wall.
//
// MindAR finds the wall again in every camera frame. Each guess is a little off, in a different direction
// each time, so a mural drawn exactly at MindAR's guess trembles (seen on site 30 Nov: ±20-40 px at night).
// Here we also follow ~150 small details of the wall from one camera frame to the next (optical flow). That
// frame-to-frame motion is very precise, so the mural moves exactly as much as the wall did. MindAR's guess
// is only used to slowly pull the mural back to the right spot (a few % per frame), which averages its noise
// away instead of showing it.
//
// Works in the renderer's NDC (-1..1). Needs window.jsfeat (lib/jsfeat-min.js).
//   const lock = new FlowLock();
//   lock.frame(canvasWithTheAnalysedFrame, rawQuadNDC | null, videoBox)   // once per analysed frame
//   lock.uniform -> { value: THREE.Matrix3-like } : correction to apply after projection (see vertex shader)
//   lock.quad    -> the 4 corners where the mural is drawn now (NDC)
//   lock.unwarp(x, y) -> NDC point on the drawn mural back to MindAR's raw frame (for raycasting touches)

const UNIT4 = [[-.5, .5], [.5, .5], [.5, -.5], [-.5, -.5]];
const GW = 360;                                   // width of the small grey copy we track on
const MAX_PTS = 160;

const I3 = () => [1, 0, 0, 0, 1, 0, 0, 0, 1];
const mul = (a, b) => {
  const r = new Array(9);
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) r[i * 3 + j] = a[i * 3] * b[j] + a[i * 3 + 1] * b[3 + j] + a[i * 3 + 2] * b[6 + j];
  return r;
};
const inv = m => {
  const [a, b, c, d, e, f, g, h, i] = m;
  const A = e * i - f * h, B = -(d * i - f * g), C = d * h - e * g, det = a * A + b * B + c * C;
  if (Math.abs(det) < 1e-12) return null;
  return [A / det, -(b * i - c * h) / det, (b * f - c * e) / det,
          B / det, (a * i - c * g) / det, -(a * f - c * d) / det,
          C / det, -(a * h - b * g) / det, (a * e - b * d) / det];
};
const apply = (m, x, y) => { const w = m[6] * x + m[7] * y + m[8]; return [(m[0] * x + m[1] * y + m[2]) / w, (m[3] * x + m[4] * y + m[5]) / w]; };
// exact homography from 4 point pairs (src -> dst)
export function solve4(src, dst) {
  const A = [], b = [];
  for (let k = 0; k < 4; k++) {
    const [x, y] = src[k], [u, v] = dst[k];
    A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u);
    A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v);
  }
  for (let c = 0; c < 8; c++) {                      // Gaussian elimination with pivoting
    let p = c; for (let r = c + 1; r < 8; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
    if (Math.abs(A[p][c]) < 1e-12) return null;
    [A[c], A[p]] = [A[p], A[c]]; [b[c], b[p]] = [b[p], b[c]];
    for (let r = 0; r < 8; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let k = c; k < 8; k++) A[r][k] -= f * A[c][k]; b[r] -= f * b[c]; }
  }
  const h = b.map((v, i) => v / A[i][i]);
  return [h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], 1];
}

export class FlowLock {
  constructor({ pull = 0.2, snap = 0.25, hold = 15, check = null, smooth = 0.2, big = 6 } = {}) {
    this.smooth = smooth; this.big = big;   // photo-check blend for small corrections; above `big` grey px: take it all
    this.check = check;               // PhotoCheck (photocheck.js): pins the mural to the wall photo, hides it off the wall
    this.which = 0;                   // marker in use (0 day, 1 night, 2.. close-up pieces of the day photo)
    this.unseen = 0;                  // frames since the photo check last found the wall
    this.gap = 0;                     // how far off the photo check found the mural this frame (grey px, before blending): sustained = swim
    this.slip = 0;                    // how far (grey px, on the mural) the photo check moved it this frame: a visible slide
    this.jump = 0;                    // how far (grey px) the shown mural moved this frame beyond what the wall itself did (any cause)
    this.hold = hold;                 // max frames to keep following the wall on flow alone while MindAR has lost it
    // how much of the gap to MindAR's guess is closed per frame. Right after the wall is found this starts at
    // 1/2, 1/3, 1/4 ... (= a plain average of MindAR's guesses so far), and settles at `pull`.
    this.pull = pull; this.odd = 0; this.k = 0; this.disagree = 0; this.lost = 0;
    this.snap = snap;                 // jump straight to MindAR if we are off by more than this (x mural size)
    this.uniform = { value: null };   // set by the caller to a THREE.Matrix3; we fill it
    this.C = I3();
    this.est = null; this.quad = null;
    this.gh = 0; this.prev = null; this.cur = null;
    this.small = document.createElement('canvas');
    this.sg = this.small.getContext('2d', { willReadFrequently: true });
    this.keep = null;
    this.stats = { pts: 0, inliers: 0, flowOk: false, frames: 0, snaps: 0 };
  }

  // frames the mural may stay up after the photo check missed: blur / someone walking past keeps a few squares
  // matching -> 6 frames; nothing matched at all -> we're probably off the wall (tilt test 2 Dec: up to 88 px
  // wrong for 6 frames) -> 2
  grace() { return this.check && this.check.stats.found > 0 ? 6 : 2; }
  reset() { this.k = 0; this.est = null; this.C = I3(); this.quad = null; this._push(); }

  _alloc(w, h) {
    const J = window.jsfeat, T = J.U8_t | J.C1_t;
    this.small.width = w; this.small.height = h; this.gh = h;
    const mk = () => { const p = new J.pyramid_t(3); p.allocate(w, h, T); return p; };
    this.prev = mk(); this.cur = mk();
    this.prevXY = new Float32Array(MAX_PTS * 2); this.curXY = new Float32Array(MAX_PTS * 2);
    this.status = new Uint8Array(MAX_PTS);
    this.corners = []; for (let i = 0; i < w * h; i++) this.corners.push(new J.keypoint_t(0, 0, 0, 0));
    this.kernel = new J.motion_model.homography2d();
    this.params = new J.ransac_params_t(4, 1.5, 0.5, 0.99);
    this.model = new J.matrix_t(3, 3, J.F32_t | J.C1_t);
    this.mask = new J.matrix_t(MAX_PTS, 1, J.U8_t | J.C1_t);
    this.hasPrev = false;
  }

  // box = { left, top, width, height } of the video on screen (css px), cw/ch = renderer size (css px)
  frame(src, raw, box, cw, ch) {
    const rawIn = raw;     // MindAR's guess as given (the correction C must map from it, even when we ignore it below)
    const J = window.jsfeat, tA = performance.now(), tm = this.stats.ms || (this.stats.ms = {});
    const mark = k => { const t = performance.now(); tm[k] = +((tm[k] || 0) * 0.9 + (t - (this._t || tA)) * 0.1).toFixed(2); this._t = t; };
    this._t = tA;
    const sw = src.width, sh = src.height;
    const gw = GW, gh = Math.round(GW * sh / sw);
    if (!this.prev || this.small.width !== gw || this.small.height !== gh) this._alloc(gw, gh);
    // grey pixels -> NDC of the renderer
    const N = [2 * box.width / (gw * cw), 0, 2 * box.left / cw - 1,
               0, -2 * box.height / (gh * ch), 1 - 2 * box.top / ch, 0, 0, 1];
    const Ni = inv(N);

    // grey copy of this frame + its pyramid
    this.sg.drawImage(src, 0, 0, gw, gh);
    const px = this.sg.getImageData(0, 0, gw, gh).data;
    [this.prev, this.cur] = [this.cur, this.prev];
    J.imgproc.grayscale(px, gw, gh, this.cur.data[0], J.COLOR_RGBA2GRAY);
    this.cur.build(this.cur.data[0], true);
    mark('grey');

    // wall motion since the previous frame (grey px), only once we have points from it
    let Hn = null; this.stats.flowOk = false;
    const why = this.stats.why || (this.stats.why = {});
    if (!(this.hasPrev && this.n >= 12)) why.noPts = (why.noPts || 0) + 1;
    if (this.hasPrev && this.n >= 12) {
      J.optical_flow_lk.track(this.prev, this.cur, this.prevXY, this.curXY, this.n, 17, 25, this.status, 0.01, 0.0008);
      const from = [], to = [];
      for (let i = 0; i < this.n; i++) if (this.status[i]) {
        from.push({ x: this.prevXY[i * 2], y: this.prevXY[i * 2 + 1] }); to.push({ x: this.curXY[i * 2], y: this.curXY[i * 2 + 1] });
      }
      if (from.length >= 12 && J.motion_estimator.ransac(this.params, this.kernel, from, to, from.length, this.model, this.mask, 500)) {
        let inl = 0; for (let i = 0; i < from.length; i++) inl += this.mask.data[i];
        // keep the points that moved with the wall, to follow them again next frame (saves a new search)
        this.keep = []; for (let i = 0; i < from.length; i++) if (this.mask.data[i]) this.keep.push(to[i]);
        this.stats.inliers = inl;
        if (!(inl >= Math.max(10, from.length * 0.4))) { why.fewInl = (why.fewInl || 0) + 1; why.lastFrom = from.length; }
        if (inl >= Math.max(10, from.length * 0.4)) {
          const m = this.model.data, H = [m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8]];
          Hn = mul(N, mul(H, Ni)); this.stats.flowOk = true; this.stats.ok = (this.stats.ok || 0) + 1;
        }
      }
    }

    mark('flow');
    // MindAR sometimes reports a wildly wrong wall for a few frames in a row (footage 2 Dec, f336-342: a quad 10x
    // too big, off screen) and the mural used to jump onto it. A guess whose size differs a lot from where we
    // follow the wall is ignored, unless MindAR keeps insisting for ~1/2 s (then we were the ones who were wrong).
    if (raw && this.est) {
      const area = q => { let A = 0; for (let i = 0; i < 4; i++) { const p = q[i], r = q[(i + 1) % 4]; A += p[0] * r[1] - r[0] * p[1]; } return A / 2; };
      const ar = area(raw) / area(this.est);
      if (!(ar > 0.6 && ar < 1.6)) {
        if (++this.odd < 12) { raw = null; this.stats.odd = (this.stats.odd || 0) + 1; }
      } else this.odd = 0;
    }
    // where the mural should be drawn
    // a broken flow estimate (bad point matches) can throw the quad far away or fold it: ignore it
    const area = q => { let A = 0; for (let i = 0; i < 4; i++) { const p = q[i], r = q[(i + 1) % 4]; A += p[0] * r[1] - r[0] * p[1]; } return A / 2; };
    const sane = (from, to) => {
      const size = Math.hypot(from[2][0] - from[0][0], from[2][1] - from[0][1]);
      const step = Math.max(...to.map((p, i) => Math.hypot(p[0] - from[i][0], p[1] - from[i][1])));
      const ar = area(to) / area(from);
      return step < 0.2 * size && ar > 0.85 && ar < 1.18;
    };
    if (!raw) {
      // MindAR lost the wall (only part of it in view, someone in front, blur). The details of the wall we
      // follow are still there, so keep the mural on them for as long as the flow holds; give up only after
      // the flow itself has failed for ~half a second in a row (wall really out of view).
      // (flow alone slowly drifts, so not forever: `hold` frames, then the mural fades until MindAR finds the wall)
      // (11 Dec) ...unless the photo check keeps finding the wall: then the flow can't drift away, so keep going
      if (this.est && (++this.lost < this.hold || (this.check && this.verified && !this.unseen))) {
        if (Hn && sane(this.est, this.est.map(([x, y]) => apply(Hn, x, y)))) this.est = this.est.map(([x, y]) => apply(Hn, x, y));
      } else { this.est = null; this.k = 0; this.lost = 0; }
    }
    else if (!this.est) { this.est = raw.map(p => p.slice()); this.k = 0; this.verified = false; }
    else {
      this.lost = 0;
      const size = Math.hypot(raw[2][0] - raw[0][0], raw[2][1] - raw[0][1]);
      // flow failed this once (blur, someone walking past): assume the wall stayed put rather than jump
      // flow failed this frame (fast pan, blur): move with MindAR's own step since its last guess instead of
      // freezing, which made the mural stop and then catch up with a jump (footage 2 Dec, fast pans)
      let moved = Hn ? this.est.map(([x, y]) => apply(Hn, x, y))
        : this.lastRaw ? this.est.map(([x, y], i) => [x + raw[i][0] - this.lastRaw[i][0], y + raw[i][1] - this.lastRaw[i][1]]) : this.est;
      if (Hn && !sane(this.est, moved)) { moved = this.est; this.stats.rejected = (this.stats.rejected || 0) + 1; }
      const off = moved.reduce((s, p, i) => s + Math.hypot(p[0] - raw[i][0], p[1] - raw[i][1]), 0) / 4;
      // far from MindAR: one wild MindAR guess must not make the mural jump, so only give in when it
      // insists for several frames in a row; until then just follow the wall
      if (!(off < this.snap * size)) {
        if (++this.disagree >= 4) { this.est = raw.map(p => p.slice()); this.stats.snaps++; this.k = 0; this.disagree = 0; this.verified = false; }
        else this.est = moved;
      }
      else {
        this.disagree = 0;
        // gap to MindAR, per corner. MindAR's own noise is averaged here first (res), and only that smooth
        // average nudges the mural, so the corrections are tiny steady steps instead of random jolts.
        const gap = moved.map(([x, y], i) => [raw[i][0] - x, raw[i][1] - y]);
        if (++this.k < 12) {        // just found: average MindAR's first guesses quickly
          const a = 1 / (this.k + 1);
          this.est = moved.map(([x, y], i) => [x + gap[i][0] * a, y + gap[i][1] * a]);
          this.res = gap.map(() => [0, 0]);
        } else {
          this.res = this.res.map((r, i) => [r[0] + (gap[i][0] - r[0]) * this.pull, r[1] + (gap[i][1] - r[1]) * this.pull]);
          this.est = moved.map(([x, y], i) => [x + this.res[i][0] * 0.1, y + this.res[i][1] * 0.1]);
          this.res = this.res.map(r => [r[0] * 0.9, r[1] * 0.9]);   // that part of the gap is now closed
        }
      }
    }
    // photo check: move the mural to where the wall photo really is in this picture. If the photo can't be
    // found for ~1/3 s, we are not looking at the wall (pavement, sky, someone's coat): drop the mural.
    let checked = !this.check; this.slip = 0; this.gap = 0;
    if (this.check && this.est) {
      const fixed = this.check.run(J, this.cur, this.est, N, Ni, this.which, this.quick !== false && this.verified && !this.unseen && this.stats.flowOk);
      mark('check');
      if (fixed) {
        // The wall doesn't move, so one check result needn't be taken in full: each measurement is ~1 px noisy
        // and on a slow phone (10 fps, 3 Dec recordings) that showed as the mural shimmering, worst at the
        // bottom-right corner (furthest from the photo's points). Small corrections are blended in (`smooth`),
        // a big one (first find, a real offset) is taken at once.
        // How big the correction is is measured only where the mural is on screen: its corners are often far
        // off screen, where tiny noise looks huge, and then every correction counted as "big" (3 Dec: that's
        // why the bottom-right still shook 1.6 px; blending all of them took it to 0.5 px). Small (noise) ->
        // `smooth`, growing to 1 at `big` grey px so real moves aren't left behind.
        const sx = gw * cw / (2 * box.width), sy = gh * ch / (2 * box.height);
        const He = solve4(UNIT4, this.est), Hf = solve4(UNIT4, fixed);
        let d = 0, n = 0;
        if (He && Hf) for (let u = -.5; u <= .5; u += .125) for (let v = -.5; v <= .5; v += .125) {
          const [ex, ey] = apply(He, u, v); if (ex < -1 || ex > 1 || ey < -1 || ey > 1) continue;
          const [fx, fy] = apply(Hf, u, v); d += Math.hypot((fx - ex) * sx, (fy - ey) * sy); n++;
        }
        d = n ? d / n : this.big;
        const a = !this.verified ? 1 : Math.min(1, this.smooth + (1 - this.smooth) * Math.max(0, (d - 0.7) / (this.big - 0.7)));
        if (this.verified) { this.slip = d * a; this.gap = d; }   // the jump the eye sees (the first find is the appear glitch's job)
        this.est = this.est.map((p, i) => [p[0] + (fixed[i][0] - p[0]) * a, p[1] + (fixed[i][1] - p[1]) * a]);
        this.unseen = 0; checked = true; this.verified = true;
      }
      else if (++this.unseen > 10) { this.est = null; this.k = 0; this.unseen = 0; }
      this.stats.check = this.check.stats;
    }
    this.lastRaw = raw;
    // C maps MindAR's wall onto ours. While MindAR has lost the wall its anchor keeps the last pose, so map from
    // that last guess (greb draws on the anchor: with I3 here the scratch layer jumped back to MindAR's stale spot)
    if (rawIn) this.lastRawIn = rawIn;
    this.C = (this.lastRawIn && this.est && solve4(this.lastRawIn, this.est)) || I3();
    // shown only while the photo check keeps finding the wall (a few frames of grace for blur / passers-by)
    // and never before the check has confirmed it once: a fresh MindAR guess can be far off (2 Dec footage)
    this.quad = this.est && (!this.check || (this.verified && (checked || this.unseen <= this.grace()))) ? this.est : null;
    // jump (9 Dec, his idea): any sudden move of the shown mural that the wall didn't make - a snap back onto
    // MindAR, a re-find after a lost moment, flow failing on a fast pan - so a glitch can cover it. Where the wall
    // went is the flow step (or, without flow, the mural's own last step); measured like the photo check, on the
    // part of the mural that is on screen.
    this.jump = 0;
    const lq = this._lq;
    if (this.quad && lq) {
      const pred = Hn ? lq.map(([x, y]) => apply(Hn, x, y)) : this._lq2 ? lq.map((p, i) => [2 * p[0] - this._lq2[i][0], 2 * p[1] - this._lq2[i][1]]) : lq;
      const sx = gw * cw / (2 * box.width), sy = gh * ch / (2 * box.height);
      const Hq = solve4(UNIT4, this.quad), Hp = solve4(UNIT4, pred);
      let d = 0, n = 0;
      if (Hq && Hp) for (let u = -.5; u <= .5; u += .125) for (let v = -.5; v <= .5; v += .125) {
        const [qx, qy] = apply(Hq, u, v); if (qx < -1 || qx > 1 || qy < -1 || qy > 1) continue;
        const [px, py] = apply(Hp, u, v); d += Math.hypot((qx - px) * sx, (qy - py) * sy); n++;
      }
      this.jump = n ? d / n : 0;
    }
    this._lq2 = this.quad && lq; this._lq = this.quad && this.quad.map(p => p.slice());
    this._push();

    // next step: reuse the good points while there are plenty, otherwise search new corners on and around the wall
    const keep = this.stats.flowOk && this.keep && this.keep.length >= 90 && (this.stats.frames % 10) ? this.keep : null;
    this.keep = null;
    if (keep) {
      const n = Math.min(MAX_PTS, keep.length);
      for (let i = 0; i < n; i++) { this.prevXY[i * 2] = keep[i].x; this.prevXY[i * 2 + 1] = keep[i].y; }
      this.n = n; this.stats.pts = n; this.hasPrev = true; this.stats.frames++; mark('detect');
      return;
    }
    // Points only on the wall itself: the mural's square grown by 12%. Until 8 Dec this was a box ~1.8x the mural,
    // which is fine while the mural fills the screen, but when only its corner is in view (his night recording,
    // 3-6 s) most of that box is the real yellow building next to the wall and people walking past: a different
    // surface, and the mural slid ~25 px following it.
    const roiQ = this.est || raw;
    let poly = null;
    const roi = roiQ ? (() => {
      const g = roiQ.map(([x, y]) => apply(Ni, x, y));
      const mx = g.reduce((s, p) => s + p[0], 0) / 4, my = g.reduce((s, p) => s + p[1], 0) / 4;
      poly = g.map(([x, y]) => [mx + (x - mx) * 1.12, my + (y - my) * 1.12]);
      const xs = poly.map(p => p[0]), ys = poly.map(p => p[1]);
      return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    })() : [0, 0, gw, gh];
    const inside = (x, y) => {               // point in the (convex) grown square, either winding
      if (!poly) return true;
      let pos = 0, neg = 0;
      for (let k = 0; k < 4; k++) {
        const [ax, ay] = poly[k], [bx, by] = poly[(k + 1) % 4], c = (bx - ax) * (y - ay) - (by - ay) * (x - ax);
        if (c > 0) pos++; else if (c < 0) neg++;
      }
      return !(pos && neg);
    };
    J.yape06.laplacian_threshold = 12; J.yape06.min_eigen_value_threshold = 12;
    const cnt = J.yape06.detect(this.cur.data[0], this.corners, 8);
    const pick = [];
    for (let i = 0; i < cnt; i++) { const c = this.corners[i]; if (c.x >= roi[0] && c.x <= roi[2] && c.y >= roi[1] && c.y <= roi[3] && inside(c.x, c.y)) pick.push(c); }
    pick.sort((a, b) => b.score - a.score);
    // spread them out: at most a few per cell of a 6x6 grid, so one bright window can't take all the points
    const cell = new Map(); let n = 0;
    for (const c of pick) {
      if (n >= MAX_PTS) break;
      const k = Math.floor((c.x - roi[0]) / (roi[2] - roi[0] + 1) * 6) * 7 + Math.floor((c.y - roi[1]) / (roi[3] - roi[1] + 1) * 6);
      const have = cell.get(k) || 0; if (have >= MAX_PTS / 24) continue; cell.set(k, have + 1);
      this.prevXY[n * 2] = c.x; this.prevXY[n * 2 + 1] = c.y; n++;
    }
    mark('detect');
    this.n = n; this.stats.pts = n; this.hasPrev = true; this.stats.frames++;
  }

  _push() {
    const u = this.uniform.value; if (!u) return;
    const c = this.C; u.set(c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8]);
  }

  unwarp(x, y) { const ci = inv(this.C); return ci ? apply(ci, x, y) : [x, y]; }
}
