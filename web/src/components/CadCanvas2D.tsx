import { useEffect, useMemo, useRef } from 'react'
import { bboxOfEnt, doorPlacement, rad, wallFaceSegments, type Entity } from '../cad/doc'
import { aciToHex, ALL_LAYERS, dashesFor } from '../cad/layers'

/**
 * 도면 본체를 Canvas 2D 로 그린다.
 *
 * 왜 SVG 를 버렸나: 엔티티 하나가 DOM 노드 하나가 된다.
 * 예건사 청정도는 77만 개다. 브라우저가 그 노드를 만들다 죽는다.
 * Canvas 는 노드를 안 만들고 픽셀만 찍으므로 같은 수를 수십 밀리초에 그린다.
 *
 * 커서·선택상자·그립처럼 몇 개 안 되고 자주 바뀌는 것은 SVG 로 남겨 뒀다.
 * 그쪽은 DOM 이 편하고 개수가 적어 문제가 안 된다.
 */

const ACI = new Map(ALL_LAYERS.map((l) => [l.name, l.color]))

/** 도면에서 읽어온 레이어 색을 기억한다. 우리 표준에 없는 이름도 색이 있어야 한다. */
export type LayerColors = Map<string, string>

interface Props {
  entities: Entity[]
  layerColors?: LayerColors
  view: { k: number; tx: number; ty: number }
  size: { w: number; h: number }
  selected: Set<string>
  hoverId?: string | null
  bandHits?: Set<string>
  /**
   * 꺼졌거나 동결된 도면층. 여기 든 레이어는 아예 안 그린다.
   * ★상태막대·콤보의 스위치가 화면을 안 바꾸면 그건 스위치가 아니다.
   */
  hiddenLayers?: Set<string>
  /**
   * 그리드 간격 (도면 단위). 0 이거나 없으면 안 그린다.
   *
   * ★그리드는 반드시 **도형보다 먼저** 그려야 한다.
   *   전에는 SVG 겹판에 그렸는데, SVG 는 캔버스 위에 있다.
   *   그러니 격자선이 도형을 덮어써서 선이 격자와 만나는 자리마다 한 칸씩 파였다.
   *   그 결과 **실선이 점선처럼 보였다.** 선을 그리는 코드는 멀쩡했고
   *   범인은 그 위에 덮인 격자였다.
   */
  gridStep?: number
  /**
   * 도면에서 읽어온 레이어의 색번호(ACI). 선가중치를 CTB 에서 찾을 때 쓴다.
   * layerColors 는 이미 hex 로 바뀐 값이라 거기서는 색번호를 되찾을 수 없다.
   */
  layerAci?: Map<string, number>
  /**
   * 색번호 → 출력 선굵기(mm). CTB 에서 온다. 없으면 전부 가는 선으로 그린다.
   * ★상태막대의 선가중치 토글이 화면을 안 바꾸면 그건 장식이다.
   *   오토캐드는 이걸 켜면 벽이 굵어지고 보조선이 가늘어져 도면이 확 읽힌다.
   */
  penFor?: (aci: number) => number
  /** 레이어별 선종류. 엔티티가 스스로 안 정했을 때 쓴다. */
  layerLtype?: Map<string, string>
  /** 선종류 무늬 축척 ($LTSCALE). 무늬 길이에 곱한다. */
  ltScale?: number
  bg: string
  /**
   * 지금 화면을 끌거나 굴리는 중인가.
   *
   * ★참이면 도형을 다시 안 그린다. 직전에 그려 둔 그림을 옮기고 늘리기만 한다.
   *   62만 개를 1초에 60번 다시 그리면 손을 못 따라온다.
   *   지도를 밀 때마다 지도를 새로 그리는 것과 같다. 이미 그린 걸 밀면 된다.
   *   손을 떼면 그때 그 자리 기준으로 한 번 제대로 그린다.
   */
  interacting?: boolean
  /** 화면에 그린 개수를 알려준다 */
  onStats?: (drawn: number, total: number) => void
}

interface Indexed {
  e: Entity
  x0: number
  y0: number
  x1: number
  y1: number
}

/**
 * 격자 공간 색인.
 *
 * 없으면 화면이 바뀔 때마다 전체를 훑는다. 62만 개면 매 프레임 62만 번이라
 * 끌 때 눈에 띄게 늦는다. 격자로 나눠 두면 보이는 칸만 본다.
 * 셀 하나에 여러 번 담기지 않도록 훑을 때 표시를 남긴다.
 */
class GridIndex {
  private cell: number
  private map = new Map<number, Indexed[]>()
  private minX = 0
  private minY = 0
  private stamp = new Int32Array(0)
  private tick = 0

  constructor(items: Indexed[]) {
    let x0 = Infinity
    let y0 = Infinity
    let x1 = -Infinity
    let y1 = -Infinity
    for (const it of items) {
      if (it.x0 < x0) x0 = it.x0
      if (it.y0 < y0) y0 = it.y0
      if (it.x1 > x1) x1 = it.x1
      if (it.y1 > y1) y1 = it.y1
    }
    if (!Number.isFinite(x0)) {
      x0 = y0 = 0
      x1 = y1 = 1
    }
    this.minX = x0
    this.minY = y0
    // 칸 하나에 평균 30개쯤 들어가게 잡는다
    const target = Math.max(1, Math.ceil(Math.sqrt(items.length / 30)))
    this.cell = Math.max((x1 - x0) / target, (y1 - y0) / target, 1)
    this.stamp = new Int32Array(items.length)
    items.forEach((it, i) => {
      ;(it as any).__i = i
      const cx0 = Math.floor((it.x0 - this.minX) / this.cell)
      const cy0 = Math.floor((it.y0 - this.minY) / this.cell)
      const cx1 = Math.floor((it.x1 - this.minX) / this.cell)
      const cy1 = Math.floor((it.y1 - this.minY) / this.cell)
      // 아주 큰 객체가 수천 칸에 걸치면 색인이 폭발한다. 그런 건 전역 목록에 둔다.
      if ((cx1 - cx0 + 1) * (cy1 - cy0 + 1) > 400) {
        this.push(-1, it)
        return
      }
      for (let cx = cx0; cx <= cx1; cx++) {
        for (let cy = cy0; cy <= cy1; cy++) this.push(cx * 73856093 ^ (cy * 19349663), it)
      }
    })
  }

  private push(key: number, it: Indexed) {
    const a = this.map.get(key)
    if (a) a.push(it)
    else this.map.set(key, [it])
  }

  query(x0: number, y0: number, x1: number, y1: number, out: Indexed[]) {
    this.tick++
    const t = this.tick
    const big = this.map.get(-1)
    if (big) for (const it of big) out.push(it)
    const cx0 = Math.floor((x0 - this.minX) / this.cell)
    const cy0 = Math.floor((y0 - this.minY) / this.cell)
    const cx1 = Math.floor((x1 - this.minX) / this.cell)
    const cy1 = Math.floor((y1 - this.minY) / this.cell)
    // 너무 넓게 보고 있으면 격자를 도는 것이 더 비싸다. 그때는 전부 훑는다.
    if ((cx1 - cx0 + 1) * (cy1 - cy0 + 1) > 40000) return false
    for (let cx = cx0; cx <= cx1; cx++) {
      for (let cy = cy0; cy <= cy1; cy++) {
        const arr = this.map.get(cx * 73856093 ^ (cy * 19349663))
        if (!arr) continue
        for (const it of arr) {
          const i = (it as any).__i as number
          if (this.stamp[i] === t) continue
          this.stamp[i] = t
          out.push(it)
        }
      }
    }
    return true
  }
}

export function CadCanvas2D({
  entities,
  layerColors,
  view,
  size,
  selected,
  hoverId,
  bandHits,
  hiddenLayers,
  gridStep,
  layerAci,
  penFor,
  layerLtype,
  ltScale = 1,
  interacting = false,
  bg,
  onStats,
}: Props) {
  const ref = useRef<HTMLCanvasElement>(null)

  /**
   * 경계상자를 도면이 바뀔 때 한 번만 계산해 둔다.
   * 매 프레임 다시 계산하면 그것만으로 프레임을 다 쓴다.
   */
  const index = useMemo<Indexed[]>(() => {
    const out: Indexed[] = new Array(entities.length)
    for (let i = 0; i < entities.length; i++) {
      const e = entities[i]
      const b = bboxOfEnt(e)
      out[i] = { e, x0: b.min[0], y0: b.min[1], x1: b.max[0], y1: b.max[1] }
    }
    return out
  }, [entities])

  const grid = useMemo(() => (index.length > 3000 ? new GridIndex(index) : null), [index])
  const scratch = useRef<Indexed[]>([])

  /** 이 객체의 색번호. 0 이면 레이어를 따른다. */
  const aciOf = useMemo(() => {
    return (e: Entity) => e.color || layerAci?.get(e.layer) || ACI.get(e.layer) || 7
  }, [layerAci])

  /** 이 객체에 적용할 선종류 이름. 엔티티 → 레이어 순으로 찾는다. */
  const ltOf = useMemo(() => {
    return (e: Entity) => e.ltype ?? layerLtype?.get(e.layer) ?? 'CONTINUOUS'
  }, [layerLtype])

  const colorOf = useMemo(() => {
    return (e: Entity) => {
      if (e.color) return aciToHex(e.color)
      const fromDoc = layerColors?.get(e.layer)
      if (fromDoc) return fromDoc
      const std = ACI.get(e.layer)
      return aciToHex(std ?? 7)
    }
  }, [layerColors])

  /** 마지막으로 제대로 그린 그림과 그때의 화면 위치. 끌 때 이걸 옮겨 쓴다. */
  const snap = useRef<{ cv: HTMLCanvasElement; view: Props['view'] } | null>(null)
  /** 한 프레임에 한 번만 그리게 막는 문. */
  const pending = useRef(0)

  /**
   * 도형을 실제로 그린다.
   * @param light 간이 그리기. 끄는 동안에는 문자를 건너뛴다.
   */
  const paint = (ctx: CanvasRenderingContext2D, light: boolean) => {
    ctx.fillStyle = bg
    ctx.fillRect(0, 0, size.w, size.h)

    const { k, tx, ty } = view
    // 세계 → 화면. y 는 뒤집는다.
    const sx = (x: number) => x * k + tx
    const sy = (y: number) => -y * k + ty

    const left = -tx / k
    const right = (size.w - tx) / k
    const top = ty / k
    const bottom = (ty - size.h) / k

    // ── 그리드. 도형보다 먼저 그린다 ─────────────────
    if (gridStep && gridStep > 0) {
      const major = gridStep * 5
      const nx = (right - left) / gridStep
      const ny = (top - bottom) / gridStep
      // 너무 촘촘하면 격자가 면이 된다. 그때는 안 그리는 게 맞다.
      if (nx < 500 && ny < 500) {
        for (const [step, color] of [
          [gridStep, '#2a2f36'],
          [major, '#333941'],
        ] as const) {
          ctx.strokeStyle = color
          ctx.lineWidth = 1
          ctx.beginPath()
          for (let x = Math.ceil(left / step) * step; x <= right; x += step) {
            // 0.5 를 더해 픽셀 한가운데 놓는다. 안 그러면 선이 두 픽셀에 걸쳐 흐려진다.
            const px2 = Math.round(sx(x)) + 0.5
            ctx.moveTo(px2, 0)
            ctx.lineTo(px2, size.h)
          }
          for (let y = Math.ceil(bottom / step) * step; y <= top; y += step) {
            const py2 = Math.round(sy(y)) + 0.5
            ctx.moveTo(0, py2)
            ctx.lineTo(size.w, py2)
          }
          ctx.stroke()
        }
      }
    }

    /*
     * 출력 굵기(mm)를 화면 px 로 옮기는 배율.
     * 도면 축척을 모르니 화면 배율에 비례시키되 위아래를 묶는다.
     * 안 묶으면 확대했을 때 벽이 손가락처럼 굵어지고 축소하면 다 사라진다.
     */
    const lwScale = Math.min(6, Math.max(1.2, k * 900))

    let drawn = 0
    // 중간에 끊으면 그 자리부터 안 그려져 도면이 잘려 보인다. 넉넉히 잡는다.
    const MAX = 1200000

    // 보이는 칸만 꺼낸다. 색인이 없거나 너무 넓게 보면 전체를 훑는다.
    let candidates: Indexed[] = index
    if (grid) {
      const buf = scratch.current
      buf.length = 0
      if (grid.query(left, bottom, right, top, buf)) candidates = buf
    }

    // 같은 색끼리 모아 그리면 상태 변경이 줄어 훨씬 빠르다
    const buckets = new Map<string, Indexed[]>()
    for (let i = 0; i < candidates.length; i++) {
      const it = candidates[i]
      if (it.x1 < left || it.x0 > right || it.y1 < bottom || it.y0 > top) continue
      // 꺼진 도면층은 여기서 뺀다. 화면에 그린 개수(onStats)에서도 자연히 빠진다.
      if (hiddenLayers?.has(it.e.layer)) continue
      /**
       * ★기하는 크기로 거르지 않는다.
       * 긴 벽이 짧은 선분 여러 개로 그려진 도면이 흔한데, 작다고 건너뛰면
       * 그 선분들이 하나씩 빠져 **실선이 점선처럼 끊겨 보인다.**
       * 같은 경로에 담기는 비용은 거의 없으므로 그냥 다 그린다.
       * 크기로 거르는 건 문자와 블록 덩어리에만 뜻이 있다.
       */
      if (it.e.type === 'TEXT' && (it.x1 - it.x0) * k < 2 && (it.y1 - it.y0) * k < 2) continue
      const id = it.e.id
      const c = selected.has(id)
        ? '#ffffff'
        : bandHits?.has(id)
          ? '#9fd4ff'
          : hoverId === id
            ? '#ffffff'
            : colorOf(it.e)
      /*
       * 굵기가 다르면 다른 경로로 그려야 한다. 한 경로에 모아 놓고 stroke 하면
       * 마지막에 정한 굵기 하나로 전부 그려진다. 그래서 색뿐 아니라 굵기도 열쇠에 넣는다.
       * 굵기 단계는 CTB 가 정하는 몇 가지뿐이라 경로 수가 크게 늘지 않는다.
       */
      const w = penFor ? Math.max(1, penFor(aciOf(it.e)) * lwScale) : 1
      const lt = ltOf(it.e)
      const key = `${c}|${w.toFixed(2)}|${lt}`
      const arr = buckets.get(key)
      if (arr) arr.push(it)
      else buckets.set(key, [it])
      drawn++
      if (drawn >= MAX) break
    }

    ctx.lineCap = 'butt'
    ctx.lineJoin = 'miter'

    for (const [key, list] of buckets) {
      const [color, wStr, ltName] = key.split('|')
      ctx.strokeStyle = color
      ctx.fillStyle = color
      ctx.lineWidth = Number(wStr)

      /*
       * ★선종류 무늬. 다 쓰고 나면 **반드시 되돌린다.**
       *   한 번 켠 setLineDash 는 다음 경로에도 그대로 남는다.
       *   되돌리는 걸 잊으면 실선까지 전부 점선이 된다.
       *   무늬 값은 도면 단위라 화면 배율과 LTSCALE 을 같이 곱한다.
       */
      const pat = dashesFor(ltName)
      if (pat.length > 0) {
        const seg = pat.map((v) => v * ltScale * k)
        // 화면에서 너무 잘면 실선과 구별이 안 되고 그리기만 느려진다.
        // 반대로 너무 길면 화면 한 칸이 통째로 한 획이라 어차피 실선으로 보인다.
        const total = seg.reduce((a, b) => a + b, 0)
        ctx.setLineDash(total >= 4 && total < 20000 ? seg : [])
      } else {
        ctx.setLineDash([])
      }
      ctx.beginPath()
      let texts: Indexed[] | null = null

      for (const it of list) {
        const e = it.e
        switch (e.type) {
          case 'LINE':
            ctx.moveTo(sx(e.a[0]), sy(e.a[1]))
            ctx.lineTo(sx(e.b[0]), sy(e.b[1]))
            break
          case 'PLINE': {
            const p = e.pts
            if (p.length < 2) break
            ctx.moveTo(sx(p[0][0]), sy(p[0][1]))
            for (let j = 1; j < p.length; j++) ctx.lineTo(sx(p[j][0]), sy(p[j][1]))
            if (e.closed) ctx.closePath()
            break
          }
          case 'CIRCLE': {
            const r = e.r * k
            if (r < 0.4) break
            ctx.moveTo(sx(e.c[0]) + r, sy(e.c[1]))
            ctx.arc(sx(e.c[0]), sy(e.c[1]), r, 0, Math.PI * 2)
            break
          }
          case 'ARC': {
            const r = e.r * k
            if (r < 0.4) break
            /*
             * ★arc() 앞에 moveTo 가 꼭 있어야 한다.
             *   없으면 캔버스가 **직전에 그리던 점에서 호 시작점까지 줄을 하나 긋는다.**
             *   같은 색끼리 한 경로에 모아 그리기 때문에 도면을 가로지르는
             *   엉뚱한 선이 호 개수만큼 생긴다.
             */
            const a0 = -rad(e.a1)
            const a1 = -rad(e.a0)
            ctx.moveTo(sx(e.c[0]) + r * Math.cos(a0), sy(e.c[1]) + r * Math.sin(a0))
            // 화면은 y 가 뒤집혀 있어 각도 부호도 뒤집힌다
            ctx.arc(sx(e.c[0]), sy(e.c[1]), r, a0, a1)
            break
          }
          case 'WALL': {
            for (const [p, q] of wallFaceSegments(e, entities)) {
              ctx.moveTo(sx(p[0]), sy(p[1]))
              ctx.lineTo(sx(q[0]), sy(q[1]))
            }
            break
          }
          case 'SPACE': {
            const p = e.poly
            if (p.length < 2) break
            ctx.moveTo(sx(p[0][0]), sy(p[0][1]))
            for (let j = 1; j < p.length; j++) ctx.lineTo(sx(p[j][0]), sy(p[j][1]))
            ctx.closePath()
            break
          }
          case 'DOOR': {
            const pl = doorPlacement(e, entities)
            if (!pl) break
            const { center, dir, normal } = pl
            const half = e.width / 2
            const hinge =
              e.hinge === 'start'
                ? ([center[0] - dir[0] * half, center[1] - dir[1] * half] as const)
                : ([center[0] + dir[0] * half, center[1] + dir[1] * half] as const)
            const other =
              e.hinge === 'start'
                ? ([center[0] + dir[0] * half, center[1] + dir[1] * half] as const)
                : ([center[0] - dir[0] * half, center[1] - dir[1] * half] as const)
            const leaf = [
              hinge[0] + normal[0] * e.swing * e.width,
              hinge[1] + normal[1] * e.swing * e.width,
            ] as const
            ctx.moveTo(sx(hinge[0]), sy(hinge[1]))
            ctx.lineTo(sx(leaf[0]), sy(leaf[1]))
            const a0 = Math.atan2(sy(leaf[1]) - sy(hinge[1]), sx(leaf[0]) - sx(hinge[0]))
            const a1 = Math.atan2(sy(other[1]) - sy(hinge[1]), sx(other[0]) - sx(hinge[0]))
            ctx.moveTo(sx(leaf[0]), sy(leaf[1]))
            ctx.arc(sx(hinge[0]), sy(hinge[1]), e.width * k, a0, a1, e.swing < 0)
            break
          }
          case 'TEXT':
            // 간이 그리기에서는 문자를 건너뛴다. 흐르는 중이라 어차피 못 읽는데
            // 글자 그리기가 선 그리기보다 훨씬 비싸다.
            if (light) break
            // 문자는 경로가 아니라 별도로 그린다
            if (!texts) texts = []
            texts.push(it)
            break
        }
      }
      ctx.stroke()
      // 다음 경로에 무늬가 새어 나가지 않게 여기서 끈다
      ctx.setLineDash([])

      // 문자. 너무 작으면 건너뛴다. 읽히지도 않는데 제일 비싸다.
      if (texts) {
        for (const it of texts) {
          const e = it.e
          if (e.type !== 'TEXT') continue
          const h = e.h * k
          if (h < 5) continue
          ctx.font = `${h}px 'Malgun Gothic', sans-serif`
          ctx.textAlign = e.align === 'center' ? 'center' : e.align === 'right' ? 'right' : 'left'
          // 세로 기준을 안 맞추면 실명이 글자 높이의 절반만큼 위로 밀린다.
          ctx.textBaseline =
            e.valign === 'middle' ? 'middle'
            : e.valign === 'top' ? 'top'
            : e.valign === 'bottom' ? 'bottom'
            : 'alphabetic'
          if (e.rot) {
            ctx.save()
            ctx.translate(sx(e.p[0]), sy(e.p[1]))
            ctx.rotate(-rad(e.rot))
            ctx.fillText(e.s, 0, 0)
            ctx.restore()
          } else {
            ctx.fillText(e.s, sx(e.p[0]), sy(e.p[1]))
          }
        }
      }
    }

    onStats?.(drawn, entities.length)
  }

  useEffect(() => {
    const cv = ref.current
    if (!cv) return
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    if (cv.width !== size.w * dpr || cv.height !== size.h * dpr) {
      cv.width = Math.max(1, Math.round(size.w * dpr))
      cv.height = Math.max(1, Math.round(size.h * dpr))
      // 크기가 바뀌면 들고 있던 그림은 못 쓴다
      snap.current = null
    }

    /*
     * ★한 프레임에 한 번만 그린다.
     *   마우스를 빨리 움직이면 이 효과가 한 프레임에 여러 번 돈다.
     *   화면은 어차피 1초에 60번만 바뀌는데 그리기를 200번 하는 셈이라
     *   그만큼이 통째로 버려진다.
     */
    if (pending.current) cancelAnimationFrame(pending.current)
    pending.current = requestAnimationFrame(() => {
      pending.current = 0
      const ctx = cv.getContext('2d', { alpha: false })
      if (!ctx) return
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

      const s0 = snap.current
      /*
       * ── 끌거나 굴리는 중 ──
       * 직전 그림을 옮기고 늘려서 붙인다. 도형은 손도 안 댄다.
       * 늘린 그림이라 살짝 흐리지만 손을 떼는 순간 또렷해진다.
       * 오토캐드도 큰 도면에서 이렇게 동작한다.
       */
      if (interacting && s0) {
        const r = view.k / s0.view.k
        ctx.fillStyle = bg
        ctx.fillRect(0, 0, size.w, size.h)
        ctx.imageSmoothingEnabled = true
        ctx.drawImage(
          s0.cv,
          view.tx - s0.view.tx * r,
          view.ty - s0.view.ty * r,
          size.w * r,
          size.h * r,
        )
        return
      }

      /*
       * 여기까지 왔다는 건 멈춰 있거나, 끌기 시작했는데 아직 보관해 둔 그림이 없다는 뜻이다.
       * 후자라면 간이로 그린다. 첫 프레임부터 문자까지 다 그리면 그 한 번에 걸린다.
       */
      paint(ctx, interacting)

      // 간이로 그린 것은 보관하지 않는다. 문자가 빠져 있어서 그걸 계속 쓰면 글자가 사라진다.
      if (interacting) return

      let keep = snap.current?.cv
      if (!keep || keep.width !== cv.width || keep.height !== cv.height) {
        keep = document.createElement('canvas')
        keep.width = cv.width
        keep.height = cv.height
      }
      const kctx = keep.getContext('2d', { alpha: false })
      if (kctx) {
        kctx.setTransform(1, 0, 0, 1, 0, 0)
        kctx.drawImage(cv, 0, 0)
        snap.current = { cv: keep, view: { ...view } }
      }
    })

    return () => {
      if (pending.current) {
        cancelAnimationFrame(pending.current)
        pending.current = 0
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [index, grid, view, size, selected, hoverId, bandHits, bg, colorOf, entities, interacting, gridStep, layerAci, penFor, layerLtype, ltScale, hiddenLayers])

  return (
    <canvas
      ref={ref}
      className="cad-canvas"
      style={{ width: size.w, height: size.h }}
    />
  )
}
