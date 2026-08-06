import DxfParser from 'dxf-parser'
import { newId, polyArea, type Entity, type Pt } from './doc'

/**
 * DXF 읽기.
 *
 * 파서는 dxf-parser(MIT)를 쓴다. GPL 인 libredwg 계열은 쓰지 않는다.
 * 납품물에 GPL 이 섞이면 우리 소스를 공개해야 한다.
 * DWG 는 브라우저에서 읽지 않고 서버에서 DXF 로 바꿔 넣는다.
 *
 * ★이 파일의 존재 이유: 지금까지 화면에 뜬 건 합성 데이터였다.
 *   남의 도면을 못 열면 도구가 아니라 장난감이다.
 */

/** 2×3 아핀 변환. 블록 삽입을 세계 좌표로 펴는 데 쓴다. */
type Mat = [number, number, number, number, number, number]

const IDENT: Mat = [1, 0, 0, 1, 0, 0]

const mul = (a: Mat, b: Mat): Mat => [
  a[0] * b[0] + a[2] * b[1],
  a[1] * b[0] + a[3] * b[1],
  a[0] * b[2] + a[2] * b[3],
  a[1] * b[2] + a[3] * b[3],
  a[0] * b[4] + a[2] * b[5] + a[4],
  a[1] * b[4] + a[3] * b[5] + a[5],
]

const apply = (m: Mat, p: Pt): Pt => [m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5]]

/** 변환에 거울반사가 걸려 있는가. 호의 방향이 뒤집힌다. */
const mirrored = (m: Mat) => m[0] * m[3] - m[1] * m[2] < 0
/** 균일 축척 근사값. 반지름·문자높이에 쓴다. */
const scaleOf = (m: Mat) => Math.sqrt(Math.abs(m[0] * m[3] - m[1] * m[2])) || 1
const rotOf = (m: Mat) => (Math.atan2(m[1], m[0]) * 180) / Math.PI

export interface ImportResult {
  entities: Entity[]
  layers: { name: string; color: number; ltype: string }[]
  /** 도면 전체 선종류 축척 ($LTSCALE). 무늬 길이에 곱한다. */
  ltScale: number
  stats: {
    modelSpace: number
    fromBlocks: number
    blocks: number
    skipped: Record<string, number>
    maxDepth: number
  }
  warnings: string[]
}

/**
 * DXF 는 유니코드가 아니다. 국내 도면은 대개 CP949 다.
 * 헤더의 $DWGCODEPAGE 를 보고 정한다. R2007 이상은 UTF-8.
 */
export function decodeDxf(buf: ArrayBuffer): string {
  const head = new TextDecoder('latin1').decode(new Uint8Array(buf, 0, Math.min(4096, buf.byteLength)))
  const isUtf8 = /AC10(2[1-9]|3\d)/.test(head) || /\$DWGCODEPAGE[\s\S]{0,20}(UTF|utf)/.test(head)
  const enc = isUtf8 ? 'utf-8' : /ANSI_949|ansi_949/.test(head) ? 'euc-kr' : 'euc-kr'
  try {
    return new TextDecoder(enc).decode(buf)
  } catch {
    return new TextDecoder('latin1').decode(buf)
  }
}

export function importDxf(text: string): ImportResult {
  const parser = new DxfParser()
  const dxf = parser.parseSync(text) as any
  if (!dxf) throw new Error('DXF 를 해석하지 못했다.')

  const layerTable: Record<string, any> = dxf.tables?.layer?.layers ?? {}
  const layers = Object.keys(layerTable).map((name) => ({
    name,
    color: layerTable[name].colorIndex ?? 7,
    ltype: String(layerTable[name].lineType ?? 'CONTINUOUS').toUpperCase(),
  }))

  /*
   * ★$LTSCALE 을 읽어야 한다.
   *   선종류 무늬 길이는 도면 단위인데, 1:100 도면은 그 값에 100 을 곱해 쓴다.
   *   안 읽으면 중심선 무늬가 3cm 라 화면에서는 그냥 실선으로 보인다.
   *   실측: 예건사 도면은 LTSCALE 100 이었다.
   */
  const ltScale = Number(dxf.header?.['$LTSCALE']) || 1

  const blocks: Record<string, any> = dxf.blocks ?? {}
  const out: Entity[] = []
  const skipped: Record<string, number> = {}
  const warnings: string[] = []
  let fromBlocks = 0
  let maxDepth = 0

  /**
   * ★블록 안 엔티티가 레이어 '0' 이면 INSERT 의 레이어를 상속한다. CAD 규칙이다.
   *   이걸 안 지키면 레이어 이름으로 벽만 골라낼 수 없는 도면이 생긴다.
   */
  const resolveLayer = (e: any, inherited: string | null) =>
    !e.layer || e.layer === '0' ? (inherited ?? '0') : e.layer

  /** 엔티티가 스스로 지정한 선종류. BYLAYER 면 비워 둔다. */
  const ltOf = (e: any): string | undefined => {
    const t = e.lineType ?? e.linetype
    if (!t) return undefined
    const u = String(t).toUpperCase()
    return u === 'BYLAYER' || u === 'BYBLOCK' ? undefined : u
  }

  function emit(e: any, m: Mat, inherited: string | null, depth: number) {
    const layer = resolveLayer(e, inherited)
    const ltype = ltOf(e)
    const s = scaleOf(m)
    switch (e.type) {
      case 'LINE': {
        const a = apply(m, [e.vertices[0].x, e.vertices[0].y])
        const b = apply(m, [e.vertices[1].x, e.vertices[1].y])
        out.push({ id: newId(), type: 'LINE', layer, ltype, a, b })
        return
      }
      case 'LWPOLYLINE':
      case 'POLYLINE': {
        const pts: Pt[] = (e.vertices ?? []).map((v: any) => apply(m, [v.x, v.y]))
        if (pts.length < 2) return
        const bulge = (e.vertices ?? []).map((v: any) => (mirrored(m) ? -(v.bulge ?? 0) : v.bulge ?? 0))
        out.push({
          id: newId(),
          type: 'PLINE',
          layer,
          pts,
          closed: !!(e.shape || e.closed),
          bulge: bulge.some((b: number) => Math.abs(b) > 1e-12) ? bulge : undefined,
        })
        return
      }
      case 'CIRCLE': {
        const c = apply(m, [e.center.x, e.center.y])
        out.push({ id: newId(), type: 'CIRCLE', layer, ltype, c, r: e.radius * s })
        return
      }
      case 'ARC': {
        const c = apply(m, [e.center.x, e.center.y])
        const rot = rotOf(m)
        // 거울반사가 걸리면 시작·끝을 바꿔야 같은 호가 나온다.
        let a0 = (e.startAngle * 180) / Math.PI
        let a1 = (e.endAngle * 180) / Math.PI
        if (mirrored(m)) {
          const t = a0
          a0 = 2 * rot - a1
          a1 = 2 * rot - t
        } else {
          a0 += rot
          a1 += rot
        }
        out.push({ id: newId(), type: 'ARC', layer, ltype, c, r: e.radius * s, a0, a1 })
        return
      }
      case 'TEXT':
      case 'MTEXT': {
        /**
         * ★TEXT 의 진짜 자리는 정렬에 따라 다르다.
         *
         * DXF 는 자리를 두 개 들고 있다.
         *   그룹 10 (startPoint)  왼쪽 아래 기준점
         *   그룹 11 (endPoint)    정렬 기준점
         * 왼쪽 아래 정렬(halign 0, valign 0)일 때만 10 이 맞고,
         * 가운데·오른쪽 정렬이면 **11 이 맞다.** 10 에는 엉뚱한 값이 남아 있다.
         *
         * 실측: 예건사 평면도의 실명 문자 1,130개가 **전부** 가운데 정렬이었다.
         * 10 을 쓰면 최대 1.7m 어긋난다. 도면이 그럴싸하게 그려지는데 글자만 밀려 있다.
         * 예외도 안 나고 빈 화면도 아니라서 눈으로도 잘 안 잡힌다.
         */
        const hal = e.halign ?? 0
        const val = e.valign ?? 0
        const aligned = hal !== 0 || val !== 0
        const pos = (aligned ? e.endPoint : null)
          ?? e.startPoint ?? e.position ?? e.insertionPoint
        if (!pos) return
        const p = apply(m, [pos.x, pos.y])
        const raw = String(e.text ?? '')
        // MTEXT 서식 코드를 걷어낸다. \P 는 줄바꿈, {\f...;...} 는 글꼴 지정.
        const clean = raw
          .replace(/\\P/g, ' ')
          .replace(/\\[A-Za-z]+[^;\\]*;/g, '')
          .replace(/[{}]/g, '')
          .trim()
        if (!clean) return
        out.push({
          id: newId(),
          type: 'TEXT',
          layer,
          p,
          h: (e.textHeight ?? e.height ?? 250) * s,
          s: clean,
          rot: ((e.rotation ?? 0) + rotOf(m)) % 360,
          // 자리를 정렬 기준점으로 잡았으면 그리는 쪽도 그 기준으로 그려야 한다.
          // 좌표만 고치고 왼쪽 정렬로 그리면 글자 폭만큼 다시 밀린다.
          align: hal === 2 ? 'right' : hal === 1 || hal === 4 ? 'center' : 'left',
          valign: val === 1 ? 'bottom' : val === 2 ? 'middle' : val === 3 ? 'top' : 'base',
        })
        return
      }
      case 'SOLID': {
        const pts: Pt[] = (e.points ?? []).map((v: any) => apply(m, [v.x, v.y]))
        if (pts.length >= 3) {
          out.push({ id: newId(), type: 'PLINE', layer, ltype, pts: pts.slice(0, 4), closed: true })
        }
        return
      }
      case 'INSERT': {
        const def = blocks[e.name]
        if (!def || !def.entities) {
          skipped['INSERT(블록없음)'] = (skipped['INSERT(블록없음)'] ?? 0) + 1
          return
        }
        if (depth > 8) {
          warnings.push(`블록 중첩이 8단을 넘었다: ${e.name}. 더 안 들어갔다.`)
          return
        }
        maxDepth = Math.max(maxDepth, depth + 1)
        const sx = e.xScale ?? 1
        const sy = e.yScale ?? 1
        const rot = ((e.rotation ?? 0) * Math.PI) / 180
        const cos = Math.cos(rot)
        const sin = Math.sin(rot)
        const bx = def.position?.x ?? 0
        const by = def.position?.y ?? 0
        // 블록 기준점을 빼고, 축척·회전을 걸고, 삽입점으로 옮긴다.
        const local: Mat = [
          sx * cos,
          sx * sin,
          -sy * sin,
          sy * cos,
          (e.position?.x ?? 0) - (bx * sx * cos - by * sy * sin),
          (e.position?.y ?? 0) - (bx * sx * sin + by * sy * cos),
        ]
        const next = mul(m, local)
        for (const child of def.entities) {
          fromBlocks++
          emit(child, next, resolveLayer(e, inherited), depth + 1)
        }
        return
      }
      default:
        skipped[e.type] = (skipped[e.type] ?? 0) + 1
    }
  }

  const modelEnts: any[] = dxf.entities ?? []
  for (const e of modelEnts) emit(e, IDENT, null, 0)

  if (Object.keys(skipped).length > 0) {
    warnings.push(
      `아직 못 읽는 종류: ${Object.entries(skipped)
        .map(([k, v]) => `${k} ${v}`)
        .join(', ')}`,
    )
  }

  return {
    entities: out,
    layers,
    ltScale,
    stats: {
      modelSpace: modelEnts.length,
      fromBlocks,
      blocks: Object.keys(blocks).length,
      skipped,
      maxDepth,
    },
    warnings,
  }
}

/** 읽어들인 것의 전체 범위. 화면 맞춤에 쓴다. */
export function extentsOf(ents: Entity[]) {
  let minX = Infinity
  let minY = Infinity
  let maxX = -Infinity
  let maxY = -Infinity
  const see = (p: Pt) => {
    minX = Math.min(minX, p[0])
    minY = Math.min(minY, p[1])
    maxX = Math.max(maxX, p[0])
    maxY = Math.max(maxY, p[1])
  }
  for (const e of ents) {
    if (e.type === 'LINE') {
      see(e.a)
      see(e.b)
    } else if (e.type === 'PLINE') e.pts.forEach(see)
    else if (e.type === 'CIRCLE' || e.type === 'ARC') {
      see([e.c[0] - e.r, e.c[1] - e.r])
      see([e.c[0] + e.r, e.c[1] + e.r])
    } else if (e.type === 'TEXT') see(e.p)
  }
  return { minX, minY, maxX, maxY }
}

void polyArea
