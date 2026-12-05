"""HTML final: um player de stories verticais (9:16) no estilo Wrapped. Um arquivo, sem dependências, offline.

Cada slide ganha seu gráfico (rosca, barras, relógio, bolhas...) montado no navegador a partir dos números do `stats`.
Nada aqui presume assunto: o visual muda por tipo de slide, e os textos vêm dos dados da pessoa.
"""
from __future__ import annotations

import json
from html import escape

CSS = r"""
*{box-sizing:border-box;margin:0}html,body{height:100%;background:#0b0a10;overflow:hidden;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-tap-highlight-color:transparent}
body{display:grid;place-items:center}
.bgblur{position:fixed;inset:-10%;filter:blur(60px) saturate(1.4);opacity:.55;transition:background 1s}
.f{position:relative;width:min(100vw,calc(100vh*9/16));height:min(100vh,calc(100vw*16/9));container-type:size;overflow:hidden;border-radius:2.4cqw;box-shadow:0 30px 80px #000a;user-select:none;touch-action:pan-y}
@media(max-aspect-ratio:9/16),(max-width:560px){.f{border-radius:0}}
.sl{position:absolute;inset:0;padding:15cqw 8cqw 9cqw;display:flex;flex-direction:column;justify-content:center;gap:3.2cqw;color:var(--fg);background:var(--bg);opacity:0;visibility:hidden;transition:opacity .45s,visibility .45s;overflow:hidden}
.sl.on{opacity:1;visibility:visible}
.sl::before{content:"";position:absolute;inset:0;background:radial-gradient(120% 70% at 85% 8%,var(--ac) 0,transparent 55%);opacity:.28;pointer-events:none}
.sl::after{content:"";position:absolute;inset:0;pointer-events:none;opacity:.07;mix-blend-mode:overlay;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence baseFrequency='.9' numOctaves='2'/></filter><rect width='160' height='160' filter='url(%23n)'/></svg>")}
.sl>*{position:relative;z-index:1}
.kick{font:700 3.2cqw ui-monospace,Menlo,monospace;letter-spacing:.16em;text-transform:uppercase;opacity:.85}
.big{font:900 var(--ns,34cqw)/.86 "Arial Black","Helvetica Neue",Impact,system-ui,sans-serif;letter-spacing:-.06em;color:var(--ac);text-shadow:.8cqw .8cqw 0 #0003;word-break:break-word}
.tit{font:900 var(--ts,9.4cqw)/.96 "Arial Black","Helvetica Neue",Impact,system-ui,sans-serif;letter-spacing:-.04em;overflow-wrap:anywhere;hyphens:auto}
.txt{font-size:4.5cqw;line-height:1.35;opacity:.92;max-width:34em}.apo{font-size:3.3cqw;line-height:1.35;opacity:.7}
.chart{width:100%;display:block}
.bar,.pop,.up,.sld,.zoom{opacity:0}
.on .up{animation:up .7s cubic-bezier(.2,.9,.2,1) both;animation-delay:calc(var(--d,0)*1s)}
.on .zoom{animation:zoom .9s cubic-bezier(.2,1.4,.3,1) both;animation-delay:calc(var(--d,0)*1s)}
.on .sld{animation:sld .7s cubic-bezier(.2,.9,.2,1) both;animation-delay:calc(var(--d,0)*1s)}
.on .pop{animation:pop .6s cubic-bezier(.2,1.6,.4,1) both;animation-delay:calc(var(--d,0)*1s)}
.on .bar{animation:grow .8s cubic-bezier(.2,.9,.2,1) both;animation-delay:calc(var(--d,0)*1s);transform-origin:50% 100%;transform-box:fill-box}
@keyframes up{from{opacity:0;transform:translateY(8cqw)}to{opacity:1;transform:none}}
@keyframes zoom{from{opacity:0;transform:scale(1.9) rotate(-6deg)}to{opacity:1;transform:none}}
@keyframes sld{from{opacity:0;transform:translateX(-14cqw)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0;transform:scale(0)}to{opacity:1;transform:scale(1)}}
@keyframes grow{from{opacity:1;transform:scaleY(0)}to{opacity:1;transform:scaleY(1)}}
@keyframes seg{from{stroke-dasharray:0 100}}
@keyframes spin{to{transform:rotate(360deg)}}@keyframes mq{to{transform:translateX(-50%)}}
@keyframes flo{50%{transform:translateY(-2.4cqw) rotate(4deg)}}
.on .seg{animation:seg 1.1s cubic-bezier(.3,.8,.2,1) both;animation-delay:calc(var(--d,0)*1s)}
.on .spoke{animation:grow .6s cubic-bezier(.2,.9,.2,1) both;animation-delay:calc(var(--d,0)*1s);transform-origin:center;transform-box:fill-box}
.mq{display:flex;width:max-content;gap:3cqw;font:900 7cqw/1.1 "Arial Black",Impact,sans-serif;letter-spacing:-.03em;text-transform:uppercase;white-space:nowrap;animation:mq 22s linear infinite}
.mq.r{animation-direction:reverse;opacity:.5;animation-duration:30s}.mqw{overflow:hidden;margin:0 -8cqw}
.mq span{color:transparent;-webkit-text-stroke:.35cqw var(--fg)}.mq span:nth-child(3n){color:var(--ac);-webkit-text-stroke:0}
.sh{position:absolute!important;border-radius:50%;background:var(--ac);opacity:.18;animation:flo 6s ease-in-out infinite;z-index:0!important}
.leg{display:flex;flex-wrap:wrap;gap:2cqw 3cqw;font-size:3.6cqw;font-weight:700}.leg i{display:inline-block;width:3cqw;height:3cqw;border-radius:50%;margin-right:1.4cqw;vertical-align:-.3cqw}
.row{display:grid;grid-template-columns:30cqw 1fr 12cqw;gap:2cqw;align-items:center;font-size:3.5cqw;font-weight:700;margin:1.1cqw 0}
.row .t{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.row .tr{height:3.6cqw;background:#fff3;border-radius:2cqw;overflow:hidden}.row .fl{height:100%;background:var(--ac);border-radius:2cqw;transform-origin:left;transform:scaleX(0)}
.on .dfl{animation:fy .7s cubic-bezier(.2,.9,.2,1) both;animation-delay:calc(var(--d,0)*1s)}@keyframes fy{to{transform:scaleY(1)}}
.on .row .fl{animation:fx 1s cubic-bezier(.2,.9,.2,1) both;animation-delay:calc(var(--d,0)*1s)}@keyframes fx{to{transform:scaleX(1)}}
.row .v{text-align:right;font-variant-numeric:tabular-nums}
.chips{display:flex;flex-wrap:wrap;gap:1.8cqw}.chip{padding:1.3cqw 3cqw;border-radius:9cqw;background:#fff2;border:.35cqw solid #fff5;font-weight:700;font-size:3.6cqw}
.card{background:#fff;color:#1C1A24;border-radius:5cqw;padding:7cqw;display:flex;flex-direction:column;gap:3cqw;transform:rotate(-2.5deg);box-shadow:0 3cqw 0 var(--ac),0 6cqw 8cqw #0006}
.on .card{animation:zoom .9s cubic-bezier(.2,1.4,.3,1) both}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:2.4cqw}.tile{background:#fff2;border-radius:3.4cqw;padding:3.4cqw;border:.35cqw solid #fff4}.tile b{display:block;font:900 8cqw/1 "Arial Black",Impact,sans-serif;color:var(--ac);overflow-wrap:anywhere}.tile span{font-size:3.2cqw;opacity:.85}
.prog{position:absolute;top:3.2cqw;left:3cqw;right:3cqw;display:flex;gap:1cqw;z-index:9}.prog i{flex:1;height:.9cqw;background:#fff5;border-radius:1cqw;overflow:hidden;mix-blend-mode:normal}.prog b{display:block;height:100%;width:0;background:#fff}
.nav{position:absolute;inset:0;display:flex;z-index:8}.nav div{flex:1}.nav div:first-child{flex:.35}
.hud{position:absolute;bottom:3cqw;left:0;right:0;text-align:center;font:600 2.6cqw ui-monospace,Menlo,monospace;color:#fff;opacity:.5;z-index:9;pointer-events:none;letter-spacing:.08em}
.btn{position:absolute;top:6.6cqw;right:3.4cqw;z-index:10;border:0;background:#0006;color:#fff;border-radius:9cqw;padding:1.2cqw 3cqw;font:700 2.8cqw ui-monospace,Menlo,monospace;cursor:pointer}
.vid .hud,.vid .btn,.vid .share{display:none}
.share{position:absolute;left:50%;transform:translateX(-50%);bottom:8cqw;z-index:10;border:0;background:#fff;color:#1C1A24;border-radius:9cqw;padding:2.6cqw 6cqw;font:900 4cqw system-ui,sans-serif;cursor:pointer;box-shadow:0 1.5cqw 0 #0005;display:none}.share.on{display:block;animation:up .6s 1.2s both}
@media(prefers-reduced-motion:reduce){.sl *{animation-duration:.01s!important;animation-delay:0s!important}.mq{animation:none}}
"""

JS = r"""
const D=__DATA__, DUR=6000;
const $=s=>document.querySelector(s), E=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const PAL=[["linear-gradient(160deg,#5A3CF0,#B0289E 70%,#FF2E93)","#fff","#FFE600"],["#FFE600","#1C1A24","#FF2E93"],
["linear-gradient(170deg,#0E9F6E,#063D2C)","#fff","#FFE600"],["linear-gradient(160deg,#1C1A24,#40207d)","#fff","#FF7A1A"],
["linear-gradient(160deg,#FF2E93,#FF7A1A)","#fff","#FFE600"],["linear-gradient(170deg,#14B8FF,#5A3CF0)","#fff","#FFE600"],
["#F2F1EE","#1C1A24","#5A3CF0"],["linear-gradient(160deg,#FF7A1A,#FFE600)","#1C1A24","#5A3CF0"]];
const fmt=n=>Number(n).toLocaleString("pt-BR");
const dly=(i,s=.12,b=.25)=>`style="--d:${(b+i*s).toFixed(2)}"`;
function tsize(t){const n=String(t).length;return n>34?5.4:n>24?6.6:n>16?8:n>10?9.4:11}
function ns(t){const n=String(t).length;return n>=8?15:n>=6?20:n>=5?25:n>=4?30:34}
function head(d,big){return `<div class="kick up" ${dly(0,0,.05)}>${E(d.kicker)}</div>`+(big?`<div class="big zoom" style="--ns:${ns(d.destaque)}cqw;--d:.15" ${/^[\d.,%]+$/.test(d.destaque)?`data-n="${E(d.destaque)}"`:''}>${E(d.destaque)}</div>`:'')+`<div class="tit up" ${dly(0,0,.4)} style="--ts:${tsize(d.titulo)}cqw;--d:.4">${E(d.titulo)}</div>`}
function foot(d){return `<div class="txt up" style="--d:.6">${E(d.texto)}</div>`+(d.apoio?`<div class="apo up" style="--d:.75">${E(d.apoio)}</div>`:'')}
function shapes(i){const r=[[60,-8,50],[-14,70,40],[70,64,34]][i%3];return `<div class="sh" style="width:${r[2]}cqw;height:${r[2]}cqw;left:${r[0]}cqw;top:${r[1]}cqw"></div>`}
const cols=["var(--ac)","#fff","#fff9","#fff5","#fff3"];
function donut(rows){let acc=0;const tot=rows.reduce((a,r)=>a+r[1],0);const segs=rows.slice(0,5).map((r,i)=>{const p=100*r[1]/tot;const s=`<circle class="seg" ${dly(i,.2,.3)} cx="50" cy="50" r="38" fill="none" stroke="${cols[i]}" stroke-width="15" pathLength="100" stroke-dasharray="${Math.max(p-.8,.1)} ${100-Math.max(p-.8,.1)}" stroke-dashoffset="${-acc}" transform="rotate(-90 50 50)"/>`;acc+=p;return s}).join("");
 return `<svg class="chart" viewBox="0 0 100 100" style="max-width:74cqw;margin:0 auto">${segs}</svg>`}
function legend(rows){return `<div class="leg">`+rows.slice(0,5).map((r,i)=>`<span class="up" ${dly(i,.1,.9)}><i style="background:${cols[i]}"></i>${E(r[0])} ${E(r[2]||r[1])}</span>`).join("")+`</div>`}
function bars(rows){const mx=Math.max(...rows.map(r=>r[1])),n=rows.length,w=100/n,pk=rows.findIndex(r=>r[1]===mx);
 const b=rows.map((r,i)=>{const h=Math.max(2,64*r[1]/mx),x=i*w+w*.12;return `<rect class="bar" ${dly(i,.05,.3)} x="${x}" y="${78-h}" width="${w*.76}" height="${h}" rx="1.4" fill="${i===pk?'var(--ac)':'#fff'}" fill-opacity="${i===pk?1:.55}"/><text x="${x+w*.38}" y="86" font-size="3.4" fill="currentColor" opacity=".8" text-anchor="middle" font-weight="700">${E(r[0].split(" ")[0].slice(0,3))}</text>`}).join("");
 const px=pk*w+w*.5;return `<svg class="chart" viewBox="0 0 100 92">${b}<g class="pop" ${dly(0,0,1.3)} style="transform-origin:${px}px 8px;--d:1.3"><rect x="${Math.min(Math.max(px-12,0),76)}" y="1" width="24" height="9" rx="4.5" fill="var(--ac)"/><text x="${Math.min(Math.max(px-12,0),76)+12}" y="7.2" font-size="5" text-anchor="middle" font-weight="900" fill="#1C1A24">${fmt(mx)}</text></g></svg>`}
function clock(h){const mx=Math.max(...h,1),pk=h.indexOf(Math.max(...h));return `<svg class="chart" viewBox="-60 -60 120 120" style="max-width:78cqw;margin:0 auto">`+h.map((v,i)=>{const a=i/24*Math.PI*2-Math.PI/2,r0=17,r1=17+Math.max(1.5,v/mx*40);return `<line class="spoke" ${dly(i,.04,.3)} x1="${(Math.cos(a)*r0).toFixed(2)}" y1="${(Math.sin(a)*r0).toFixed(2)}" x2="${(Math.cos(a)*r1).toFixed(2)}" y2="${(Math.sin(a)*r1).toFixed(2)}" stroke="${i===pk?'var(--ac)':'#fff'}" stroke-opacity="${i===pk?1:.6}" stroke-width="3.4" stroke-linecap="round"/>`}).join("")+`<text y="2" text-anchor="middle" font-size="9" font-weight="900" fill="currentColor">${pk}h</text><text y="9" text-anchor="middle" font-size="3.4" fill="currentColor" opacity=".7">pico</text></svg>`}
function days(v,n){const mx=Math.max(...v,1),pk=v.indexOf(Math.max(...v));return `<div style="display:flex;gap:2cqw;align-items:flex-end;height:20cqw">`+v.map((x,i)=>`<div style="flex:1;text-align:center;font-size:2.8cqw;font-weight:700"><div class="dfl" style="--d:${(.9+i*.06).toFixed(2)};height:${Math.max(6,16*x/mx)}cqw;background:${i===pk?'var(--ac)':'#fff6'};border-radius:1.4cqw;transform-origin:bottom;transform:scaleY(0)"></div>${E(n[i].slice(0,3))}</div>`).join("")+`</div>`}
function pack(rows){const mx=Math.max(...rows.map(r=>r[1])),R=rows.slice(0,9).map(r=>({n:r[0],v:r[1],r:0}));const k=Math.sqrt(1400/R.reduce((a,c)=>a+c.v,0)/Math.PI)*1;R.forEach(c=>c.r=Math.sqrt(c.v)*k*1.55);const P=[];
 R.forEach(c=>{let t=0,ok=false;while(!ok&&t<4000){const a=t*.35,d=t*.02,x=Math.cos(a)*d,y=Math.sin(a)*d*.9;ok=P.every(p=>Math.hypot(p.x-x,p.y-y)>=p.r+c.r+.8);if(ok){c.x=x;c.y=y;P.push(c)}t++}});
 const xs=P.flatMap(p=>[p.x-p.r,p.x+p.r]),ys=P.flatMap(p=>[p.y-p.r,p.y+p.r]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
 return `<svg class="chart" viewBox="${x0-1} ${y0-1} ${x1-x0+2} ${y1-y0+2}" style="max-height:62cqw">`+P.map((p,i)=>`<g class="pop" ${dly(i,.12,.4)} style="transform-origin:${p.x}px ${p.y}px"><circle cx="${p.x}" cy="${p.y}" r="${p.r}" fill="${i===0?'var(--ac)':'#fff'}" fill-opacity="${i===0?1:Math.max(.2,.7-i*.07)}"/>${p.r>7.5?`<text x="${p.x}" y="${p.y+1.2}" text-anchor="middle" font-size="${Math.min(4.6,p.r*.5)}" font-weight="900" fill="#1C1A24">${E(p.n.split(" · ")[0].slice(0,Math.floor(p.r/1.7)))}</text>`:''}</g>`).join("")+`</svg>`}
function rank(rows){const mx=Math.max(...rows.map(r=>r[1]));return rows.slice(0,8).map((r,i)=>`<div class="row"><span class="t up" ${dly(i,.07,.3)}>${E(r[0])}</span><div class="tr"><div class="fl" ${dly(i,.07,.4)}style="width:${100*r[1]/mx}%"></div></div><span class="v">${r[1]}</span></div>`).join("")}
function glyph(a){const g={especialista:'<circle cx="50" cy="50" r="40"/>',dupla:'<circle cx="36" cy="50" r="28"/><circle cx="64" cy="50" r="28" opacity=".6"/>',ecletico:'<circle cx="30" cy="34" r="18"/><rect x="52" y="18" width="32" height="32" rx="6"/><path d="M50 90 30 58h40z"/>',ondas:'<path d="M5 60q15-40 30 0t30 0 30 0v30H5z"/>',feed_noturno:'<path d="M70 20a32 32 0 1 0 12 56A38 38 0 0 1 70 20z"/>',fiel_ao_formato:'<rect x="30" y="8" width="40" height="84" rx="8"/>',equilibrado:'<rect x="10" y="44" width="80" height="12" rx="6"/><circle cx="50" cy="50" r="12"/>',foco_unico:'<circle cx="50" cy="50" r="40" opacity=".35"/><circle cx="50" cy="50" r="14"/>',sem_rotulo:'<rect x="14" y="14" width="72" height="72" rx="14" opacity=".35"/><rect x="34" y="34" width="32" height="32" rx="8"/>'};return `<svg viewBox="0 0 100 100" width="26%" fill="currentColor">${g[a]||g.sem_rotulo}</svg>`}
const B={
capa(d){const m=d.extra.marquee||[],l=m.map(x=>`<span>#${E(x)}</span>`).join("");return shapes(0)+`<div class="kick up" ${dly(0,0,.05)}>${E(d.kicker)}</div><div class="big zoom" style="--d:.2;--ns:${ns(d.destaque)}cqw" data-n="${E(d.destaque)}">${E(d.destaque)}</div><div class="tit up" style="--d:.5;--ts:10cqw">POSTS SALVOS</div><div class="txt up" style="--d:.7">${E(d.texto)}</div>`+(l?`<div class="mqw up" style="--d:.9"><div class="mq">${l}${l}</div></div><div class="mqw up" style="--d:1"><div class="mq r">${l}${l}</div></div>`:'')+(d.apoio?`<div class="apo up" style="--d:1.1">${E(d.apoio)}</div>`:'')},
formato(d){return head(d,false)+donut(d.dados)+legend(d.dados)+foot(d)},
mes(d){return `<div class="kick up" ${dly(0,0,.05)}>${E(d.kicker)}</div><div class="tit up" style="--d:.2;--ts:${tsize(d.titulo)}cqw">${E(d.titulo)}</div>`+bars(d.dados)+foot(d)},
ritmo(d){const e=d.extra;return `<div class="kick up" ${dly(0,0,.05)}>${E(d.kicker)}</div><div class="tit up" style="--d:.2;--ts:8.4cqw">${E(d.titulo)}</div>`+clock(e.hora)+days(e.dia,e.dia_nomes)+foot(d)},
mapa_temas(d){return shapes(1)+head(d,false)+pack(d.dados)+foot(d)},
hashtags(d){return head(d,false)+rank(d.dados)+foot(d)},
persona(d){const a=d.extra.arquetipo;return shapes(2)+`<div class="kick up" ${dly(0,0,.05)}>${E(d.kicker)}</div><div class="card"><div style="color:var(--bgc)">${glyph(a)}</div><div class="tit" style="--ts:${Math.min(10.5,tsize(d.titulo)*1.3)}cqw;color:#1C1A24;overflow-wrap:normal;hyphens:manual">${E(d.titulo)}</div><div style="font-size:3.6cqw;line-height:1.35;color:#555">${E(d.texto)}</div></div><div class="apo up" style="--d:1">${E(d.apoio)}</div>`},
fechamento(d){return shapes(0)+`<div class="kick up" ${dly(0,0,.05)}>${E(d.kicker)}</div><div class="tit up" style="--d:.2;--ts:11cqw">${E(d.titulo)}</div><div class="tiles">`+d.dados.map((r,i)=>`<div class="tile pop" ${dly(i,.12,.5)}><b>${E(typeof r[1]==="number"?fmt(r[1]):r[1])}</b><span>${E(r[0])}</span></div>`).join("")+`</div><div class="txt up" style="--d:1.2">${E(d.texto)}</div><div class="apo up" style="--d:1.3">${E(d.apoio)}</div>`},
generico(d){const t=d.id.startsWith("tema:");const ch=t&&d.extra.sinais?`<div class="chips">`+d.extra.sinais.map((s,i)=>`<span class="chip pop" ${dly(i,.1,.9)}>#${E(s)}</span>`).join("")+`</div>`:"";return shapes(1)+head(d,d.destaque!=="")+ch+(t?`<div class="txt up" style="--d:.7">${E(d.texto)}</div>`:foot(d))+(d.dados.length&&!t?rank(d.dados):"")}};
function wrap(c,t,x,y,w,lh){const ws=t.split(" ");let l="";for(const w_ of ws){const k=l?l+" "+w_:w_;if(c.measureText(k).width>w&&l){c.fillText(l,x,y);y+=lh;l=w_}else l=k}c.fillText(l,x,y);return y+lh}
function glyph2(c,a,x,y,S){c.save();c.translate(x,y);c.scale(S/100,S/100);const cr=(cx,cy,r,o)=>{c.globalAlpha=o||1;c.beginPath();c.arc(cx,cy,r,0,7);c.fill()},rr=(a_,b,w,h,r,o)=>{c.globalAlpha=o||1;c.beginPath();c.roundRect(a_,b,w,h,r);c.fill()},pt=(d,o)=>{c.globalAlpha=o||1;c.fill(new Path2D(d))};
 ({especialista:()=>cr(50,50,40),dupla:()=>{cr(36,50,28);cr(64,50,28,.6)},ecletico:()=>{cr(30,34,18);rr(52,18,32,32,6);pt("M50 90 30 58h40z")},ondas:()=>pt("M5 60q15-40 30 0t30 0 30 0v30H5z"),feed_noturno:()=>pt("M70 20a32 32 0 1 0 12 56A38 38 0 0 1 70 20z"),fiel_ao_formato:()=>rr(30,8,40,84,8),equilibrado:()=>{rr(10,44,80,12,6);cr(50,50,12)},foco_unico:()=>{cr(50,50,40,.35);cr(50,50,14)}}[a]||(()=>{rr(14,14,72,72,14,.35);rr(34,34,32,32,8)}))();c.restore()}
async function cartao(){const d=D.slides.find(x=>x.id==="persona"),cp=D.slides[0],i=D.slides.indexOf(d),el=SL[i],st=getComputedStyle(el);
 const W=1080,H=1920,cv=document.createElement("canvas");cv.width=W;cv.height=H;const c=cv.getContext("2d");
 const g=c.createLinearGradient(0,0,W,H);g.addColorStop(0,"#1C1A24");g.addColorStop(1,"#5A3CF0");c.fillStyle=g;c.fillRect(0,0,W,H);
 c.fillStyle="#FF2E93";c.globalAlpha=.35;c.beginPath();c.arc(W-100,160,380,0,7);c.fill();c.fillStyle="#FFE600";c.globalAlpha=.25;c.beginPath();c.arc(60,H-220,320,0,7);c.fill();c.globalAlpha=1;
 c.fillStyle="#fff";c.font="700 40px ui-monospace,Menlo,monospace";c.textBaseline="alphabetic";c.fillText("MEUS SALVOS DE "+D.ano,90,170);
 c.save();c.translate(W/2,H/2+10);c.rotate(-.04);c.fillStyle="#FFE600";c.beginPath();c.roundRect(-440,-560+36,880,1010,70);c.fill();c.fillStyle="#fff";c.beginPath();c.roundRect(-440,-560,880,1010,70);c.fill();
 c.fillStyle="#5A3CF0";glyph2(c,d.extra.arquetipo,-330,-470,230);
 c.fillStyle="#1C1A24";let fs=104,ttl=d.titulo;c.font=`900 ${fs}px "Arial Black",Impact,sans-serif`;while(fs>56&&c.measureText(ttl.split(" ").sort((a,b)=>b.length-a.length)[0]).width>760){fs-=4;c.font=`900 ${fs}px "Arial Black",Impact,sans-serif`}
 let y=wrap(c,ttl,-360,-120,760,fs*1.04);c.fillStyle="#555";c.font="500 44px system-ui,sans-serif";wrap(c,d.texto,-360,y+20,760,58);c.restore();
 c.fillStyle="#fff";c.font="900 56px \"Arial Black\",Impact,sans-serif";c.fillText(fmt(cp.destaque.replace(/\./g,""))+" posts salvos",90,H-170);c.globalAlpha=.7;c.font="600 34px system-ui,sans-serif";c.fillText("Contado por código, nada enviado a ninguém.",90,H-110);
 const blob=await new Promise(r=>cv.toBlob(r,"image/png")),f=new File([blob],"persona-salvos.png",{type:"image/png"});
 if(navigator.canShare&&navigator.canShare({files:[f]})){try{await navigator.share({files:[f]});return}catch(e){}}
 const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="persona-salvos.png";a.click()}
$(".share").addEventListener("click",e=>{e.stopPropagation();cartao()});
const F=$(".f"),STG=$(".stg"),PRG=$(".prog");let cur=-1,t0=0,paused=false,acc=0,raf;
D.slides.forEach((d,i)=>{const p=PAL[i%PAL.length],el=document.createElement("section");el.className="sl";el.style.cssText=`--bg:${p[0]};--fg:${p[1]};--ac:${p[2]};--bgc:${p[1]==="#fff"?"#5A3CF0":p[2]}`;el.innerHTML=(B[d.id]||B.generico)(d);STG.appendChild(el);PRG.insertAdjacentHTML("beforeend","<i><b></b></i>")});
const SL=[...document.querySelectorAll(".sl")],PB=[...PRG.querySelectorAll("b")];
function countUp(el){const raw=el.dataset.n;if(!raw)return;const pct=raw.endsWith("%"),to=parseFloat(raw.replace(/\./g,"").replace(",","."));if(isNaN(to))return;const t=performance.now();(function s(n){const k=Math.min(1,(n-t)/1100),v=Math.round(to*(1-Math.pow(1-k,3)));el.textContent=fmt(v)+(pct?"%":"");if(k<1&&SL[cur].contains(el))requestAnimationFrame(s)})(t)}
function show(i){if(i<0)i=0;if(i>=SL.length){document.body.dataset.fim=1;acc=DUR;return}cur=i;acc=0;SL.forEach((s,k)=>{s.classList.remove("on");if(k===i){void s.offsetWidth;s.classList.add("on")}});PB.forEach((b,k)=>b.style.width=k<i?"100%":"0");SL[i].querySelectorAll("[data-n]").forEach(countUp);$(".share").classList.toggle("on",D.slides[i].id==="persona");$(".hud").textContent=`${i+1} / ${SL.length}`;document.body.style.setProperty("--x",1);$(".bgblur").style.background=getComputedStyle(SL[i]).getPropertyValue("--bg");if(i===SL.length-1)last=performance.now()}
let last=performance.now();
function tick(n){const dt=n-last;last=n;if(!paused&&cur>=0&&!document.body.dataset.fim){acc+=dt;PB[cur].style.width=Math.min(100,100*acc/DUR)+"%";if(acc>=DUR){if(cur>=SL.length-1){document.body.dataset.fim=1}else show(cur+1)}}raf=requestAnimationFrame(tick)}
$(".nav").addEventListener("pointerdown",e=>{paused=true;$(".nav").dataset.x=e.clientX;$(".nav").dataset.t=performance.now()});
$(".nav").addEventListener("pointerup",e=>{paused=false;const dt=performance.now()-$(".nav").dataset.t;if(dt>350)return;const r=F.getBoundingClientRect();const left=e.clientX-r.left<r.width*.3;delete document.body.dataset.fim;show(left?cur-1:cur+1)});
addEventListener("keydown",e=>{if(e.key==="ArrowRight"||e.key===" ")show(cur+1);if(e.key==="ArrowLeft")show(cur-1)});
$(".btn").addEventListener("click",()=>{delete document.body.dataset.fim;show(0)});
if(location.search.includes("v=1"))document.body.classList.add("vid");
const q=new URLSearchParams(location.search).get("i");show(q?+q:0);raf=requestAnimationFrame(tick);
"""


def html(slides, ano) -> str:
    dados = json.dumps({"ano": ano, "slides": slides}, ensure_ascii=False).replace("</", "<\\/")
    js = JS.replace("__DATA__", dados)
    return ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f"<title>Seus salvos de {escape(str(ano))}</title><style>{CSS}</style></head><body>"
            '<div class="bgblur"></div><div class="f"><div class="stg"></div><div class="prog"></div>'
            '<button class="btn" type="button">↻ rever</button><button class="share" type="button">⬇ baixar cartão da persona</button><div class="nav"><div></div><div></div></div><div class="hud"></div></div>'
            f"<script>{js}</script></body></html>")
