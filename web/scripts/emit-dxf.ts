/**
 * 브라우저 없이 DXF 를 뽑아 검증하기 위한 스크립트.
 * 화면에서 내려받는 것과 같은 코드 경로를 탄다.
 *
 *   npx esbuild scripts/emit-dxf.ts --bundle --platform=node --outfile=tmp/emit.cjs
 *   node tmp/emit.cjs out.dxf neutral 100
 */
import { writeFileSync } from 'node:fs'
import { buildDxf } from '../src/cad/dxf'
import { PROFILES } from '../src/cad/profiles'
import { ROOMS, VIOLATIONS, type FloorId } from '../src/data/demoPlan'

const [outPath, profileId = 'neutral', scaleRaw = '100', floorRaw = '3F'] = process.argv.slice(2)
const floor = floorRaw as FloorId
const profile = PROFILES.find((p) => p.id === profileId)
if (!profile) throw new Error(`알 수 없는 프로파일: ${profileId}`)

const rooms = ROOMS.filter((r) => r.floor === floor)
const violationRoomNos = new Set(
  VIOLATIONS.filter((v) => v.status !== 'waived' && rooms.some((r) => r.no === v.roomNo)).map(
    (v) => v.roomNo,
  ),
)

const { bytes, report } = buildDxf({
  rooms,
  floor,
  facility: '코루제약 오송 신축 · 완제의약품동',
  drawingNo: floor === '3F' ? 'A-203' : 'A-204',
  violationRoomNos,
  profile,
  scale: Number(scaleRaw),
})

writeFileSync(outPath, bytes)
console.log(JSON.stringify(report, null, 2))
