/** 임포터를 실제 도면으로 시험한다. 브라우저와 같은 코드 경로를 탄다. */
import { readFileSync } from 'node:fs'
import { decodeDxf, extentsOf, importDxf } from '../src/cad/dxfImport'

const f = process.argv[2]
const buf = readFileSync(f)
const t0 = Date.now()
const text = decodeDxf(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength) as ArrayBuffer)
const tDecode = Date.now() - t0

const t1 = Date.now()
const r = importDxf(text)
const tParse = Date.now() - t1

console.log(`디코딩 ${tDecode}ms · 파싱+변환 ${tParse}ms`)
console.log(
  `엔티티 ${r.entities.length.toLocaleString()} | 모델공간 ${r.stats.modelSpace} | 블록에서 ${r.stats.fromBlocks.toLocaleString()} | 블록정의 ${r.stats.blocks} | 최대 중첩 ${r.stats.maxDepth}`,
)
const c: Record<string, number> = {}
for (const e of r.entities) c[e.type] = (c[e.type] ?? 0) + 1
console.log('종류', c)
console.log('레이어', r.layers.length)
const ext = extentsOf(r.entities)
console.log(
  `범위 (${ext.minX.toFixed(0)}, ${ext.minY.toFixed(0)}) ~ (${ext.maxX.toFixed(0)}, ${ext.maxY.toFixed(0)})`,
)
const txt = r.entities.filter((e) => e.type === 'TEXT').slice(0, 10) as any[]
console.log('문자 표본', txt.map((e) => e.s))
if (r.warnings.length) console.log('경고', r.warnings)
