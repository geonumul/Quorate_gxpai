import { ARROWS, DOORS, type FloorId, type Room } from '../data/demoPlan'
import { L, LINETYPES, LTSCALE, type CadLayer, type LayerKey } from './layers'
import { entSegments, type Entity } from './doc'
import { encodeCp949 } from './cp949'
import type { ExportProfile } from './profiles'

/**
 * DXF R12(AC1009) ASCII 작성기.
 *
 * R12 를 고르는 이유는 하나다. 손으로 쓸 수 있는 형식 중 가장 널리 열린다.
 * AutoCAD, BricsCAD, ZWCAD, LibreCAD, ezdxf 전부 읽는다.
 * R13 이상은 핸들과 객체 사전이 필요해서 직접 쓰면 깨질 여지가 커진다.
 *
 * 좌표는 1:1 실척 밀리미터, 모델공간에 그대로 넣는다. 축척은 출력할 때 정한다.
 * 문자 높이는 용지 기준(mm)에 출력축척을 곱한 값을 쓴다.
 */

const TEXT_STYLE = 'GXPAI'

export interface DxfInput {
  rooms: Room[]
  floor: FloorId
  facility: string
  drawingNo: string
  violationRoomNos: Set<string>
  profile: ExportProfile
  /** 출력 축척 분모. 문자·화살표 크기를 여기에 맞춘다. */
  scale: number
  /**
   * 작업 화면에서 편집한 엔티티. 주면 이쪽이 나간다.
   * 화면에서 고친 것이 파일에 그대로 반영돼야 한다. 안 그러면 편집이 무의미하다.
   */
  entities?: Entity[]
}

export interface DxfReport {
  fileName: string
  entities: number
  layers: { name: string; color: number; source: '상대 표준' | '신규 생성'; desc: string }[]
  droppedChars: number
  notes: string[]
}

export function buildDxf(input: DxfInput): { bytes: Uint8Array<ArrayBuffer>; report: DxfReport } {
  const { rooms, floor, facility, drawingNo, violationRoomNos, profile, scale } = input
  const edited = input.entities
  const doors = DOORS.filter((d) => d.floor === floor)
  const arrows = ARROWS.filter((a) => a.floor === floor)

  /** 용지 mm → 모형 mm */
  const pm = (mm: number) => mm * scale

  // ── 레이어 확정 ────────────────────────────────────────
  const usedKeys: LayerKey[] = [
    'wallExt',
    'wallInt',
    'door',
    'dim',
    'textM',
    'textS',
    'gxpRoom',
    'gxpGrade',
    'gxpPres',
    'gxpTag',
    'gxpViol',
    // 중심선·숨은선은 선종류가 CONTINUOUS 가 아니다. 정의를 같이 실어야
    // 상대 도면에서 점선으로 제대로 보인다.
    'center',
    'hidden',
  ]
  if (profile.includeSheet) usedKeys.push('form', 'title', 'symb')

  const resolved = new Map<LayerKey, { name: string; def: CadLayer; mapped: boolean }>()
  for (const key of usedKeys) {
    const def = L[key] as CadLayer
    const mapped = profile.layerMap[key]
    resolved.set(key, { name: mapped ?? def.name, def, mapped: !!mapped })
  }
  const ln = (key: LayerKey) => resolved.get(key)!.name

  // ── 본문 ───────────────────────────────────────────────
  const out: string[] = []
  let entities = 0
  const g = (code: number, value: string | number) => {
    out.push(String(code))
    out.push(typeof value === 'number' ? fmt(value) : value)
  }

  const line = (layer: string, x1: number, y1: number, x2: number, y2: number) => {
    g(0, 'LINE')
    g(8, layer)
    g(10, x1)
    g(20, y1)
    g(30, 0)
    g(11, x2)
    g(21, y2)
    g(31, 0)
    entities++
  }

  /** 시작각 → 끝각(도, 반시계). CAD 의 ARC 는 항상 반시계다. */
  const arc = (layer: string, cx: number, cy: number, r: number, a0: number, a1: number) => {
    g(0, 'ARC')
    g(8, layer)
    g(10, cx)
    g(20, cy)
    g(30, 0)
    g(40, r)
    g(50, a0)
    g(51, a1)
    entities++
  }

  const polyline = (
    layer: string,
    pts: [number, number][],
    closed: boolean,
    bulge?: number[],
  ) => {
    g(0, 'POLYLINE')
    g(8, layer)
    g(66, 1)
    g(70, closed ? 1 : 0)
    g(10, 0)
    g(20, 0)
    g(30, 0)
    pts.forEach(([x, y], i) => {
      g(0, 'VERTEX')
      g(8, layer)
      g(10, x)
      g(20, y)
      g(30, 0)
      // 그룹코드 42 = 볼록도. 0 이면 직선이라 굳이 쓰지 않는다.
      const b = bulge?.[i]
      if (b !== undefined && Math.abs(b) > 1e-12) g(42, b)
    })
    g(0, 'SEQEND')
    g(8, layer)
    entities++
  }

  /** 채워진 삼각형·사각형. 화살촉에 쓴다. */
  const solid = (layer: string, pts: [number, number][]) => {
    const p = [...pts]
    if (p.length === 3) p.push(p[2])
    g(0, 'SOLID')
    g(8, layer)
    g(10, p[0][0])
    g(20, p[0][1])
    g(30, 0)
    g(11, p[1][0])
    g(21, p[1][1])
    g(31, 0)
    g(12, p[3][0])
    g(22, p[3][1])
    g(32, 0)
    g(13, p[2][0])
    g(23, p[2][1])
    g(33, 0)
    entities++
  }

  type HAlign = 'left' | 'center' | 'right'
  type VAlign = 'base' | 'bottom' | 'middle' | 'top'
  /**
   * ★수직 기준을 늘 2(중앙)로 박으면 안 된다.
   *   읽어들인 문자는 저마다 기준이 다르다. 밑선 기준으로 적힌 글자를 중앙 기준으로
   *   내보내면 왕복할 때마다 글자 높이의 절반씩 위로 밀린다.
   *   그리고 72/73 이 0 이 아니면 AutoCAD 는 그룹 10 이 아니라 **11** 을 본다.
   *   그래서 11 도 같이 써야 한다.
   */
  const text = (
    layer: string,
    x: number,
    y: number,
    h: number,
    s: string,
    align: HAlign = 'center',
    valign: VAlign = 'middle',
  ) => {
    const code = align === 'left' ? 0 : align === 'center' ? 1 : 2
    const vcode = valign === 'bottom' ? 1 : valign === 'middle' ? 2 : valign === 'top' ? 3 : 0
    g(0, 'TEXT')
    g(8, layer)
    g(10, x)
    g(20, y)
    g(30, 0)
    g(40, h)
    g(1, s)
    g(7, TEXT_STYLE)
    g(72, code)
    g(73, vcode)
    if (code !== 0 || vcode !== 0) {
      g(11, x)
      g(21, y)
      g(31, 0)
    }
    entities++
  }

  // 도면 범위
  let minX = Infinity
  let minY = Infinity
  let maxX = -Infinity
  let maxY = -Infinity
  for (const r of rooms) {
    for (const [x, y] of r.poly) {
      minX = Math.min(minX, x)
      minY = Math.min(minY, y)
      maxX = Math.max(maxX, x)
      maxY = Math.max(maxY, y)
    }
  }

  // ── HEADER ─────────────────────────────────────────────
  g(0, 'SECTION')
  g(2, 'HEADER')
  g(9, '$ACADVER')
  g(1, 'AC1009')
  g(9, '$DWGCODEPAGE')
  g(3, 'ANSI_949')
  g(9, '$INSBASE')
  g(10, 0)
  g(20, 0)
  g(30, 0)
  g(9, '$EXTMIN')
  g(10, minX)
  g(20, minY)
  g(30, 0)
  g(9, '$EXTMAX')
  g(10, maxX)
  g(20, maxY)
  g(30, 0)
  g(9, '$LUNITS')
  g(70, 2)
  g(9, '$LTSCALE')
  g(40, LTSCALE)
  g(9, '$CELTSCALE')
  g(40, 1)
  g(9, '$INSUNITS')
  g(70, 4) // 밀리미터
  g(0, 'ENDSEC')

  // ── TABLES ─────────────────────────────────────────────
  g(0, 'SECTION')
  g(2, 'TABLES')

  // 이 도면이 실제로 쓰는 선종류만 정의한다.
  const usedLtypes = new Set<string>(['CONTINUOUS'])
  for (const [, v] of resolved) usedLtypes.add(v.def.ltype ?? 'CONTINUOUS')

  g(0, 'TABLE')
  g(2, 'LTYPE')
  g(70, usedLtypes.size)
  for (const name of usedLtypes) {
    const lt = LINETYPES[name] ?? LINETYPES.CONTINUOUS
    g(0, 'LTYPE')
    g(2, name)
    g(70, 0)
    g(3, lt.desc)
    g(72, 65) // 'A' 정렬. 규격상 이 값만 쓴다
    g(73, lt.dashes.length)
    g(40, lt.total)
    // 그룹코드 49 를 선분 수만큼 반복한다. 음수는 빈 구간이다.
    for (const d of lt.dashes) g(49, d)
  }
  g(0, 'ENDTAB')

  g(0, 'TABLE')
  g(2, 'LAYER')
  g(70, resolved.size + 1)
  g(0, 'LAYER')
  g(2, '0')
  g(70, 0)
  g(62, 7)
  g(6, 'CONTINUOUS')
  for (const [, v] of resolved) {
    g(0, 'LAYER')
    g(2, v.name)
    g(70, 0)
    g(62, v.def.color)
    g(6, v.def.ltype ?? 'CONTINUOUS')
  }
  g(0, 'ENDTAB')

  g(0, 'TABLE')
  g(2, 'STYLE')
  g(70, 1)
  g(0, 'STYLE')
  g(2, TEXT_STYLE)
  g(70, 0)
  g(40, 0)
  g(41, 0.9)
  g(50, 0)
  g(71, 0)
  g(42, pm(3))
  g(3, 'malgun.ttf')
  g(4, '')
  g(0, 'ENDTAB')

  g(0, 'ENDSEC')

  // ── ENTITIES ───────────────────────────────────────────
  g(0, 'SECTION')
  g(2, 'ENTITIES')

  if (edited && edited.length > 0) {
    // ── 편집본 내보내기 ──
    // 엔티티가 이미 레이어를 들고 있다. 프로파일 매핑은 이름 대조로 건다.
    const nameMap = new Map<string, string>()
    for (const [key, v] of resolved) nameMap.set((L[key] as CadLayer).name, v.name)
    const lay = (n: string) => nameMap.get(n) ?? n

    for (const e of edited) {
      switch (e.type) {
        case 'LINE':
          line(lay(e.layer), e.a[0], e.a[1], e.b[0], e.b[1])
          break
        case 'PLINE':
          polyline(lay(e.layer), e.pts, e.closed, e.bulge)
          break
        case 'CIRCLE':
          g(0, 'CIRCLE')
          g(8, lay(e.layer))
          g(10, e.c[0])
          g(20, e.c[1])
          g(30, 0)
          g(40, e.r)
          entities++
          break
        case 'ARC':
          arc(lay(e.layer), e.c[0], e.c[1], e.r, e.a0, e.a1)
          break
        case 'TEXT':
          text(lay(e.layer), e.p[0], e.p[1], e.h, e.s, e.align, e.valign ?? 'base')
          break
      }
    }
    // 범위를 편집본 기준으로 다시 잡는다
    for (const e of edited) {
      const pts =
        e.type === 'TEXT'
          ? [e.p]
          : e.type === 'CIRCLE' || e.type === 'ARC'
            ? [
                [e.c[0] - e.r, e.c[1] - e.r] as [number, number],
                [e.c[0] + e.r, e.c[1] + e.r] as [number, number],
              ]
            : entSegments(e).flat()
      for (const [x, y] of pts) {
        minX = Math.min(minX, x)
        minY = Math.min(minY, y)
        maxX = Math.max(maxX, x)
        maxY = Math.max(maxY, y)
      }
    }
  } else {
  // 실 경계
  for (const r of rooms) {
    polyline(ln('gxpRoom'), r.poly, true)
  }
  // 내벽·외벽
  for (const r of rooms) {
    polyline(ln('wallInt'), r.poly, true)
  }
  polyline(
    ln('wallExt'),
    [
      [minX, minY],
      [maxX, minY],
      [maxX, maxY],
      [minX, maxY],
    ],
    true,
  )

  // 문
  for (const d of doors) {
    const half = d.width / 2
    if (d.axis === 'h') {
      const hx = d.x - half
      line(ln('door'), hx, d.y, hx, d.y + d.swing * d.width)
      const a0 = d.swing > 0 ? 0 : -90
      arc(ln('door'), hx, d.y, d.width, a0, a0 + 90)
    } else {
      const hy = d.y - half
      line(ln('door'), d.x, hy, d.x + d.swing * d.width, hy)
      const a0 = d.swing > 0 ? 0 : 90
      arc(ln('door'), d.x, hy, d.width, a0, a0 + 90)
    }
    if (d.interlock) {
      const s = pm(2)
      polyline(
        ln('door'),
        [
          [d.x - s, d.y - s],
          [d.x + s, d.y - s],
          [d.x + s, d.y + s],
          [d.x - s, d.y + s],
        ],
        true,
      )
    }
  }

  // 차압 방향
  for (const a of arrows) {
    const [x1, y1] = a.from
    const [x2, y2] = a.to
    const ang = Math.atan2(y2 - y1, x2 - x1)
    const h = pm(2.5)
    const bx = x2 - Math.cos(ang) * h
    const by = y2 - Math.sin(ang) * h
    line(ln('gxpPres'), x1, y1, bx, by)
    const w = h * 0.36
    solid(ln('gxpPres'), [
      [x2, y2],
      [bx - Math.sin(ang) * w, by + Math.cos(ang) * w],
      [bx + Math.sin(ang) * w, by - Math.cos(ang) * w],
    ])
  }

  // 실명표
  for (const r of rooms) {
    const xs = r.poly.map((p) => p[0])
    const ys = r.poly.map((p) => p[1])
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2
    const cy = (Math.min(...ys) + Math.max(...ys)) / 2
    text(ln('textM'), cx, cy + pm(4), pm(3.5), r.no)
    text(ln('textM'), cx, cy, pm(3), r.name)
    text(ln('textS'), cx, cy - pm(4), pm(2.5), `${r.areaM2.toFixed(1)} m2`)
    text(ln('gxpGrade'), cx, cy - pm(8), pm(2.5), `등급 ${r.grade} / ${r.pressure} Pa`)
  }

  // 검수 지적
  for (const r of rooms) {
    if (!violationRoomNos.has(r.no)) continue
    const xs = r.poly.map((p) => p[0])
    const ys = r.poly.map((p) => p[1])
    const x0 = Math.min(...xs) + pm(3)
    const x1 = Math.max(...xs) - pm(3)
    const y0 = Math.min(...ys) + pm(3)
    const y1 = Math.max(...ys) - pm(3)
    polyline(
      ln('gxpViol'),
      [
        [x0, y0],
        [x1, y0],
        [x1, y1],
        [x0, y1],
      ],
      true,
    )
    text(ln('gxpViol'), (x0 + x1) / 2, y1 - pm(4), pm(3), '검수 지적')
  }

  // 치수 (분해된 선·문자. DIMENSION 엔티티는 치수스타일 표가 필요해 쓰지 않는다)
  {
    const y = minY - pm(12)
    line(ln('dim'), minX, y, maxX, y)
    line(ln('dim'), minX, minY, minX, y - pm(2))
    line(ln('dim'), maxX, minY, maxX, y - pm(2))
    text(ln('dim'), (minX + maxX) / 2, y + pm(2.5), pm(2.5), String(Math.round(maxX - minX)))
    const x = minX - pm(12)
    line(ln('dim'), x, minY, x, maxY)
    text(ln('dim'), x - pm(2.5), (minY + maxY) / 2, pm(2.5), String(Math.round(maxY - minY)))
  }
  }

  // 도곽·표제란
  if (profile.includeSheet) {
    const PW = pm(841)
    const PH = pm(594)
    const cx = (minX + maxX) / 2
    const cy = (minY + maxY) / 2
    const sx0 = cx - PW / 2
    const sy0 = cy - PH / 2
    const fx0 = sx0 + pm(20)
    const fy0 = sy0 + pm(10)
    const fx1 = sx0 + PW - pm(10)
    const fy1 = sy0 + PH - pm(10)
    polyline(
      ln('form'),
      [
        [fx0, fy0],
        [fx1, fy0],
        [fx1, fy1],
        [fx0, fy1],
      ],
      true,
    )
    const tw = pm(180)
    const th = pm(58)
    polyline(
      ln('title'),
      [
        [fx1 - tw, fy0],
        [fx1, fy0],
        [fx1, fy0 + th],
        [fx1 - tw, fy0 + th],
      ],
      true,
    )
    const rows: [string, string][] = [
      ['발 주 처', '코루제약 주식회사'],
      ['공 사 명', facility],
      ['도 면 명', `${floor} 청정등급 구획도`],
      ['축    척', `1 : ${scale}`],
      ['작 성 일', '2026-07-31'],
    ]
    rows.forEach((r, i) => {
      const ry = fy0 + th - pm(8) * (i + 1) + pm(4)
      text(ln('title'), fx1 - tw + pm(15), ry, pm(2.8), r[0])
      text(ln('title'), fx1 - tw + pm(33), ry, pm(3), r[1], 'left')
    })
    text(ln('title'), fx1 - pm(4), fy0 + pm(4), pm(5), drawingNo, 'right')
  }

  g(0, 'ENDSEC')
  g(0, 'EOF')

  // ── 인코딩 ─────────────────────────────────────────────
  const body = out.join('\r\n') + '\r\n'
  const { bytes, dropped } = encodeCp949(body)

  const notes = [
    '좌표는 1:1 실척 밀리미터, 모델공간 기준이다.',
    edited && edited.length > 0
      ? `작업 화면에서 편집한 객체 ${edited.length}개를 그대로 내보냈다.`
      : '작업 화면 편집분 없이 원본 도면 데이터로 내보냈다.',
    `선종류 축척(LTSCALE) ${LTSCALE}. 중심선은 CENTER 선종류로 나간다.`,
    '치수는 DIMENSION 이 아니라 선과 문자로 분해해 넣었다. 상대 도면의 치수스타일을 건드리지 않기 위해서다.',
    `문자 높이는 출력 1:${scale} 기준으로 계산했다. 다른 축척으로 출력하면 문자 크기를 다시 맞춰야 한다.`,
  ]
  if (!profile.includeSheet) {
    notes.push('도곽과 표제란은 넣지 않았다. 상대 도면에 외부참조로 얹으면 그쪽 도곽이 그대로 쓰인다.')
  }
  if (dropped > 0) {
    notes.push(`CP949 로 표현할 수 없는 글자 ${dropped}자를 물음표로 바꿨다.`)
  }

  const report: DxfReport = {
    fileName: `GXPAI_${floor}_${profile.id}_1-${scale}.dxf`,
    entities,
    layers: [...resolved.values()].map((v) => ({
      name: v.name,
      color: v.def.color,
      source: v.mapped ? '상대 표준' : '신규 생성',
      desc: v.def.desc,
    })),
    droppedChars: dropped,
    notes,
  }

  return { bytes, report }
}

/** DXF 는 지수 표기를 싫어한다. 고정 소수점으로 쓴다. */
function fmt(n: number): string {
  if (!Number.isFinite(n)) return '0.0'
  return n.toFixed(6).replace(/\.?0+$/, (m) => (m.startsWith('.') ? '.0' : ''))
}
