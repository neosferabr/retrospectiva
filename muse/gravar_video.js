// Opcional (precisa de Node + playwright + ffmpeg): grava a retrospectiva.html em vídeo vertical 1080x1920.
// uso: node muse/gravar_video.js retrospectiva.html retrospectiva.mp4 
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const fs = require("fs"), path = require("path");
(async () => {
  const [ent, sai = "retrospectiva.mp4"] = process.argv.slice(2);
  const tmp = fs.mkdtempSync(path.join(require("os").tmpdir(), "retro-"));
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 540, height: 960 },
    recordVideo: { dir: tmp, size: { width: 1080, height: 1920 } } });
  const p = await ctx.newPage();
  await p.goto("file://" + path.resolve(ent) + "?v=1");
  await p.waitForSelector("body[data-fim]", { timeout: 10 * 60 * 1000 });
  await p.waitForTimeout(1500);
  await ctx.close(); await b.close();
  const webm = fs.readdirSync(tmp).find(f => f.endsWith(".webm"));
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", path.join(tmp, webm), "-c:v", "libx264", "-pix_fmt", "yuv420p", sai]);
  console.log(`vídeo -> ${sai}`);
})();
