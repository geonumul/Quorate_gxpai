/**
 * 화면을 실제 브라우저로 열어 사진을 찍는다.
 *
 * ★왜 필요한가
 *   지금까지 화면을 못 보고 짐작으로 고쳐 왔다. 그래서 로그인 디자인에서
 *   같은 자리를 열 번 넘게 오갔다. 눈으로 확인하면 한 번에 끝날 일이었다.
 *
 * ★크로미움을 따로 안 받는다
 *   윈도우에 이미 깔린 크롬을 그대로 쓴다. 150MB 를 다시 받을 이유가 없다.
 *
 * 쓰는 법:  node scripts/shot.mjs [주소]
 */
import { chromium } from 'playwright-core'
import { existsSync, mkdirSync } from 'node:fs'

const URL = process.argv[2] ?? 'http://localhost:5173/'
const OUT = 'shots'
if (!existsSync(OUT)) mkdirSync(OUT)

// 시스템에 깔린 브라우저를 찾는다
const CANDIDATES = [
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
]
const exe = CANDIDATES.find((p) => existsSync(p))
if (!exe) throw new Error('크롬이나 엣지를 못 찾았다')

const browser = await chromium.launch({ executablePath: exe, headless: true })
const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 2 })

const errors = []
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
page.on('pageerror', (e) => errors.push(String(e)))

const shot = async (name) => {
  await page.screenshot({ path: `${OUT}/${name}.png` })
  console.log(`  ${OUT}/${name}.png`)
}

await page.goto(URL, { waitUntil: 'networkidle' })

// ── 1. 로그인 ──
await page.waitForSelector('.login-card', { timeout: 15000 })
await page.waitForTimeout(600) // 등장 애니메이션이 끝나게
await shot('1-로그인')

// ── 2. 로그인 뒤 (검토 화면) ──
await page.fill('#lg-id', 'admin')
await page.fill('#lg-pw', 'gxpai2026')
await page.click('.login-go, button[type=submit]')
await page.waitForSelector('.topbar', { timeout: 15000 })
await page.waitForTimeout(900)
await shot('2-검토화면')

// ── 3. 작업(CAD) 화면 ──
// 모드 전환에서 '작업' 을 누른다
const work = page.locator('.modeswitch button', { hasText: '작업' })
if (await work.count()) {
  await work.first().click()
  await page.waitForSelector('.ribbon', { timeout: 15000 })
  await page.waitForTimeout(1200)
  await shot('3-작업화면')

  // 리본 다른 탭도 하나
  const arch = page.locator('.ribbon-tab', { hasText: '건축' })
  if (await arch.count()) {
    await arch.first().click()
    await page.waitForTimeout(400)
    await shot('4-리본-건축')
  }
} else {
  console.log('  (작업 모드 단추를 못 찾음)')
}

console.log(errors.length ? `\n콘솔 오류 ${errors.length}건:` : '\n콘솔 오류 없음')
errors.slice(0, 8).forEach((e) => console.log('  ' + e))

await browser.close()
