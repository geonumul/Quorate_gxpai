import { useMemo, useState } from 'react'
import { PLOT_STYLES, penFor, screenToInk } from '../cad/ctb'

/**
 * 플롯 대화상자 (PLOT · Ctrl+P).
 *
 * ★CTB 를 고르는 자리는 원래 여기다.
 *   출력 도면 화면 구석에 목록을 띄워 두는 건 임시방편이었다.
 *   오토캐드를 쓰던 사람은 Ctrl+P 를 누르고 "플롯 스타일 테이블" 칸을 찾는다.
 *
 * ★CTB 를 고르면 무엇이 달라지는지 바로 보여준다.
 *   이름만 나열하면 어느 걸 골라야 할지 알 수 없다.
 *   색번호별로 굵기와 농도가 어떻게 찍히는지 미리보기를 같이 낸다.
 *   **CTB 는 도면이 아니라 인쇄물을 바꾸는 것**이라 미리 안 보여주면 확인할 길이 없다.
 *
 * ★실제로 종이에 못 뽑는 부분은 그렇다고 적는다.
 *   프린터 목록을 그럴싸하게 채워 놓고 누르면 아무 일도 없는 게 제일 나쁘다.
 */

const PAPERS = [
  { id: 'a1', name: 'ISO A1 (841 × 594 mm)', w: 841, h: 594 },
  { id: 'a2', name: 'ISO A2 (594 × 420 mm)', w: 594, h: 420 },
  { id: 'a3', name: 'ISO A3 (420 × 297 mm)', w: 420, h: 297 },
  { id: 'a4', name: 'ISO A4 (297 × 210 mm)', w: 297, h: 210 },
]

const SCALES = ['1:50', '1:100', '1:150', '1:200', '1:250', '1:300', '1:400', '1:500', '창에 맞춤']

export function PlotDialog({
  ctbId,
  onCtb,
  onClose,
}: {
  ctbId: string
  onCtb: (id: string) => void
  onClose: () => void
}) {
  const [paper, setPaper] = useState('a1')
  const [scale, setScale] = useState('1:100')
  const [land, setLand] = useState(true)
  const [mono, setMono] = useState(true)

  const table = useMemo(
    () => PLOT_STYLES.find((p) => p.id === ctbId) ?? PLOT_STYLES[0],
    [ctbId],
  )

  // 미리보기에 쓸 색번호. 실제 도면에서 많이 쓰는 것들이다.
  const sample = [1, 2, 3, 4, 5, 6, 7, 8, 250, 251, 252, 253, 254]

  return (
    <div className="modal plot-wrap" onPointerDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="plotdlg">
        <div className="plotdlg-head">
          <span>플롯 - 모형</span>
          <button onClick={onClose}>✕</button>
        </div>

        <div className="plotdlg-body">
          <div className="plot-col">
            <fieldset>
              <legend>프린터 / 플로터</legend>
              <label>
                <span>이름</span>
                <select disabled>
                  <option>브라우저 인쇄 (PDF 로 저장)</option>
                </select>
              </label>
              <p className="plot-note">
                브라우저에서 도는 프로그램이라 플로터를 직접 잡지 못한다. 인쇄 대화상자를 거쳐
                PDF 로 저장하는 길만 열려 있다.
              </p>
            </fieldset>

            <fieldset>
              <legend>용지 크기</legend>
              <label>
                <span>용지</span>
                <select value={paper} onChange={(e) => setPaper(e.target.value)}>
                  {PAPERS.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="plot-chk">
                <input type="checkbox" checked={land} onChange={(e) => setLand(e.target.checked)} />
                가로 방향
              </label>
            </fieldset>

            <fieldset>
              <legend>플롯 축척</legend>
              <label>
                <span>축척</span>
                <select value={scale} onChange={(e) => setScale(e.target.value)}>
                  {SCALES.map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </label>
            </fieldset>
          </div>

          <div className="plot-col">
            <fieldset className="plot-ctb">
              <legend>플롯 스타일 테이블 (펜 지정)</legend>
              <label>
                <span>CTB</span>
                <select value={ctbId} onChange={(e) => onCtb(e.target.value)}>
                  {PLOT_STYLES.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </label>
              <p className="plot-note">{table.desc}</p>

              <label className="plot-chk">
                <input type="checkbox" checked={mono} onChange={(e) => setMono(e.target.checked)} />
                흑백으로 뽑기
              </label>

              {/* CTB 를 고르면 무엇이 달라지는지 여기서 바로 보인다 */}
              <div className="pen-preview">
                <div className="pen-th">
                  <span>색</span>
                  <span>굵기</span>
                  <span>농도</span>
                  <span>찍히는 모양</span>
                </div>
                {sample.map((aci) => {
                  const pen = penFor(table, aci)
                  return (
                    <div className="pen-row" key={aci}>
                      <span className="pen-aci">{aci}</span>
                      <span className="pen-lw">{pen.lw.toFixed(2)}</span>
                      <span className="pen-sc">{pen.screen}%</span>
                      <span className="pen-bar">
                        <i
                          style={{
                            // 굵기 차이가 눈에 보이도록 화면에서는 8배로 부풀린다.
                            height: `${Math.max(1, pen.lw * 8)}px`,
                            background: mono ? screenToInk(pen.screen) : screenToInk(pen.screen),
                          }}
                        />
                      </span>
                    </div>
                  )
                })}
              </div>
            </fieldset>
          </div>
        </div>

        <div className="plotdlg-foot">
          <span className="plot-hint">
            CTB 는 도면 자체를 바꾸지 않는다. 같은 도면이 어떻게 찍힐지만 바꾼다.
          </span>
          <button className="btn-ghost" onClick={onClose}>
            취소
          </button>
          <button
            className="btn-primary"
            onClick={() => {
              onClose()
              // 브라우저 인쇄로 넘긴다. 여기서 더 할 수 있는 게 없다.
              setTimeout(() => window.print(), 60)
            }}
          >
            인쇄
          </button>
        </div>
      </div>
    </div>
  )
}
