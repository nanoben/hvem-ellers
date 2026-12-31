"use strict";
/* ---------- QR-kode (bytes, niveau M, version 1–6). Laves her, så ingen fremmed tjeneste er med ---------- */
function lavQR(tekst) {
  const b = Array.from(new TextEncoder().encode(tekst));
  // [bytes i alt til data, fejlretning pr. blok, antal blokke]
  const V = [null, [16, 10, 1], [28, 16, 1], [44, 26, 1], [64, 18, 2], [86, 24, 2], [108, 16, 4]];
  const v = V.findIndex((x, i) => i && b.length + 2 <= x[0]);
  if (v < 1) throw new Error("Adressen er for lang til QR-koden");
  const [antal, ecn, blokke] = V[v], n = 17 + 4 * v;
  const bits = []; const put = (x, l) => { for (let i = l - 1; i >= 0; i--) bits.push(x >> i & 1); };
  put(4, 4); put(b.length, 8); b.forEach(x => put(x, 8)); put(0, Math.min(4, antal * 8 - bits.length));
  while (bits.length % 8) bits.push(0);
  const d = []; for (let i = 0; i < bits.length; i += 8) d.push(parseInt(bits.slice(i, i + 8).join(""), 2));
  for (let i = 0; d.length < antal; i++) d.push(i % 2 ? 17 : 236);
  const EXP = [], LOG = []; for (let i = 0, x = 1; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x > 255) x ^= 285; }
  const gange = (x, y) => x && y ? EXP[(LOG[x] + LOG[y]) % 255] : 0;
  let gen = [1]; for (let i = 0; i < ecn; i++) { const ny = gen.concat(0); gen.forEach((g, j) => { ny[j + 1] ^= gange(g, EXP[i]); }); gen = ny; }
  const ec = data => { const r = data.concat(Array(ecn).fill(0)); for (let i = 0; i < data.length; i++) { const f = r[i]; if (f) gen.forEach((g, j) => { r[i + j] ^= gange(g, f); }); } return r.slice(data.length); };
  const kort = Math.floor(antal / blokke), lange = antal % blokke, D = []; let p = 0;
  for (let i = 0; i < blokke; i++) { const l = kort + (i >= blokke - lange ? 1 : 0); D.push(d.slice(p, p + l)); p += l; }
  const E = D.map(ec), ud = [];
  for (let i = 0; i <= kort; i++) D.forEach(x => { if (i < x.length) ud.push(x[i]); });
  for (let i = 0; i < ecn; i++) E.forEach(x => ud.push(x[i]));
  const M = Array.from({ length: n }, () => Array(n).fill(0)), F = Array.from({ length: n }, () => Array(n).fill(false));
  const saet = (y, x, w) => { if (y >= 0 && x >= 0 && y < n && x < n) { M[y][x] = w ? 1 : 0; F[y][x] = true; } };
  const finder = (y, x) => { for (let i = -1; i <= 7; i++) for (let j = -1; j <= 7; j++) saet(y + i, x + j, i >= 0 && i <= 6 && j >= 0 && j <= 6 && (i % 6 === 0 || j % 6 === 0 || (i > 1 && i < 5 && j > 1 && j < 5))); };
  finder(0, 0); finder(0, n - 7); finder(n - 7, 0);
  for (let i = 8; i < n - 8; i++) { saet(6, i, i % 2 === 0); saet(i, 6, i % 2 === 0); }
  if (v > 1) for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) saet(n - 7 + i, n - 7 + j, Math.max(Math.abs(i), Math.abs(j)) !== 1);
  const format = maske => {
    const f = 0 << 3 | maske; let r = f << 10;               // niveau M = 00
    for (let i = 14; i >= 10; i--) if (r >> i & 1) r ^= 0x537 << (i - 10);
    const x = (f << 10 | r) ^ 0x5412, bit = i => x >> i & 1;
    for (let i = 0; i <= 5; i++) saet(i, 8, bit(i));
    saet(7, 8, bit(6)); saet(8, 8, bit(7)); saet(8, 7, bit(8));
    for (let i = 9; i < 15; i++) saet(8, 14 - i, bit(i));
    for (let i = 0; i < 8; i++) saet(8, n - 1 - i, bit(i));
    for (let i = 8; i < 15; i++) saet(n - 15 + i, 8, bit(i));
    saet(n - 8, 8, 1);
  };
  format(0);
  let k = 0;
  for (let h = n - 1; h > 0; h -= 2) { if (h === 6) h = 5;
    for (let t = 0; t < n; t++) for (let j = 0; j < 2; j++) { const x = h - j, y = (h + 1 & 2) === 0 ? n - 1 - t : t; if (!F[y][x]) { M[y][x] = k < ud.length * 8 ? ud[k >> 3] >> (7 - (k & 7)) & 1 : 0; k++; } } }
  const MASKER = [(y, x) => (y + x) % 2, y => y % 2, (y, x) => x % 3, (y, x) => (y + x) % 3, (y, x) => (Math.floor(y / 2) + Math.floor(x / 3)) % 2, (y, x) => y * x % 2 + y * x % 3, (y, x) => (y * x % 2 + y * x % 3) % 2, (y, x) => ((y + x) % 2 + y * x % 3) % 2];
  const vend = m => { for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!F[y][x] && !MASKER[m](y, x)) M[y][x] ^= 1; };
  const straf = () => {
    let s = 0, sorte = 0;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { sorte += M[y][x]; if (y && x && M[y][x] === M[y - 1][x] && M[y][x] === M[y][x - 1] && M[y][x] === M[y - 1][x - 1]) s += 3; }
    const linje = l => { let t = 1; for (let i = 1; i <= n; i++) { if (i < n && l[i] === l[i - 1]) t++; else { if (t >= 5) s += t - 2; t = 1; } } const u = l.join(""); for (const m of ["10111010000", "00001011101"]) for (let i = u.indexOf(m); i >= 0; i = u.indexOf(m, i + 1)) s += 40; };
    for (let y = 0; y < n; y++) { linje(M[y]); linje(M.map(r => r[y])); }
    return s + Math.floor(Math.abs(sorte * 20 - n * n * 10) / (n * n)) * 10;
  };
  let bedst = 0, mindst = Infinity;
  for (let m = 0; m < 8; m++) { format(m); vend(m); const s = straf(); if (s < mindst) { mindst = s; bedst = m; } vend(m); }
  format(bedst); vend(bedst);
  return M;
}
function tegnQR(tekst) {
  const M = lavQR(tekst), n = M.length + 8, NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg"), hvid = document.createElementNS(NS, "rect"), sort = document.createElementNS(NS, "path");
  svg.setAttribute("viewBox", "0 0 " + n + " " + n); svg.setAttribute("class", "qr"); svg.setAttribute("role", "img"); svg.setAttribute("aria-label", "QR-kode"); svg.setAttribute("shape-rendering", "crispEdges");
  hvid.setAttribute("width", n); hvid.setAttribute("height", n); hvid.setAttribute("fill", "#fff");
  sort.setAttribute("d", M.map((r, y) => r.map((w, x) => w ? "M" + (x + 4) + " " + (y + 4) + "h1v1h-1z" : "").join("")).join("")); sort.setAttribute("fill", "#000");
  svg.append(hvid, sort);
  return svg;
}
