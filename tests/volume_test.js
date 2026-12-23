// MP3 volume (tools/volume.html): changing the loudness number and changing it back gives the same file, silent
// parts are left alone, and nothing gets so loud that it crackles. Run: node tests/volume_test.js
const fs = require("fs"), path = require("path"), assert = require("assert");
const html = fs.readFileSync(path.join(__dirname, "..", "tools", "volume.html"), "utf8"), m = { exports: {} };
const core = html.split("/* ---- core")[1].split("/* ---- end of core")[0];
new Function("module", core.slice(core.indexOf("*/") + 2))(m);
const V = m.exports;

function setBits(b, bit, n, v) { for (let i = 0; i < n; i++) { const k = bit + i, on = v >> n - 1 - i & 1; b[k >> 3] = b[k >> 3] & ~(128 >> (k & 7)) | (on ? 128 >> (k & 7) : 0); } }
function getBits(b, bit, n) { let v = 0; for (let i = 0; i < n; i++) v = v << 1 | b[bit + i >> 3] >> 7 - (bit + i & 7) & 1; return v; }
const LEN = 417, file = new Uint8Array(LEN * 4), at = [];
for (let f = 0; f < 4; f++) {                               // MPEG-1, 128 kbps, 44.1 kHz, stereo
  file.set([0xFF, 0xFB, 0x90, 0x00], f * LEN);
  for (let g = 0; g < 4; g++) {
    const bit = f * LEN * 8 + 32 + 20 + g * 59;
    if (f === 0 && g === 0) continue;                      // a silent part: length 0, loudness 0
    setBits(file, bit, 12, 300); setBits(file, bit + 21, 8, 150 + g); at.push([bit + 21, 150 + g]);
  }
}
const down = V.shift(file, -6);
assert.strictEqual(down.steps, -6);
at.forEach(([bit, v]) => assert.strictEqual(getBits(down.data, bit, 8), v - 6));
assert.strictEqual(getBits(down.data, 32 + 20 + 21, 8), 0, "silent part must stay as it is");
assert.deepStrictEqual(V.shift(down.data, 6).data, file, "up again = the same file");
assert.strictEqual(V.shift(file, 200).steps, 255 - 153, "stops at the edge, so it can be undone");
assert.throws(() => V.shift(new Uint8Array(5000), 1));
assert.deepStrictEqual(V.plan({ lufs: -9, peak: 1 }, -18), { steps: -6, held: false });
assert.deepStrictEqual(V.plan({ lufs: -24, peak: 0.7 }, -18), { steps: 2, held: true });
assert.deepStrictEqual(V.plan({ lufs: -24, peak: 1.2 }, -18), { steps: 0, held: true });
const tone = new Float32Array(48000 * 3).map((_, i) => Math.sin(2 * Math.PI * 997 * i / 48000));
assert(Math.abs(V.measure([tone, tone]).lufs) < 0.1, "BS.1770: a full 997 Hz tone on both speakers is 0 LUFS");
assert.strictEqual(V.measure([new Float32Array(48000)]).lufs, null);
console.log("RESULT: PASS");
