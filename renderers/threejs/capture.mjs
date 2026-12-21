// OddTown frame capture: drives renderers/threejs/player.html in a headless browser and writes exact PNG frames.
//
//   node renderers/threejs/capture.mjs --scene <scene.json> --out <frames dir> [--first 1] [--last N]
//        [--quality preview|fast|balanced|high (report label; the profile is in the scene file)] [--report report.json] [--browser auto|chrome|msedge|bundled]
//        [--max-minutes 30] [--min-free-gb 1.5]
//
// Exact frames: the player has no animation loop and no clock; frame N is drawn only by renderFrame(N) and saved before
// N+1 is asked for (adapted from the virtual-clock idea in open-3d-skills frame-capture, MIT, commit abb53d2, with the
// clock removed because OddTown's frames come from Bake v2, not from time). Unlike upstream, every page error, console
// error, failed request, HTTP error, lost WebGL context or blank frame stops the render with a non-zero exit.
// Stops also when free memory falls below --min-free-gb or the run passes --max-minutes (the owner's budget).
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir, stat } from 'node:fs/promises';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
                '.glb': 'model/gltf-binary', '.png': 'image/png', '.jpg': 'image/jpeg', '.ttf': 'font/ttf' };

function args(argv) {
  const a = { first: 1, last: 0, quality: 'preview', browser: 'auto', 'max-minutes': 30, 'min-free-gb': 1.5 };
  for (let i = 0; i < argv.length; i += 2) {
    if (!argv[i].startsWith('--')) throw new Error('unexpected argument ' + argv[i]);
    a[argv[i].slice(2)] = argv[i + 1];
  }
  for (const k of ['scene', 'out']) if (!a[k]) throw new Error('--' + k + ' is required');
  return a;
}

function serve() {                                           // repo files only, on 127.0.0.1, no directory listings
  const server = createServer(async (req, res) => {
    try {
      const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname).replace(/^\/+/, '');
      if (rel === 'favicon.ico') { res.writeHead(204).end(); return; }   // the browser asks on its own; not a scene file
      const file = path.resolve(ROOT, rel);
      if (!file.startsWith(ROOT + path.sep) || rel.split('/').includes('..')) { res.writeHead(403).end(); return; }
      const body = await readFile(file);
      res.writeHead(200, { 'content-type': TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream',
                           'cache-control': 'no-store' }).end(body);
    } catch { res.writeHead(404).end(); }
  });
  return new Promise((ok) => server.listen(0, '127.0.0.1', () => ok(server)));
}

async function launch(chromium, choice) {
  const opts = { headless: true, args: ['--enable-gpu', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'] };
  const tries = choice === 'auto' ? ['bundled', 'msedge', 'chrome'] : [choice];
  const errors = [];
  for (const t of tries) {
    try {
      if (t === 'bundled') {
        process.env.PLAYWRIGHT_BROWSERS_PATH ||= path.join(HERE, '.browsers');
        return { browser: await chromium.launch(opts), used: 'playwright chromium-headless-shell' };
      }
      return { browser: await chromium.launch({ ...opts, channel: t }), used: t };
    } catch (e) { errors.push(t + ': ' + String(e.message).split('\n')[0]); }
  }
  throw new Error('no usable browser (' + errors.join('; ') + '). Install one inside renderers/threejs: ' +
                  'npx playwright install chromium-headless-shell, or use --browser msedge on Windows.');
}

// RSS of this process and every process it started (the browser, its GPU and renderer processes), in MB. Linux only
// (/proc); elsewhere null. Under software WebGL the GPU process holds the "GPU" memory too, so a GPU-side leak shows here.
function treeRssMb() {
  if (process.platform !== 'linux') return null;
  const parent = new Map(), rss = new Map();
  for (const d of readdirSync('/proc')) {
    if (!/^\d+$/.test(d)) continue;
    try {
      const st = readFileSync(`/proc/${d}/status`, 'utf8');
      parent.set(+d, +(/PPid:\s+(\d+)/.exec(st)?.[1] || 0));
      rss.set(+d, +(/VmRSS:\s+(\d+)/.exec(st)?.[1] || 0));
    } catch { /* gone */ }
  }
  let total = 0;
  for (const pid of rss.keys()) {
    for (let p = pid, hops = 0; p && hops < 64; p = parent.get(p), hops++) {
      if (p === process.pid) { total += rss.get(pid); break; }
    }
  }
  return Math.round(total / 1024);
}

const median = (v) => { const s = [...v].sort((a, b) => a - b); return s.length ? s[Math.floor((s.length - 1) / 2)] : null; };
const pct = (v, p) => { const s = [...v].sort((a, b) => a - b); return s.length ? s[Math.min(s.length - 1, Math.ceil(p * s.length) - 1)] : null; };

async function main() {
  const a = args(process.argv.slice(2));
  const t0 = performance.now();
  const { chromium } = await import('playwright-core');
  const sceneFile = path.resolve(a.scene);
  if (!sceneFile.startsWith(ROOT + path.sep)) throw new Error('the scene file must be inside the repository');
  const sceneData = JSON.parse(await readFile(sceneFile, 'utf8'));
  const first = Number(a.first), last = Number(a.last) || sceneData.frame_count;
  if (!(first >= 1 && last >= first && last <= sceneData.frame_count)) throw new Error('bad frame range ' + first + '-' + last);
  await mkdir(a.out, { recursive: true });
  const report = { started: new Date().toISOString(), frames_asked: [first, last], quality: a.quality,
                   machine: { os: `${os.type()} ${os.release()} ${os.arch()}`, cpu: os.cpus()[0]?.model, cores: os.cpus().length,
                              ram_gb: +(os.totalmem() / 2 ** 30).toFixed(1) },
                   node: process.version, frames: [], errors: [], missing: sceneData.missing };
  const minFree = Number(a['min-free-gb']) * 2 ** 30, deadline = Date.now() + Number(a['max-minutes']) * 60000;
  const freeAtStart = os.freemem();
  let minFreeSeen = freeAtStart, rssPeak = 0, heapPeak = 0;
  const server = await serve();
  const { browser, used } = await launch(chromium, a.browser);
  report.browser = { used, version: browser.version() };
  const errors = report.errors;
  const finish = async (code) => {
    report.total_s = +((performance.now() - t0) / 1000).toFixed(3);
    report.min_free_ram_gb = +(minFreeSeen / 2 ** 30).toFixed(2);
    report.node_rss_peak_mb = Math.round(rssPeak / 2 ** 20);
    report.page_heap_peak_mb = Math.round(heapPeak);
    // browser + Node together, upper bound: how far the machine's free memory fell while rendering (other programs count too)
    report.combined_mem_drop_mb = Math.round((freeAtStart - minFreeSeen) / 2 ** 20);
    report.profile = report.scene?.render || null;
    const ms = report.frames.map((f) => f.render_ms), wall = report.frames.map((f) => f.wall_ms);
    report.render_ms = { median: median(ms), p90: pct(ms, 0.9) };
    report.frame_wall_ms = { median: median(wall), p90: pct(wall, 0.9) };
    report.completed = report.frames.length;
    report.ok = code === 0;
    if (a.report) await writeFile(a.report, JSON.stringify(report, null, 1));
    await browser.close().catch(() => {});
    server.close();
    process.exitCode = code;
  };
  try {
    // A WebGL context lost while the page starts (before frame 1) is retried once on a fresh page: CI's software WebGL
    // has lost it there now and then (never mid-render, never on the PC). A loss during frames still stops the render.
    let page = null, state = null;
    for (let attempt = 1; attempt <= 2; attempt++) {
      page = await browser.newPage({ viewport: { width: sceneData.width, height: sceneData.height }, deviceScaleFactor: 1 });
      page.on('pageerror', (e) => errors.push('page error: ' + e.message));
      // "Failed to load resource" is the browser's copy of an HTTP error without its address; the response handler below
      // records the same failure with the address, so only that one is kept (both still stop the render).
      page.on('console', (m) => { if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) errors.push('console: ' + m.text()); });
      page.on('requestfailed', (r) => errors.push('request failed: ' + r.url() + ' ' + (r.failure()?.errorText || '')));
      page.on('response', (r) => { if (r.status() >= 400) errors.push('HTTP ' + r.status() + ': ' + r.url()); });
      page.on('crash', () => errors.push('the browser page crashed'));
      const rel = path.relative(ROOT, sceneFile).split(path.sep).join('/');
      const url = `http://127.0.0.1:${server.address().port}/renderers/threejs/player.html?scene=${encodeURIComponent(rel)}&quality=${a.quality}`;
      await page.goto(url, { waitUntil: 'load' });
      await page.waitForFunction(() => window.oddtown && (window.oddtown.ready || window.oddtown.error), null,
                                 { timeout: 180000, polling: 100 });
      state = await page.evaluate(() => ({ ready: window.oddtown.ready, error: window.oddtown.error, info: window.oddtown.info,
                                           lost: !!(window.oddtown.error && /context lost/i.test(window.oddtown.error)) }));
      if (state.lost && attempt === 1) {
        (report.warnings = report.warnings || []).push('WebGL context lost while the page started; started it again once');
        errors.length = 0;
        await page.close().catch(() => {});
        continue;
      }
      break;
    }
    report.gl = state.info.gl;
    report.scene = state.info.scene;
    report.ready_s = +((performance.now() - t0) / 1000).toFixed(3);
    if (state.error || errors.length) throw new Error(state.error || errors[0]);
    if (state.info.gl?.software) (report.warnings = report.warnings || []).push('software rendering (' + state.info.gl.renderer + '): frame times describe the CPU, not a GPU');
    for (let n = first; n <= last; n++) {
      if (Date.now() > deadline) throw new Error(`stopped: the ${a['max-minutes']}-minute budget ran out at frame ${n}`);
      const free = os.freemem();
      minFreeSeen = Math.min(minFreeSeen, free);
      if (free < minFree) throw new Error(`stopped: free memory ${(free / 2 ** 30).toFixed(2)} GB is below ${a['min-free-gb']} GB`);
      const w0 = performance.now();
      const st = await page.evaluate((k) => window.oddtown.renderFrame(k), n);
      const b64 = await page.evaluate(() => window.oddtown.frameData());
      if (errors.length) throw new Error(errors[0]);
      const file = path.join(a.out, String(n).padStart(4, '0') + '.png');
      const png = Buffer.from(b64.slice(b64.indexOf(',') + 1), 'base64');
      await writeFile(file, png);
      if (st.heapMB) heapPeak = Math.max(heapPeak, st.heapMB);
      rssPeak = Math.max(rssPeak, process.memoryUsage().rss);
      const wall = performance.now() - w0;
      report.frames.push({ n, render_ms: +st.ms.toFixed(2), wall_ms: +wall.toFixed(2), calls: st.calls, triangles: st.triangles,
                           heap_mb: st.heapMB && +st.heapMB.toFixed(1), bytes: (await stat(file)).size,
                           shadow: st.shadow, sha256: createHash('sha256').update(png).digest('hex'), gpu: st.gpu,
                           free_mb: Math.round(free / 2 ** 20), tree_rss_mb: (n - first) % 5 === 0 || n === last ? treeRssMb() : undefined });
      if (n === first) report.first_frame_s = +((performance.now() - t0) / 1000).toFixed(3);
      if ((n - first) % 12 === 0 || n === last) console.log(`frame ${n}/${last}  ${st.ms.toFixed(1)} ms render, ${wall.toFixed(0)} ms with saving`);
    }
    await finish(0);
  } catch (e) {
    const why = String(e.message || e);
    if (!errors.includes(why)) errors.push(why);
    console.error('three.js capture stopped:\n  - ' + errors.slice(0, 5).join('\n  - ') +
                  (errors.length > 5 ? `\n  (${errors.length - 5} more in the report)` : ''));
    await finish(1);
  }
}

main().catch((e) => { console.error('three.js capture failed: ' + (e.message || e)); process.exitCode = 1; });
