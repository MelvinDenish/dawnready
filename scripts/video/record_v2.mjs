// v2 scenes that need fresh footage: 1 (landing, longer), 7 (architecture), 10 (learnings)
import { chromium } from 'playwright'
import fs from 'fs'
import path from 'path'
const APP = 'https://main.d2cmngpdsjbqtz.amplifyapp.com'
const TEMPO = +(process.env.TEMPO || 1.05), PAD = +(process.env.PAD || 0.65)
const DUR = JSON.parse(fs.readFileSync(process.env.DUR || 'v2/vo/durations.json', 'utf8'))
const W = 1600, H = 900
const sleep = ms => new Promise(r => setTimeout(r, ms))
const offsets = fs.existsSync((process.env.RAWOUT || 'raw2') + '/offsets.json') ? JSON.parse(fs.readFileSync((process.env.RAWOUT || 'raw2') + '/offsets.json', 'utf8')) : {}
const CURSOR = `window.addEventListener('DOMContentLoaded',()=>{const c=document.createElement('div');c.style.cssText='position:fixed;z-index:2147483647;left:-40px;top:-40px;width:22px;height:22px;border-radius:50%;background:rgba(28,33,66,.85);border:3px solid #fff;box-shadow:0 2px 10px rgba(0,0,0,.35);pointer-events:none;transform:translate(-50%,-50%)';document.body.appendChild(c);addEventListener('mousemove',e=>{c.style.left=e.clientX+'px';c.style.top=e.clientY+'px'},true)})`
const browser = await chromium.launch({ channel: 'chrome', headless: true })
async function scene(n, url, body, cursor = false, ready = null) {
  const target = (DUR[n] / TEMPO + PAD) * 1000
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: process.env.RAWOUT || 'raw2', size: { width: W, height: H } } })
  if (cursor) await ctx.addInitScript(CURSOR)
  const page = await ctx.newPage()
  const t0 = Date.now()
  await page.goto(url, { waitUntil: 'load', timeout: 60000 })
  await page.evaluate(() => document.fonts.ready)
  if (ready) await ready(page)
  await page.evaluate(() => document.body.classList.add('go'))   // start the timed reveals now
  const start = Date.now()
  await body(page, target)
  const left = target - (Date.now() - start); if (left > 0) await sleep(left)
  const v = page.video(); await ctx.close()
  fs.renameSync(await v.path(), `${process.env.RAWOUT || 'raw2'}/v${n}.webm`)
  offsets[n] = (start - t0) / 1000
  fs.writeFileSync((process.env.RAWOUT || 'raw2') + '/offsets.json', JSON.stringify(offsets, null, 2))
  console.log(`v${n}: offset ${offsets[n].toFixed(2)}s, target ${(target / 1000).toFixed(1)}s`)
}
const file = f => 'file:///' + path.resolve(f).replace(/\\/g, '/')
if (process.argv[2] !== 'pages') await scene(1, APP + '/', async (p, target) => {
  await p.mouse.move(800, 450)
  await sleep(9000)
  for (let i = 0; i < 40; i++) { await p.mouse.wheel(0, 18); await sleep(55) }   // to the 3 pillars
  await sleep(6000)
  for (let i = 0; i < 40; i++) { await p.mouse.wheel(0, 14); await sleep(55) }   // how a morning goes
  await sleep(3000)
}, true, async p => { await p.getByText('Live now').waitFor({ timeout: 90000 }); await sleep(800) })
await scene(7, file(process.env.ARCH || 'v2/arch.html'), async () => {})
await scene(10, file(process.env.LEARN || 'v2/learn.html'), async () => {})
await browser.close()
