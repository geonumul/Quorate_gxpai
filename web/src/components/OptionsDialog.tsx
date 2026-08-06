import {
  ARROW_LABEL,
  OSNAP_LABEL,
  type ArrowType,
  type CadSettings,
  type DimStyle,
  type FlowArrowStyle,
  type OsnapMode,
} from '../cad/settings'
import { aciToHex } from '../cad/layers'
import { IconCheck } from './Icons'

/** OPTIONS (OP). 여기 값은 전부 실제 그리기에 쓰인다. */
export function OptionsDialog({
  settings,
  onChange,
  onClose,
}: {
  settings: CadSettings
  onChange: (s: CadSettings) => void
  onClose: () => void
}) {
  const set = <K extends keyof CadSettings>(k: K, v: CadSettings[K]) =>
    onChange({ ...settings, [k]: v })

  return (
    <div className="modal-bg" onMouseDown={onClose}>
      <div className="modal" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h3>옵션</h3>
          <button className="icon-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          <div className="opt-group">
            <h4>화면 표시</h4>
            <Slider
              label="십자 커서 크기"
              unit="%"
              min={5}
              max={100}
              value={settings.crosshairPct}
              onChange={(v) => set('crosshairPct', v)}
            />
            <Slider
              label="선택 상자 크기"
              unit="px"
              min={2}
              max={20}
              value={settings.pickbox}
              onChange={(v) => set('pickbox', v)}
            />
            <Slider
              label="그립 크기"
              unit="px"
              min={3}
              max={16}
              value={settings.gripSize}
              onChange={(v) => set('gripSize', v)}
            />
            <Slider
              label="객체스냅 표식 크기"
              unit="px"
              min={4}
              max={20}
              value={settings.osnapSize}
              onChange={(v) => set('osnapSize', v)}
            />
            <Slider
              label="명령행 줄 수"
              unit="줄"
              min={1}
              max={12}
              value={settings.cmdLines}
              onChange={(v) => set('cmdLines', v)}
            />
            <div className="fld">
              <label>배경색</label>
              <div className="swatches">
                {['#22262c', '#1a1d22', '#2b2b2b', '#0f1115', '#33393f'].map((c) => (
                  <button
                    key={c}
                    className={`sw${settings.bg === c ? ' on' : ''}`}
                    style={{ background: c }}
                    onClick={() => set('bg', c)}
                  />
                ))}
              </div>
            </div>
          </div>

          <div className="opt-group">
            <h4>제도 보조</h4>
            <div className="opt-toggles">
              {(
                [
                  ['gridOn', '그리드 (F7)'],
                  ['orthoOn', '직교 (F8)'],
                  ['polarOn', '극좌표 추적 (F10)'],
                  ['osnapOn', '객체스냅 (F3)'],
                ] as const
              ).map(([k, label]) => (
                <div key={k} className={`opt${settings[k] ? ' on' : ''}`} onClick={() => set(k, !settings[k])}>
                  <span className="check">{settings[k] && <IconCheck />}</span>
                  {label}
                </div>
              ))}
            </div>
            <Slider
              label="극좌표 각도"
              unit="도"
              min={5}
              max={90}
              step={5}
              value={settings.polarAngle}
              onChange={(v) => set('polarAngle', v)}
            />
          </div>

          <div className="opt-group">
            <h4>객체스냅 종류</h4>
            <div className="opt-toggles">
              {(Object.keys(OSNAP_LABEL) as OsnapMode[]).map((m) => (
                <div
                  key={m}
                  className={`opt${settings.osnapModes[m] ? ' on' : ''}`}
                  onClick={() =>
                    set('osnapModes', { ...settings.osnapModes, [m]: !settings.osnapModes[m] })
                  }
                >
                  <span className="check">{settings.osnapModes[m] && <IconCheck />}</span>
                  {OSNAP_LABEL[m]}
                  <em>{m.toUpperCase()}</em>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="modal-foot">
          <span className="modal-hint">명령행에 OP 를 쳐도 이 창이 열린다</span>
          <button className="btn btn-primary" onClick={onClose}>
            확인
          </button>
        </div>
      </div>
    </div>
  )
}

/** DIMSTYLE (D). 치수선과 도면 화살표 모양을 정한다. */
export function DimStyleDialog({
  dim,
  flow,
  onDim,
  onFlow,
  onClose,
}: {
  dim: DimStyle
  flow: FlowArrowStyle
  onDim: (d: DimStyle) => void
  onFlow: (f: FlowArrowStyle) => void
  onClose: () => void
}) {
  return (
    <div className="modal-bg" onMouseDown={onClose}>
      <div className="modal" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h3>치수 스타일 관리</h3>
          <button className="icon-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          <div className="opt-group">
            <h4>치수 · {dim.name}</h4>
            <div className="fld">
              <label>화살표 모양</label>
              <div className="arrows">
                {(Object.keys(ARROW_LABEL) as ArrowType[]).map((a) => (
                  <button
                    key={a}
                    className={`arrowpick${dim.arrow === a ? ' on' : ''}`}
                    onClick={() => onDim({ ...dim, arrow: a })}
                  >
                    <ArrowPreview type={a} color={aciToHex(dim.color)} />
                    <span>{ARROW_LABEL[a]}</span>
                  </button>
                ))}
              </div>
            </div>
            <Slider
              label="화살표 크기"
              unit="mm"
              min={0.5}
              max={8}
              step={0.5}
              value={dim.arrowSize}
              onChange={(v) => onDim({ ...dim, arrowSize: v })}
            />
            <Slider
              label="문자 높이"
              unit="mm"
              min={1}
              max={8}
              step={0.5}
              value={dim.textHeight}
              onChange={(v) => onDim({ ...dim, textHeight: v })}
            />
            <Slider
              label="문자 간격"
              unit="mm"
              min={0}
              max={5}
              step={0.2}
              value={dim.textGap}
              onChange={(v) => onDim({ ...dim, textGap: v })}
            />
            <Slider
              label="보조선 내밀기"
              unit="mm"
              min={0}
              max={6}
              step={0.5}
              value={dim.extend}
              onChange={(v) => onDim({ ...dim, extend: v })}
            />
            <Slider
              label="소수 자릿수"
              unit="자리"
              min={0}
              max={3}
              value={dim.precision}
              onChange={(v) => onDim({ ...dim, precision: v })}
            />
          </div>

          <div className="opt-group">
            <h4>차압 화살표</h4>
            <div className="fld">
              <label>화살촉 모양</label>
              <div className="arrows">
                {(['closedFilled', 'open', 'closedBlank', 'dot'] as ArrowType[]).map((a) => (
                  <button
                    key={a}
                    className={`arrowpick${flow.arrow === a ? ' on' : ''}`}
                    onClick={() => onFlow({ ...flow, arrow: a })}
                  >
                    <ArrowPreview type={a} color={aciToHex(flow.color)} />
                    <span>{ARROW_LABEL[a]}</span>
                  </button>
                ))}
              </div>
            </div>
            <Slider
              label="화살표 크기"
              unit="mm"
              min={1}
              max={8}
              step={0.5}
              value={flow.size}
              onChange={(v) => onFlow({ ...flow, size: v })}
            />
            <div className="opt-toggles">
              <div className={`opt${flow.dashed ? ' on' : ''}`} onClick={() => onFlow({ ...flow, dashed: !flow.dashed })}>
                <span className="check">{flow.dashed && <IconCheck />}</span>
                파선으로 그리기
              </div>
              <div
                className={`opt${flow.showValue ? ' on' : ''}`}
                onClick={() => onFlow({ ...flow, showValue: !flow.showValue })}
              >
                <span className="check">{flow.showValue && <IconCheck />}</span>
                차압값(ΔPa) 표기
              </div>
            </div>
          </div>
        </div>

        <div className="modal-foot">
          <span className="modal-hint">크기는 용지 기준 mm 다. 출력 축척에 곱해진다</span>
          <button className="btn btn-primary" onClick={onClose}>
            확인
          </button>
        </div>
      </div>
    </div>
  )
}

export function ArrowPreview({ type, color }: { type: ArrowType; color: string }) {
  const y = 12
  const tip = 34
  const s = 9
  return (
    <svg width="44" height="24" viewBox="0 0 44 24">
      <line x1="4" y1={y} x2={type === 'none' ? tip : tip - 2} y2={y} stroke={color} strokeWidth="1.4" />
      {type === 'tick' && (
        <line x1={tip - s / 2} y1={y + s / 2} x2={tip + s / 2} y2={y - s / 2} stroke={color} strokeWidth="2" />
      )}
      {type === 'closedFilled' && (
        <polygon points={`${tip + 4},${y} ${tip - s},${y - 4} ${tip - s},${y + 4}`} fill={color} />
      )}
      {type === 'closedBlank' && (
        <polygon
          points={`${tip + 4},${y} ${tip - s},${y - 4} ${tip - s},${y + 4}`}
          fill="none"
          stroke={color}
          strokeWidth="1.3"
        />
      )}
      {type === 'open' && (
        <path
          d={`M ${tip - s} ${y - 4} L ${tip + 4} ${y} L ${tip - s} ${y + 4}`}
          fill="none"
          stroke={color}
          strokeWidth="1.4"
        />
      )}
      {type === 'dot' && <circle cx={tip} cy={y} r="4" fill={color} />}
    </svg>
  )
}

function Slider({
  label,
  unit,
  min,
  max,
  step = 1,
  value,
  onChange,
}: {
  label: string
  unit: string
  min: number
  max: number
  step?: number
  value: number
  onChange: (v: number) => void
}) {
  return (
    <div className="fld sl">
      <label>
        {label}
        <b>
          {value}
          <i>{unit}</i>
        </b>
      </label>
      <input
        className="range"
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </div>
  )
}
