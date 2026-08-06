import { useMemo } from 'react'
import { aciToHex } from '../cad/layers'
import { dist, rad, type Entity, type Pt } from '../cad/doc'

/**
 * 특성 팔레트 (Ctrl+1).
 *
 * ★오토캐드에서 제일 자주 여는 창이다.
 *   객체를 고르고 여기서 도면층·색을 바꾼다. 명령을 안 쓰고 바로 고친다.
 *
 * ★읽기 전용이면 만들 이유가 없다.
 *   값을 보여만 주는 특성 창은 오토캐드의 특성 창이 아니라 그냥 정보표다.
 *   그래서 도면층·색과 형상 값(반지름, 끝점 좌표 등)을 여기서 고칠 수 있게 했다.
 *
 * ★여럿 골랐을 때 값이 서로 다르면 *다양함* 이라고 쓴다.
 *   빈칸으로 두면 "값이 없다" 로 읽힌다. 오토캐드가 굳이 저 말을 쓰는 이유가 그거다.
 *   그 상태에서 값을 새로 넣으면 고른 것 전부에 적용된다.
 */

const VARIES = '*다양함*'

type Row =
  | { kind: 'head'; label: string }
  | {
      kind: 'text'
      label: string
      value: string
      onSet?: (v: string) => void
      readOnly?: boolean
    }
  | {
      kind: 'select'
      label: string
      value: string
      options: { value: string; label: string; swatch?: string }[]
      onSet: (v: string) => void
    }

const TYPE_LABEL: Record<Entity['type'], string> = {
  LINE: '선',
  PLINE: '폴리선',
  CIRCLE: '원',
  ARC: '호',
  TEXT: '문자',
  WALL: '벽',
  SPACE: '실',
  DOOR: '문',
}

/** 여러 객체에서 같은 값을 뽑는다. 하나라도 다르면 null. */
function common<T>(items: Entity[], get: (e: Entity) => T): T | null {
  if (items.length === 0) return null
  const first = get(items[0])
  for (const e of items) if (get(e) !== first) return null
  return first
}

const num = (v: number) => (Number.isFinite(v) ? v.toFixed(4).replace(/\.?0+$/, '') : '')

export function PropertiesPalette({
  sel,
  entities,
  layers,
  onChange,
  onClose,
}: {
  sel: string[]
  entities: Entity[]
  layers: string[]
  /** 고친 결과를 문서에 반영한다. 되돌리기 한 단계로 묶인다. */
  onChange: (next: Entity[]) => void
  onClose: () => void
}) {
  const picked = useMemo(
    () => entities.filter((e) => sel.includes(e.id)),
    [entities, sel],
  )

  /** 고른 것 전부에 같은 손질을 한다. */
  const patch = (fn: (e: Entity) => Entity) => {
    const ids = new Set(picked.map((e) => e.id))
    onChange(entities.map((e) => (ids.has(e.id) ? fn(e) : e)))
  }

  const rows: Row[] = []

  if (picked.length === 0) {
    rows.push({ kind: 'head', label: '선택 없음' })
    rows.push({ kind: 'text', label: '객체 수', value: entities.length.toLocaleString(), readOnly: true })
    rows.push({
      kind: 'text',
      label: '도면층 수',
      value: String(layers.length),
      readOnly: true,
    })
  } else {
    const t = common(picked, (e) => e.type)
    rows.push({
      kind: 'head',
      label:
        picked.length === 1
          ? TYPE_LABEL[picked[0].type]
          : `${t ? TYPE_LABEL[t] : '여러 종류'} (${picked.length}개)`,
    })

    // ── 일반 ──
    rows.push({ kind: 'head', label: '일반' })

    const lay = common(picked, (e) => e.layer)
    rows.push({
      kind: 'select',
      label: '도면층',
      value: lay ?? VARIES,
      options: [
        ...(lay === null ? [{ value: VARIES, label: VARIES }] : []),
        ...layers.map((l) => ({ value: l, label: l })),
      ],
      onSet: (v) => {
        if (v === VARIES) return
        patch((e) => ({ ...e, layer: v }))
      },
    })

    const col = common(picked, (e) => e.color ?? 0)
    rows.push({
      kind: 'select',
      label: '색상',
      value: col === null ? VARIES : String(col),
      options: [
        ...(col === null ? [{ value: VARIES, label: VARIES }] : []),
        { value: '0', label: 'ByLayer' },
        { value: '1', label: '빨강', swatch: aciToHex(1) },
        { value: '2', label: '노랑', swatch: aciToHex(2) },
        { value: '3', label: '초록', swatch: aciToHex(3) },
        { value: '4', label: '하늘', swatch: aciToHex(4) },
        { value: '5', label: '파랑', swatch: aciToHex(5) },
        { value: '6', label: '자홍', swatch: aciToHex(6) },
        { value: '7', label: '흰색', swatch: aciToHex(7) },
        { value: '8', label: '회색', swatch: aciToHex(8) },
      ],
      onSet: (v) => {
        if (v === VARIES) return
        patch((e) => ({ ...e, color: Number(v) }))
      },
    })

    // ── 형상 ──
    // 하나만 골랐을 때만 낸다. 여럿의 좌표를 한 칸에 넣는 건 뜻이 없다.
    if (picked.length === 1) {
      const e = picked[0]
      rows.push({ kind: 'head', label: '형상' })

      const setPt = (key: 'a' | 'b' | 'c' | 'p', i: 0 | 1) => (v: string) => {
        const n = Number(v)
        if (!Number.isFinite(n)) return
        patch((x) => {
          const cur = (x as unknown as Record<string, Pt>)[key]
          if (!cur) return x
          const np: Pt = i === 0 ? [n, cur[1]] : [cur[0], n]
          return { ...x, [key]: np } as Entity
        })
      }

      if (e.type === 'LINE') {
        rows.push({ kind: 'text', label: '시작 X', value: num(e.a[0]), onSet: setPt('a', 0) })
        rows.push({ kind: 'text', label: '시작 Y', value: num(e.a[1]), onSet: setPt('a', 1) })
        rows.push({ kind: 'text', label: '끝 X', value: num(e.b[0]), onSet: setPt('b', 0) })
        rows.push({ kind: 'text', label: '끝 Y', value: num(e.b[1]), onSet: setPt('b', 1) })
        rows.push({ kind: 'text', label: '델타 X', value: num(e.b[0] - e.a[0]), readOnly: true })
        rows.push({ kind: 'text', label: '델타 Y', value: num(e.b[1] - e.a[1]), readOnly: true })
        rows.push({ kind: 'text', label: '길이', value: num(dist(e.a, e.b)), readOnly: true })
        rows.push({
          kind: 'text',
          label: '각도',
          value: num(((Math.atan2(e.b[1] - e.a[1], e.b[0] - e.a[0]) / rad(1)) + 360) % 360),
          readOnly: true,
        })
      } else if (e.type === 'CIRCLE') {
        rows.push({ kind: 'text', label: '중심 X', value: num(e.c[0]), onSet: setPt('c', 0) })
        rows.push({ kind: 'text', label: '중심 Y', value: num(e.c[1]), onSet: setPt('c', 1) })
        rows.push({
          kind: 'text',
          label: '반지름',
          value: num(e.r),
          onSet: (v) => {
            const n = Number(v)
            if (n > 0) patch((x) => (x.type === 'CIRCLE' ? { ...x, r: n } : x))
          },
        })
        rows.push({ kind: 'text', label: '지름', value: num(e.r * 2), readOnly: true })
        rows.push({ kind: 'text', label: '둘레', value: num(2 * Math.PI * e.r), readOnly: true })
        rows.push({ kind: 'text', label: '면적', value: num(Math.PI * e.r * e.r), readOnly: true })
      } else if (e.type === 'ARC') {
        rows.push({ kind: 'text', label: '중심 X', value: num(e.c[0]), onSet: setPt('c', 0) })
        rows.push({ kind: 'text', label: '중심 Y', value: num(e.c[1]), onSet: setPt('c', 1) })
        rows.push({ kind: 'text', label: '반지름', value: num(e.r), readOnly: true })
        rows.push({ kind: 'text', label: '시작 각도', value: num(e.a0), readOnly: true })
        rows.push({ kind: 'text', label: '끝 각도', value: num(e.a1), readOnly: true })
      } else if (e.type === 'TEXT') {
        rows.push({
          kind: 'text',
          label: '내용',
          value: e.s,
          onSet: (v) => patch((x) => (x.type === 'TEXT' ? { ...x, s: v } : x)),
        })
        rows.push({ kind: 'text', label: '위치 X', value: num(e.p[0]), onSet: setPt('p', 0) })
        rows.push({ kind: 'text', label: '위치 Y', value: num(e.p[1]), onSet: setPt('p', 1) })
        rows.push({
          kind: 'text',
          label: '높이',
          value: num(e.h),
          onSet: (v) => {
            const n = Number(v)
            if (n > 0) patch((x) => (x.type === 'TEXT' ? { ...x, h: n } : x))
          },
        })
        rows.push({
          kind: 'text',
          label: '회전',
          value: num(e.rot),
          onSet: (v) => {
            const n = Number(v)
            if (Number.isFinite(n)) patch((x) => (x.type === 'TEXT' ? { ...x, rot: n } : x))
          },
        })
      } else if (e.type === 'PLINE') {
        rows.push({ kind: 'text', label: '정점 수', value: String(e.pts.length), readOnly: true })
        rows.push({ kind: 'text', label: '닫힘', value: e.closed ? '예' : '아니오', readOnly: true })
        let len = 0
        for (let i = 0; i < e.pts.length - 1; i++) len += dist(e.pts[i], e.pts[i + 1])
        if (e.closed && e.pts.length > 2) len += dist(e.pts[e.pts.length - 1], e.pts[0])
        rows.push({ kind: 'text', label: '길이', value: num(len), readOnly: true })
      } else if (e.type === 'WALL') {
        rows.push({
          kind: 'text',
          label: '두께',
          value: num(e.width),
          onSet: (v) => {
            const n = Number(v)
            if (n > 0) patch((x) => (x.type === 'WALL' ? { ...x, width: n } : x))
          },
        })
        rows.push({ kind: 'text', label: '길이', value: num(dist(e.a, e.b)), readOnly: true })
      } else if (e.type === 'SPACE') {
        rows.push({
          kind: 'text',
          label: '실명',
          value: e.name,
          onSet: (v) => patch((x) => (x.type === 'SPACE' ? { ...x, name: v } : x)),
        })
        rows.push({
          kind: 'text',
          label: '실번호',
          value: e.no,
          onSet: (v) => patch((x) => (x.type === 'SPACE' ? { ...x, no: v } : x)),
        })
        rows.push({ kind: 'text', label: '면적 m²', value: num(e.area / 1e6), readOnly: true })
      } else if (e.type === 'DOOR') {
        rows.push({
          kind: 'text',
          label: '폭',
          value: num(e.width),
          onSet: (v) => {
            const n = Number(v)
            if (n > 0) patch((x) => (x.type === 'DOOR' ? { ...x, width: n } : x))
          },
        })
        rows.push({ kind: 'text', label: '인터락', value: e.interlock ? '예' : '아니오', readOnly: true })
      }
    }
  }

  return (
    <div className="palette props">
      <div className="palette-head">
        <span>특성</span>
        <button title="닫기 (Ctrl+1)" onClick={onClose}>
          ✕
        </button>
      </div>
      <div className="palette-body">
        {rows.map((r, i) =>
          r.kind === 'head' ? (
            <div className="prop-head" key={i}>
              {r.label}
            </div>
          ) : r.kind === 'select' ? (
            <label className="prop-row" key={i}>
              <span>{r.label}</span>
              <select value={r.value} onChange={(e) => r.onSet(e.target.value)}>
                {r.options.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </label>
          ) : (
            <label className="prop-row" key={i}>
              <span>{r.label}</span>
              <input
                value={r.value}
                readOnly={r.readOnly || !r.onSet}
                className={r.readOnly || !r.onSet ? 'ro' : ''}
                onChange={(e) => r.onSet?.(e.target.value)}
                spellCheck={false}
              />
            </label>
          ),
        )}
      </div>
    </div>
  )
}
