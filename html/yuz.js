// OpenCV's face finder (Viola-Jones, haarcascade_frontalface_default) in plain JavaScript.
// It follows modules/objdetect/src/cascadedetect.cpp of OpenCV 4.9.0 (Apache License 2.0). The notice of that file:
/*M///////////////////////////////////////////////////////////////////////////////////////
//
//  IMPORTANT: READ BEFORE DOWNLOADING, COPYING, INSTALLING OR USING.
//
//  By downloading, copying, installing or using the software you agree to this license.
//  If you do not agree to this license, do not download, install,
//  copy or use the software.
//
//
//                           License Agreement
//                For Open Source Computer Vision Library
//
// Copyright (C) 2008-2013, Itseez Inc., all rights reserved.
// Third party copyrights are property of their respective owners.
//
// Redistribution and use in source and binary forms, with or without modification,
// are permitted provided that the following conditions are met:
//
//   * Redistribution's of source code must retain the above copyright notice,
//     this list of conditions and the following disclaimer.
//
//   * Redistribution's in binary form must reproduce the above copyright notice,
//     this list of conditions and the following disclaimer in the documentation
//     and/or other materials provided with the distribution.
//
//   * The name of Itseez Inc. may not be used to endorse or promote products
//     derived from this software without specific prior written permission.
//
// This software is provided by the copyright holders and contributors "as is" and
// any express or implied warranties, including, but not limited to, the implied
// warranties of merchantability and fitness for a particular purpose are disclaimed.
// In no event shall the copyright holders or contributors be liable for any direct,
// indirect, incidental, special, exemplary, or consequential damages
// (including, but not limited to, procurement of substitute goods or services;
// loss of use, data, or profits; or business interruption) however caused
// and on any theory of liability, whether in contract, strict liability,
// or tort (including negligence or otherwise) arising in any way out of
// the use of this software, even if advised of the possibility of such damage.
//
//M*/
// The JavaScript version: Copyright (c) 2026 Ogün Aydın, MIT License.
// model: { f: [[x, y, w, h, weight, ...] per feature], s: [[threshold, [feature, limit, left, right, ...]] per stage] }
function detectFace(model, gray, W, H, minSize = 30, minNeighbors = 5) {
  const N = 24, found = [];
  for (let scale = 1; ; scale *= 1.1) {
    const w = Math.round(W / scale), h = Math.round(H / scale);
    if (w < N || h < N) break;
    if (N * scale < minSize) continue;
    const S = w + 1, sum = new Int32Array(S * (h + 1)), sq = new Float64Array(S * (h + 1)), fx = W / w, fy = H / h;
    for (let y = 0; y < h; y++) {
      const v = Math.min(Math.max((y + 0.5) * fy - 0.5, 0), H - 1), y0 = v | 0, y1 = Math.min(y0 + 1, H - 1), b = Math.round((v - y0) * 256) / 256;
      let row = 0, rowSq = 0;
      for (let x = 0; x < w; x++) {
        const u = Math.min(Math.max((x + 0.5) * fx - 0.5, 0), W - 1), x0 = u | 0, x1 = Math.min(x0 + 1, W - 1), a = Math.round((u - x0) * 256) / 256;
        const p = Math.round((gray[y0 * W + x0] * (1 - a) + gray[y0 * W + x1] * a) * (1 - b) + (gray[y1 * W + x0] * (1 - a) + gray[y1 * W + x1] * a) * b);
        row += p; rowSq += p * p;
        const i = (y + 1) * S + x + 1; sum[i] = sum[i - S] + row; sq[i] = sq[i - S] + rowSq;
      }
    }
    const feats = model.f.map((f) => { const o = []; for (let i = 0; i < f.length; i += 5) { const a = f[i + 1] * S + f[i]; o.push(a, a + f[i + 2], a + f[i + 3] * S, a + f[i + 3] * S + f[i + 2], f[i + 4]); } return o; });
    const n0 = S + 1, n1 = n0 + 22, n2 = n0 + 22 * S, n3 = n2 + 22, area = 484, step = scale >= 2 ? 1 : 2;
    for (let y = 0; y + N < h; y += step) for (let x = 0; x + N < w; x += step) {
      const o = y * S + x, m = sum[o + n0] - sum[o + n1] - sum[o + n2] + sum[o + n3];
      const nf = area * (sq[o + n0] - sq[o + n1] - sq[o + n2] + sq[o + n3]) - m * m, norm = nf > 0 ? 1 / Math.sqrt(nf) : 1;
      let ok = nf > 0 && area * norm < 0.1;
      for (let s = 0; ok && s < model.s.length; s++) {
        const t = model.s[s][1]; let total = 0;
        for (let k = 0; k < t.length; k += 4) {
          const f = feats[t[k]]; let v = 0;
          for (let i = 0; i < f.length; i += 5) v += (sum[o + f[i]] - sum[o + f[i + 1]] - sum[o + f[i + 2]] + sum[o + f[i + 3]]) * f[i + 4];
          total += v * norm < t[k + 1] ? t[k + 2] : t[k + 3];
        }
        ok = total >= model.s[s][0];
        if (!ok && s === 0) x += step;          // like OpenCV: nothing here at all, so the next place is skipped too
      }
      if (ok) found.push([Math.round(x * scale), Math.round(y * scale), Math.round(N * scale), Math.round(N * scale)]);
    }
  }
  // Hits on the same place are joined; a face needs more than minNeighbors of them.
  const near = (a, b) => { const d = 0.1 * (Math.min(a[2], b[2]) + Math.min(a[3], b[3])); return Math.abs(a[0] - b[0]) <= d && Math.abs(a[1] - b[1]) <= d && Math.abs(a[0] + a[2] - b[0] - b[2]) <= d && Math.abs(a[1] + a[3] - b[1] - b[3]) <= d; };
  const groups = [], seen = found.map(() => false);
  found.forEach((_, i) => {
    if (seen[i]) return;
    const g = [], todo = [i]; seen[i] = true;
    while (todo.length) { const k = todo.pop(); g.push(found[k]); found.forEach((r, j) => { if (!seen[j] && near(found[k], r)) { seen[j] = true; todo.push(j); } }); }
    if (g.length > minNeighbors) groups.push([0, 1, 2, 3].map((c) => g.reduce((s, r) => s + r[c], 0) / g.length));
  });
  return groups.sort((a, b) => b[2] * b[3] - a[2] * a[3])[0] || null;
}
