// Runs the device code on real MicroPython, with the hardware faked.
//   cd tests && npm install && npm test
// Also draws the screens to docs/*.png.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { loadMicroPython } from '@micropython/micropython-webassembly-pyscript/micropython.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.dirname(here);
const mp = await loadMicroPython({ heapsize: 512 * 1024, linebuffer: true });

const copy = (from, to) => mp.FS.writeFile(to, fs.readFileSync(from));
mp.FS.mkdir('/app');
for (const name of fs.readdirSync(path.join(root, 'device')))
  if (/\.(py|bin|json)$/.test(name) && !['secrets.py', 'state.json'].includes(name))
    copy(path.join(root, 'device', name), '/app/' + name);
copy(path.join(here, 'fakes.py'), '/app/fakes.py');
copy(path.join(here, 'test_app.py'), '/app/test_app.py');

try {
  mp.runPython('import os, sys\nos.chdir("/app")\nsys.path.insert(0, "/app")\nimport test_app');
} catch (e) {
  console.error(String(e));
  process.exit(1);
}

function png(raw, w, h, scale) {
  const rows = Buffer.alloc((w * scale * 3 + 1) * h * scale);
  let o = 0;
  for (let y = 0; y < h * scale; y++) {
    rows[o++] = 0;
    for (let x = 0; x < w * scale; x++) {
      const i = (Math.floor(y / scale) * w + Math.floor(x / scale)) * 2;
      const c = raw[i] << 8 | raw[i + 1]; // the byte order the LCD receives
      rows[o++] = (c >> 11) * 255 / 31;
      rows[o++] = (c >> 5 & 63) * 255 / 63;
      rows[o++] = (c & 31) * 255 / 31;
    }
  }
  const chunk = (type, data) => {
    const body = Buffer.concat([Buffer.from(type), data]);
    const out = Buffer.alloc(body.length + 8);
    out.writeUInt32BE(data.length, 0);
    body.copy(out, 4);
    out.writeUInt32BE(zlib.crc32(body), body.length + 4);
    return out;
  };
  const head = Buffer.alloc(13);
  head.writeUInt32BE(w * scale, 0);
  head.writeUInt32BE(h * scale, 4);
  head.set([8, 2, 0, 0, 0], 8);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk('IHDR', head), chunk('IDAT', zlib.deflateSync(rows)), chunk('IEND', Buffer.alloc(0))]);
}

for (const name of mp.FS.readdir('/app').filter((n) => n.endsWith('.raw')))
  fs.writeFileSync(path.join(root, 'docs', name.replace('.raw', '.png')),
    png(mp.FS.readFile('/app/' + name), 240, 135, 2));
