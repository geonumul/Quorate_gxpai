/**
 * 빌드 결과를 파일 하나로 합친다.
 *
 * ★왜 필요한가
 *   dist 는 index.html + js + css + 이미지 여러 개다. 그대로 보내면
 *   받은 사람이 폴더째 풀어서 서버로 띄워야 한다. 두 번 클릭해서 안 열린다.
 *   전부 한 파일에 넣으면 파일 하나만 보내도 그냥 열린다.
 *
 * ★이미지는 data URI 로 박는다
 *   자바스크립트 안에 "/logo.png" 같은 문자열로 들어 있어서, 그 문자열을
 *   통째로 바꿔치기한다. base64 라 용량이 3분의 1쯤 늘지만 그만한 값을 한다.
 *
 * ★상용 폰트는 안 넣는다
 *   public/fonts 의 것은 라이선스 확인 전이다. CSS 가 안 쓰고 있으니 그대로 둔다.
 *
 * 쓰는 법: npm run build 뒤에  node scripts/bundle-single.mjs
 */
import { readFileSync, writeFileSync, readdirSync } from 'node:fs'
import { join, extname } from 'node:path'

const DIST = 'dist'
const OUT = '../../GXPAI_데모.html'

const mime = { '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml' }

let html = readFileSync(join(DIST, 'index.html'), 'utf8')

// ── 이미지를 data URI 로 ──
const images = new Map()
for (const f of readdirSync(DIST)) {
  const ext = extname(f)
  if (!mime[ext]) continue
  const b64 = readFileSync(join(DIST, f)).toString('base64')
  images.set('/' + f, `data:${mime[ext]};base64,${b64}`)
}

// ── CSS ──
const cssName = readdirSync(join(DIST, 'assets')).find((f) => f.endsWith('.css'))
let css = cssName ? readFileSync(join(DIST, 'assets', cssName), 'utf8') : ''

// ── JS ──
const jsName = readdirSync(join(DIST, 'assets')).find((f) => f.endsWith('.js'))
let js = jsName ? readFileSync(join(DIST, 'assets', jsName), 'utf8') : ''

// 세 곳 모두에서 경로를 치환한다. 긴 이름부터 바꿔야 짧은 이름이 먼저 먹지 않는다.
for (const [path, uri] of [...images].sort((a, b) => b[0].length - a[0].length)) {
  const re = new RegExp(path.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'g')
  html = html.replace(re, uri)
  css = css.replace(re, uri)
  js = js.replace(re, uri)
}

// ── 한 파일로 ──
html = html
  .replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, '')
  .replace(/<link[^>]*rel="stylesheet"[^>]*>/g, '')
  .replace(/<link[^>]*href="\/assets\/[^"]*"[^>]*>/g, '')
  .replace('</head>', `<style>\n${css}\n</style>\n</head>`)
  .replace('</body>', `<script type="module">\n${js}\n</script>\n</body>`)

writeFileSync(OUT, html, 'utf8')
const kb = (Buffer.byteLength(html, 'utf8') / 1024).toFixed(0)
console.log(`${OUT}  ${kb} KB  (이미지 ${images.size}개 포함)`)
