// Photo check: compares the camera picture with the photo of the wall, every frame.
//
// The flow lock follows the wall's own motion and MindAR's guess pulls it into place, but both drift a little,
// so on site (2 Dec) the mural still slid ~11 px/s over the wall, and on the pavement it even stuck to the
// cobblestones (they look like the painted ones). Here we take ~70 small squares of the wall photo, warp each
// one into the camera picture where the mural thinks the wall is, and look for it nearby (normalised
// correlation, so day/night brightness doesn't matter). Where they really are tells us exactly where the
// wall is: the mural is moved there, so it can't drift. If the squares can't be found, we're not looking at
// the wall: `ok` stays false and the page hides the mural.
//
// Coordinates: photo px of the marker images (target_day2.jpg / target_night.jpg, both 2x target.jpg),
// grey px of the flow lock's small camera copy, NDC of the renderer.

const UNIT = [[-.5, .5], [.5, .5], [.5, -.5], [-.5, -.5]];
const T = 6;                 // template half size -> 13x13
const MAX_USE = 70;          // squares compared per frame

const mul = (a, b) => {
  const r = new Array(9);
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) r[i * 3 + j] = a[i * 3] * b[j] + a[i * 3 + 1] * b[3 + j] + a[i * 3 + 2] * b[6 + j];
  return r;
};
const inv = m => {
  const [a, b, c, d, e, f, g, h, i] = m;
  const A = e * i - f * h, B = -(d * i - f * g), C = d * h - e * g, det = a * A + b * B + c * C;
  if (Math.abs(det) < 1e-12) return null;
  return [A / det, -(b * i - c * h) / det, (b * f - c * e) / det, B / det, (a * i - c * g) / det, -(a * f - c * d) / det,
          C / det, -(a * h - b * g) / det, (a * e - b * d) / det];
};
const apply = (m, x, y) => { const w = m[6] * x + m[7] * y + m[8]; return [(m[0] * x + m[1] * y + m[2]) / w, (m[3] * x + m[4] * y + m[5]) / w]; };

// one photo of the wall: grey pyramid (each level half the size, blurred) + good points to compare
class WallPhoto {
  constructor(img) {
    const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height).data;
    let w = c.width, h = c.height, a = new Float32Array(w * h);
    for (let i = 0; i < w * h; i++) a[i] = 0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2];
    this.levels = [{ w, h, a }];
    while (w > 80) {
      const nw = w >> 1, nh = h >> 1, b = new Float32Array(nw * nh);
      for (let y = 0; y < nh; y++) for (let x = 0; x < nw; x++) {
        const i = y * 2 * w + x * 2; b[y * nw + x] = (a[i] + a[i + 1] + a[i + w] + a[i + w + 1]) / 4;
      }
      w = nw; h = nh; a = b; this.levels.push({ w, h, a });
    }
    this.W = c.width; this.H = c.height;
    this.points = this._points();
  }
  // corners with texture (Harris-like score on level 2), spread over a grid
  _points() {
    const L = this.levels[2], { w, h, a } = L, s = this.W / w, cand = [];
    for (let y = 4; y < h - 4; y += 2) for (let x = 4; x < w - 4; x += 2) {
      let gxx = 0, gyy = 0, gxy = 0;
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
        const i = (y + dy) * w + x + dx, gx = a[i + 1] - a[i - 1], gy = a[i + w] - a[i - w];
        gxx += gx * gx; gyy += gy * gy; gxy += gx * gy;
      }
      const tr = gxx + gyy, det = gxx * gyy - gxy * gxy, score = det / (tr + 1e-6);   // min-eigen-like
      cand.push([score, x * s, y * s]);
    }
    cand.sort((p, q) => q[0] - p[0]);
    const cell = new Map(), out = [], G = 16;
    for (const [sc, x, y] of cand) {
      const k = Math.floor(x / this.W * G) * 100 + Math.floor(y / this.H * G);
      if ((cell.get(k) || 0) >= 3 || sc < 20) continue;
      cell.set(k, (cell.get(k) || 0) + 1); out.push([x, y]);
    }
    return out;
  }
  sample(lv, x, y) {        // bilinear, x/y in level-0 px
    const L = this.levels[lv], s = 1 << lv, fx = x / s - 0.5, fy = y / s - 0.5;
    const x0 = Math.floor(fx), y0 = Math.floor(fy);
    if (x0 < 0 || y0 < 0 || x0 >= L.w - 1 || y0 >= L.h - 1) return NaN;
    const u = fx - x0, v = fy - y0, i = y0 * L.w + x0, a = L.a;
    return (a[i] * (1 - u) + a[i + 1] * u) * (1 - v) + (a[i + L.w] * (1 - u) + a[i + L.w + 1] * u) * v;
  }
}

export class PhotoCheck {
  // placement = { centerX, bottomY, size } in target.jpg px (the mural square), or { A } = ready photo px -> unit
  // square matrix (greb: its scratch surface is a rectangle). Photos are 2x target.jpg (same frame).
  constructor(images, placement) {
    this.photos = images.map(i => new WallPhoto(i));
    const { centerX: cX, bottomY: bY, size: S } = placement, k = 2;     // photo px = 2 x target.jpg px
    // photo px -> mural unit square (u right, v up, mural = [-.5,.5]^2)
    this.A = placement.A || [1 / (k * S), 0, -cX / S, 0, -1 / (k * S), (bY - S / 2) / S, 0, 0, 1];
    this.stats = { used: 0, found: 0, inl: 0, ncc: 0, ok: false };
    this.tpl = new Float32Array((2 * T + 1) ** 2);
  }

  // grey: jsfeat pyramid of the camera copy; est: mural corners (NDC); N/Ni: grey px <-> NDC; which: 0 day, 1 night
  // returns corrected mural corners (NDC) or null when the wall photo can't be found
  // quick: the wall was found last frame and the flow held -> the estimate is within ~2 px, so try the fine pass
  // alone first (about half the work, matters on slow phones: 10 fps on an older iPhone, 3 Dec)
  run(J, grey, est, N, Ni, which = 0, quick = false) {
    const P = this.photos[which === 1 ? 1 : 0] || this.photos[0];
    const Hu = this._solve4(UNIT, est); if (!Hu) return null;
    let H = mul(Ni, mul(Hu, this.A));                 // photo px -> grey px
    // two passes: half-size picture first (finds the wall up to ~16 px off), then full size for precision.
    // If the half-size pass misses (fast swing: the flow lost a frame, the wall is 30+ px away - tilt test
    // 2 Dec), try once more from the quarter-size picture (up to ~32 px off) before giving up.
    const plans = [...(quick ? [[[0, 4]]] : []), [[1, 8], [0, 4]], [[2, 8], [1, 4], [0, 4]]];
    let ok = false;
    for (const plan of plans) {
      let G = H; ok = true;
      for (const [lv, R] of plan) {
        const r = this._pass(J, grey.data[lv], lv, P, G, R);
        if (!r) { ok = false; break; }
        G = mul(r.C, G);
      }
      if (ok) { H = G; break; }
    }
    if (!ok) { this.stats.ok = false; return null; }
    this.stats.ok = true;
    // corrected mural corners: unit -> photo -> grey -> NDC
    const Ai = inv(this.A), toNdc = mul(N, mul(H, Ai));
    return UNIT.map(([u, v]) => apply(toNdc, u, v));
  }

  // one matching pass on grey pyramid level lv. Returns correction homography (grey level-0 px) or null.
  _pass(J, img, lv, P, H, R) {
    const w = img.cols, h = img.rows, d = img.data, s = 1 << lv;
    const Hi = inv(H); if (!Hi) return null;
    const pts = [];
    for (const [px, py] of P.points) {
      const [gx, gy] = apply(H, px, py), x = gx / s, y = gy / s;
      if (x > T + R + 1 && y > T + R + 1 && x < w - T - R - 2 && y < h - T - R - 2) pts.push([px, py, x, y]);
    }
    this.stats.used = pts.length;
    if (pts.length < 12) return null;
    // spread: take every k-th so we use at most MAX_USE
    const step = Math.max(1, pts.length / MAX_USE), use = [];
    for (let i = 0; i < pts.length && use.length < MAX_USE; i += step) use.push(pts[Math.floor(i)]);
    const from = [], to = [], tpl = this.tpl, n = (2 * T + 1) ** 2;
    let nccSum = 0;
    for (const [px, py, x, y] of use) {
      // photo scale at this point: photo px per grey px (this level), pick the photo level that matches it
      const [ax, ay] = apply(Hi, (x + 1) * s, y * s), [bx, by] = apply(Hi, x * s, y * s);
      const ps = Math.hypot(ax - bx, ay - by) * s;     // photo px per level-lv grey px
      const plv = Math.max(0, Math.min(P.levels.length - 1, Math.round(Math.log2(Math.max(ps, 1)))));
      // template: the photo warped into this camera picture around (x, y)
      const xi = Math.round(x), yi = Math.round(y);
      let k = 0, m = 0, bad = false;
      for (let dy = -T; dy <= T; dy++) for (let dx = -T; dx <= T; dx++) {
        const [qx, qy] = apply(Hi, (xi + dx) * s, (yi + dy) * s), v = P.sample(plv, qx, qy);
        if (v !== v) { bad = true; break; }
        tpl[k++] = v; m += v;
      }
      if (bad) continue;
      m /= n; let tv = 0;
      for (let i = 0; i < n; i++) { tpl[i] -= m; tv += tpl[i] * tpl[i]; }
      if (tv < n * 25) continue;                       // flat patch (sky, plain wall): nothing to match
      // search: best normalised correlation within +-R px
      let best = -2, bx2 = 0, by2 = 0; const sc = new Float32Array((2 * R + 1) ** 2);
      for (let oy = -R; oy <= R; oy++) for (let ox = -R; ox <= R; ox++) {
        let sum = 0, sum2 = 0, cr = 0, i = 0;
        for (let dy = -T; dy <= T; dy++) {
          const row = (yi + oy + dy) * w + xi + ox - T;
          for (let dx = 0; dx <= 2 * T; dx++, i++) { const v = d[row + dx]; sum += v; sum2 += v * v; cr += v * tpl[i]; }
        }
        const vv = sum2 - sum * sum / n, c = vv > 1 ? cr / Math.sqrt(vv * tv) : -1;
        sc[(oy + R) * (2 * R + 1) + ox + R] = c;
        if (c > best) { best = c; bx2 = ox; by2 = oy; }
      }
      if (best < 0.75 || Math.abs(bx2) === R || Math.abs(by2) === R) continue;
      // must be the one clear spot: the painted cobblestones repeat, and a square of them also fits one stone
      // further along (2 Dec close-up footage: the whole mural slid a stone or two). Reject if anything
      // away from the best spot fits almost as well.
      let second = -2;
      for (let oy = -R; oy <= R; oy++) for (let ox = -R; ox <= R; ox++) {
        if (Math.abs(ox - bx2) <= 2 && Math.abs(oy - by2) <= 2) continue;
        const c = sc[(oy + R) * (2 * R + 1) + ox + R]; if (c > second) second = c;
      }
      if (best - second < 0.1) continue;
      // sub-pixel: parabola through the neighbours
      const at = (ox, oy) => sc[(oy + R) * (2 * R + 1) + ox + R];
      const sub = (l, c, r) => { const dd = l - 2 * c + r; return dd < 0 ? 0.5 * (l - r) / dd : 0; };
      const fx = bx2 + sub(at(bx2 - 1, by2), best, at(bx2 + 1, by2)), fy = by2 + sub(at(bx2, by2 - 1), best, at(bx2, by2 + 1));
      from.push({ x: xi * s, y: yi * s }); to.push({ x: (xi + fx) * s, y: (yi + fy) * s });
      nccSum += best;
    }
    this.stats.found = from.length; this.stats.ncc = from.length ? +(nccSum / from.length).toFixed(2) : 0;
    if (from.length < 12) return null;
    // correction: the homography moving where we thought the squares were to where they really are
    if (!this.k) {
      this.k = new J.motion_model.homography2d(); this.model = new J.matrix_t(3, 3, J.F32_t | J.C1_t);
      this.mask = new J.matrix_t(MAX_USE, 1, J.U8_t | J.C1_t);
    }
    const prm = new J.ransac_params_t(4, 1.2 * s, 0.5, 0.99);
    if (!J.motion_estimator.ransac(prm, this.k, from, to, from.length, this.model, this.mask, 300)) return null;
    let inl = 0; for (let i = 0; i < from.length; i++) inl += this.mask.data[i];
    this.stats.inl = inl;
    if (inl < Math.max(10, from.length * 0.5)) return null;
    const md = this.model.data;
    return { C: [md[0], md[1], md[2], md[3], md[4], md[5], md[6], md[7], md[8]] };
  }

  _solve4(src, dst) {
    const A = [], b = [];
    for (let k = 0; k < 4; k++) {
      const [x, y] = src[k], [u, v] = dst[k];
      A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u);
      A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v);
    }
    for (let c = 0; c < 8; c++) {
      let p = c; for (let r = c + 1; r < 8; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
      if (Math.abs(A[p][c]) < 1e-12) return null;
      [A[c], A[p]] = [A[p], A[c]]; [b[c], b[p]] = [b[p], b[c]];
      for (let r = 0; r < 8; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let k = c; k < 8; k++) A[r][k] -= f * A[c][k]; b[r] -= f * b[c]; }
    }
    const h = b.map((v, i) => v / A[i][i]);
    return [h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], 1];
  }
}
