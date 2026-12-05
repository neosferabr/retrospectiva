// Opcional (precisa de Node + playwright + ffmpeg): grava a retrospectiva.html em vídeo vertical 1080x1920.
// uso: node muse/gravar_video.js retrospectiva.html retrospectiva.mp4 [segundos_por_slide=4]
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const fs = require("fs"), path = require("path");
(async () => {
  const [ent, sai = "retrospectiva.mp4", seg = "4"] = process.argv.slice(2);
  const tmp = fs.mkdtempSync(path.join(require("os").tmpdir(), "retro-"));
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 540, height: 960 },
    recordVideo: { dir: tmp, size: { width: 1080, height: 1920 } } });
  const p = await ctx.newPage();
  await p.goto("file://" + path.resolve(ent));
  await p.addStyleTag({ content: "html{scroll-snap-type:none!important}" });
  const n = await p.locator("section.s").count();
  for (let i = 0; i < n; i++) {
    await p.evaluate(i => document.querySelectorAll("section.s")[i].scrollIntoView({ behavior: "smooth" }), i);
    await p.waitForTimeout(+seg * 1000);
  }
  await ctx.close(); await b.close();
  const webm = fs.readdirSync(tmp).find(f => f.endsWith(".webm"));
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", path.join(tmp, webm), "-c:v", "libx264", "-pix_fmt", "yuv420p", sai]);
  console.log(`${n} slides -> ${sai}`);
})();
