// Records each demo scene of the live DawnReady site with Playwright (driving installed Chrome).
import { chromium } from 'playwright'
import fs from 'fs'
import path from 'path'

const APP = 'https://main.d2cmngpdsjbqtz.amplifyapp.com'
const EID = 'akgd2wdc'
const OUT = path.resolve('raw')
const DUR = JSON.parse(fs.readFileSync('vo/durations.json', 'utf8'))
const SECRETS = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))
const FOG = process.argv[3]
const only = process.argv[4] ? process.argv[4].split(',').map(Number) : null
const W = 1600, H = 900
const offsets = fs.existsSync('raw/offsets.json') ? JSON.parse(fs.readFileSync('raw/offsets.json', 'utf8')) : {}
const sleep = ms => new Promise(r => setTimeout(r, ms))

const CURSOR = `
  window.addEventListener('DOMContentLoaded', () => {
    const c = document.createElement('div');
    c.style.cssText = 'position:fixed;z-index:2147483647;left:-40px;top:-40px;width:22px;height:22px;border-radius:50%;background:rgba(28,33,66,.85);border:3px solid #fff;box-shadow:0 2px 10px rgba(0,0,0,.35);pointer-events:none;transform:translate(-50%,-50%);transition:width .12s,height .12s';
    document.body.appendChild(c);
    addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px' }, true);
    addEventListener('mousedown', () => { c.style.width = '14px'; c.style.height = '14px' }, true);
    addEventListener('mouseup', () => { c.style.width = '22px'; c.style.height = '22px' }, true);
  });`

const browser = await chromium.launch({ channel: 'chrome', headless: true })

// --- sign in once (not recorded)
const login = await browser.newContext({ viewport: { width: W, height: H } })
const lp = await login.newPage()
await lp.goto(APP + '/login')
await lp.fill('input[type=email]', 'demo-organiser@dawnready.app')
await lp.fill('input[type=password]', SECRETS.demo_password)
await lp.click('button[type=submit]')
await lp.getByText('Your events').waitFor({ timeout: 30000 })
const state = await login.storageState()
await login.close()

async function scene(n, { signedIn = true, tech = false, mobile = false }, body) {
  if (only && !only.includes(n)) return
  const target = (DUR[n] + 0.8) * 1000
  const opts = mobile
    ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
        recordVideo: { dir: OUT, size: { width: 390, height: 844 } } }
    : { viewport: { width: W, height: H }, recordVideo: { dir: OUT, size: { width: W, height: H } } }
  const ctx = await browser.newContext({ ...opts, ...(signedIn ? { storageState: state } : {}) })
  await ctx.addInitScript(CURSOR)
  await ctx.addInitScript(`localStorage.setItem('dr-tech', '${tech ? 1 : 0}')`)
  const page = await ctx.newPage()
  const t0 = Date.now()
  const h = {
    page,
    open: async (url, text) => {
      for (let i = 0; i < 4; i++) {
        try { await page.goto(url, { timeout: 30000 }); await page.getByText(text).first().waitFor({ timeout: 20000 }); return }
        catch (e) { console.log('retry load', url, i + 1) }
      }
      throw new Error('page did not load: ' + url)
    },
    mark: () => { h.start = Date.now() },
    fill: async () => { const left = target - (Date.now() - h.start); if (left > 0) await sleep(left) },
    move: async (loc) => { const b = await loc.boundingBox(); if (b) await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 22 }); await sleep(180) },
    click: async (loc) => { await loc.scrollIntoViewIfNeeded(); await h.move(loc); await loc.click() },
    scroll: async (dy, ms = 1200) => { const steps = 30; for (let i = 0; i < steps; i++) { await page.mouse.wheel(0, dy / steps); await sleep(ms / steps) } },
  }
  await body(h)
  await h.fill()
  const video = page.video()
  await ctx.close()
  const file = `raw/s${n}.webm`
  fs.renameSync(await video.path(), file)
  offsets[n] = (h.start - t0) / 1000
  fs.writeFileSync('raw/offsets.json', JSON.stringify(offsets, null, 2))
  console.log(`scene ${n}: start offset ${offsets[n].toFixed(2)}s, length ${((Date.now() - t0) / 1000).toFixed(1)}s`)
}

// 1 — landing (signed out)
await scene(1, { signedIn: false }, async h => {
  await h.page.goto(APP + '/')
  await h.page.getByText('Live now').waitFor({ timeout: 30000 }); await sleep(1200); h.mark()
  await h.page.mouse.move(800, 450)
  await sleep(6500)
  await h.move(h.page.getByRole('link', { name: 'Open the live demo event' }))
  await sleep(2500)
  await h.scroll(520, 2200)
})

// 2 — create an event
await scene(2, {}, async h => {
  const p = h.page
  await p.goto(APP + '/events/new'); await p.getByText('Event name').waitFor(); await sleep(600); h.mark()
  const name = p.locator('input[placeholder^="Inter-college"]')
  await h.click(name); await name.pressSequentially('Inter-College Semi-Final', { delay: 35 })
  await h.click(p.getByRole('button', { name: 'Continue' }))
  await h.click(p.getByRole('button', { name: /Football/ }).first())
  await h.click(p.getByRole('button', { name: 'high', exact: true }))
  await h.click(p.getByRole('button', { name: 'Continue' }))
  const search = p.locator('input[aria-label="Search location"]')
  await h.click(search); await search.pressSequentially('Jawaharlal Nehru Stadium Delhi', { delay: 25 })
  const hit = p.locator('ul button').first(); await hit.waitFor({ timeout: 15000 }); await h.click(hit)
  await sleep(500)
  await h.click(p.getByRole('button', { name: /Add a backup venue/ }))
  await search.pressSequentially('Talkatora Stadium', { delay: 25 })
  const hit2 = p.locator('ul button').first(); await hit2.waitFor({ timeout: 15000 }); await h.click(hit2)
  await h.click(p.getByLabel('This venue is indoors or covered'))
  await h.click(p.getByRole('button', { name: 'Continue' }))
  await h.click(p.locator('label', { hasText: 'Sensitive-group mode' }).locator('input'))
  const notify = p.locator('label', { hasText: 'Email me when the status changes' }).locator('input')
  if (await notify.isChecked()) await h.click(notify)
  await h.click(p.getByRole('button', { name: /Create event and run first check/ }))
  await p.getByText('Why this decision').waitFor({ timeout: 40000 })
  await sleep(1500)
})

// 3 — the decision (live demo event)
await scene(3, {}, async h => {
  const p = h.page
  await h.open(`${APP}/events/${EID}`, 'Why this decision'); await sleep(1200); h.mark()
  await p.mouse.move(700, 600, { steps: 20 }); await sleep(5200)
  await h.scroll(560, 1600); await sleep(800)
  await h.move(p.getByText('Why this decision')); await sleep(3500)
  await h.move(p.getByText('Estimated AQI', { exact: false }).first()); await sleep(2500)
})

// 4 — AWS trace (technical details on)
await scene(4, { tech: true }, async h => {
  const p = h.page
  await h.open(`${APP}/events/${EID}`, 'Why this decision'); await sleep(800)
  await p.getByRole('button', { name: 'AWS trace' }).scrollIntoViewIfNeeded(); await sleep(400); h.mark()
  await h.click(p.getByRole('button', { name: 'AWS trace' }))
  await p.getByText('AWS trace for the latest check').waitFor(); await sleep(400)
  await h.scroll(380, 900)
  for (const t of ['EventBridge Scheduler', 'AWS Lambda', 'DynamoDB']) {
    const l = p.locator('dt', { hasText: t }).first()
    if (await l.count()) { await h.move(l); await sleep(1700) }
  }
})

// 5 — GroundCheck photo
await scene(5, { tech: true }, async h => {
  const p = h.page
  await h.open(`${APP}/events/${EID}`, 'Why this decision'); await sleep(800)
  await p.getByRole('button', { name: 'GroundCheck' }).scrollIntoViewIfNeeded(); h.mark()
  await h.click(p.getByRole('button', { name: 'GroundCheck' })); await sleep(700)
  await p.locator('input[type=file]').setInputFiles(FOG); await sleep(1200)
  await h.click(p.getByRole('button', { name: /Upload and check visibility/ }))
  await p.getByText('Event status became').waitFor({ timeout: 60000 }); await sleep(600)
  await p.getByText('Event status became').scrollIntoViewIfNeeded(); await sleep(400)
  await h.scroll(-260, 700); await sleep(3500)
  await p.evaluate(() => window.scrollTo({ top: 380, behavior: 'smooth' })); await sleep(1500)
  const banner = p.getByText('Forecast and ground disagree')
  if (await banner.count()) await h.move(banner)
  await sleep(2500)
})

// 6 — start window + Ask DawnReady
await scene(6, {}, async h => {
  const p = h.page
  await h.open(`${APP}/events/${EID}`, 'Why this decision'); await sleep(800)
  await p.getByRole('button', { name: 'Start window' }).scrollIntoViewIfNeeded(); h.mark()
  await h.click(p.getByRole('button', { name: 'Start window' }))
  await p.getByText('Best window on').waitFor({ timeout: 30000 }); await sleep(500)
  await h.scroll(300, 900); await sleep(2600)
  await p.evaluate(() => window.scrollTo({ top: 380, behavior: 'smooth' })); await sleep(700)
  await h.click(p.getByRole('button', { name: 'Ask DawnReady' }))
  const q = p.getByPlaceholder(/Should we move/)
  await h.click(q); await q.pressSequentially('What should I tell the referees right now?', { delay: 28 })
  await h.click(p.getByRole('button', { name: 'Ask', exact: true }))
  await p.locator('div.rounded-2xl.bg-white p.whitespace-pre-wrap').last().waitFor({ timeout: 40000 })
  await sleep(4500)
})

// 7 — announcements
await scene(7, {}, async h => {
  const p = h.page
  await h.open(`${APP}/events/${EID}`, 'Why this decision'); await sleep(800)
  await p.getByRole('button', { name: 'Announce' }).scrollIntoViewIfNeeded(); h.mark()
  await h.click(p.getByRole('button', { name: 'Announce' })); await sleep(600)
  await h.scroll(250, 700)
  await sleep(1800)
  await h.click(p.getByRole('tab', { name: 'हिन्दी' })); await sleep(2400)
  await h.click(p.getByRole('tab', { name: 'தமிழ்' })); await sleep(2400)
  await h.click(p.getByRole('tab', { name: 'English' })); await sleep(900)
  await h.move(p.getByRole('button', { name: /Play Hindi/ })); await sleep(3200)
  await h.move(p.getByRole('link', { name: /Send on WhatsApp/ })); await sleep(2000)
  await h.move(p.getByRole('button', { name: /Email subscribers/ })); await sleep(1500)
})

// 8 — participant's phone
await scene(8, { signedIn: false, mobile: true }, async h => {
  const p = h.page
  await h.open(`${APP}/e/${EID}`, 'What you should do'); await sleep(1500); h.mark()
  await sleep(1800)
  await p.evaluate(() => window.scrollTo({ top: document.body.innerText.indexOf('') + 560, behavior: 'smooth' })); await sleep(2000)
  const fog = p.getByRole('button', { name: 'Fog getting worse' })
  await fog.scrollIntoViewIfNeeded(); await sleep(700); await h.move(fog); await fog.tap().catch(() => fog.click()); await sleep(1500)
  const cal = p.getByRole('button', { name: /Add to calendar/ })
  await cal.scrollIntoViewIfNeeded(); await sleep(500); await h.move(cal); await cal.click(); await sleep(2500)
})

// 9 — end card
await scene(9, { signedIn: false }, async h => {
  await h.page.goto('file:///' + path.resolve('endcard.html').replace(/\\/g, '/')); await sleep(300); h.mark()
  await sleep(1000)
})

await browser.close()
