// Render teaser.html frame by frame and encode it.
//   NODE_PATH=$(npm root -g) node render.js [out.mp4]
// Each frame is drawn at 2x (3840x2160, no MSAA) by window.render(t), screenshotted, and scaled to 1920x1080 with
// lanczos (supersampling). Frames go to a near-lossless intermediate first, then to the final H.264 (yuv420p), so the
// final encode can be redone without re-rendering:  node render.js --encode-only
// Options (env): SS=2 (supersample factor), TARGET_MB=19 (final file size), FROM=0 TO=<frames> (partial render), POSTER_T=50.0
// WebGL runs on lavapipe with all CPU threads when the sandbox provides it (much faster than SwiftShader).
process.env.CHROMIUM_WEBGL_RENDERER = process.env.CHROMIUM_WEBGL_RENDERER || 'lavapipe';
process.env.CHROMIUM_LAVAPIPE_THREADS = process.env.CHROMIUM_LAVAPIPE_THREADS || 'auto';
const {chromium} = require('playwright');
const {spawn, spawnSync} = require('child_process');
const path = require('path'), fs = require('fs');

const args = process.argv.slice(2);
const encodeOnly = args.includes('--encode-only');
const out = args.find(a => a.endsWith('.mp4')) || path.join(__dirname, 'teaser.mp4');
const mid = process.env.MID || path.join(require('os').tmpdir(), 'teaser_intermediate.mkv');
const poster = path.join(__dirname, 'poster.png');
const SS = +(process.env.SS || 2), TARGET_MB = +(process.env.TARGET_MB || 19), POSTER_T = +(process.env.POSTER_T || 50.0), fps = 30;

function encodeFinal() {
  // two-pass H.264 aimed at a file size (default 19 MB), from the intermediate
  const dur = +spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mid]).stdout.toString();
  const kbps = Math.floor(TARGET_MB * 8e3 / dur * 0.97), log = path.join(require('os').tmpdir(), 'teaser2pass');
  const common = ['-y', '-v', 'error', '-i', mid, '-c:v', 'libx264', '-preset', 'slow', '-b:v', kbps + 'k', '-maxrate', Math.round(kbps * 1.6) + 'k',
    '-bufsize', Math.round(kbps * 3) + 'k', '-pix_fmt', 'yuv420p', '-passlogfile', log, '-an'];
  for (const [pass, dst] of [['1', '/dev/null'], ['2', out]]) {
    const r = spawnSync('ffmpeg', [...common, '-pass', pass, ...(pass === '1' ? ['-f', 'mp4'] : ['-movflags', '+faststart']), dst], {stdio: 'inherit'});
    if (r.status) throw new Error('final encode failed (pass ' + pass + ')');
  }
  console.log('wrote', out, (fs.statSync(out).size / 1e6).toFixed(1), 'MB at', kbps, 'kb/s');
}

(async () => {
  if (encodeOnly) return encodeFinal();
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 1920, height: 1080}, deviceScaleFactor: SS});
  p.on('pageerror', e => { console.error('page error:', e.message); process.exit(1); });
  await p.goto('file://' + path.join(__dirname, 'teaser.html') + '?frame=1&aa=0');
  await p.waitForFunction('window.ready===true', null, {timeout: 120000});
  const dur = await p.evaluate('window.DUR');
  const n = Math.round(dur * fps), from = +(process.env.FROM || 0), to = Math.min(n, +(process.env.TO || n));
  // near-lossless intermediate at 1920x1080, scaled down from the supersampled screenshots with lanczos
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
    '-vf', 'scale=1920:1080:flags=lanczos', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '6', '-pix_fmt', 'yuv444p', mid],
    {stdio: ['pipe', 'inherit', 'inherit']});
  const t0 = Date.now();
  for (let f = from; f < to; f++) {
    await p.evaluate(t => window.render(t), f / fps);
    const buf = await p.screenshot({type: 'png'});
    if (f === Math.round(POSTER_T * fps)) fs.writeFileSync(poster + '.ss.png', buf);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 60 === 0) { const el = (Date.now() - t0) / 1000, done = f - from + 1; console.log(`frame ${f}/${to}  ${(el / done).toFixed(2)} s/frame  eta ${((to - f) * el / done / 60).toFixed(1)} min`); }
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
  if (fs.existsSync(poster + '.ss.png')) {
    spawnSync('ffmpeg', ['-y', '-v', 'error', '-i', poster + '.ss.png', '-vf', 'scale=1920:1080:flags=lanczos', poster], {stdio: 'inherit'});
    fs.unlinkSync(poster + '.ss.png'); console.log('wrote', poster);
  }
  if (from === 0 && to === n) encodeFinal(); else console.log('partial render in', mid);
})();
