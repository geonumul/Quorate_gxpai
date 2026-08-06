import { useMemo, useState } from 'react'
import { ARTICLES, searchArticles, STRENGTH_LABEL } from '../data/regulations'
import { ArticleCite } from './ArticleCite'
import { IconSearch } from './Icons'

/**
 * 법규 찾기.
 *
 * 설계 원칙: **답을 지어내지 않는다.** 질문을 받아 조문을 찾아 주고, 원문을 그대로 보여준다.
 * 법령 질의에서 모델이 조문을 요약해 말하는 순간 그 답은 신뢰할 수 없게 된다.
 * 그래서 이 화면이 하는 일은 검색과 인용이지 생성이 아니다.
 */
const SUGGESTIONS = [
  '서로 다른 등급 사이 차압은 몇 Pa 이어야 하나',
  '에어락 인터락이 법으로 강제되나',
  '내용고형제는 분리인가 구획인가',
  '환기 횟수 20회는 법에 있나',
  '공조 덕트가 방화구획을 지나갈 때',
  '3층에 직통계단 몇 개',
]

export function LawSearchDialog({ onClose }: { onClose: () => void }) {
  const [q, setQ] = useState('')
  const results = useMemo(() => searchArticles(q), [q])
  const showAll = q.trim().length === 0

  const summary = useMemo(() => {
    if (results.length === 0) return null
    const hard = results.filter((r) => r.article.strength === 'hard').length
    const soft = results.filter((r) => r.article.strength === 'soft').length
    const prac = results.filter((r) => r.article.strength === 'practice').length
    return { hard, soft, prac }
  }, [results])

  return (
    <div className="modal-bg" onMouseDown={onClose}>
      <div className="modal modal-lg" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h3>법규 찾기</h3>
          <button className="icon-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="law-search">
          <div className="search">
            <IconSearch />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="궁금한 것을 그대로 적으면 된다. 예: 에어락 인터락"
              autoFocus
            />
          </div>
          <div className="chips">
            {SUGGESTIONS.map((s) => (
              <button key={s} className="chip" onClick={() => setQ(s)}>
                {s}
              </button>
            ))}
          </div>
        </div>

        <div className="modal-body">
          {!showAll && results.length === 0 && (
            <div className="empty">
              걸리는 조문이 없다.
              <br />
              우리가 가진 조문 {ARTICLES.length}건 안에 없다는 뜻이지, 법에 없다는 뜻은 아니다.
            </div>
          )}

          {!showAll && summary && (
            <div className="law-summary">
              <b>{results.length}건</b> 찾았다. 조문 명시 {summary.hard} · 수치 없음 {summary.soft}
              {summary.prac > 0 && ` · 관행 ${summary.prac}`}
              <p>
                아래는 원문 그대로다. 요약하거나 바꿔 쓰지 않았다. 판단에 쓰기 전에 링크에서 시행 중인
                조문인지 확인해야 한다.
              </p>
            </div>
          )}

          {showAll && (
            <div className="law-summary">
              <b>조문 {ARTICLES.length}건</b>을 싣고 있다.
              <p>
                {(['hard', 'soft', 'practice'] as const).map((s) => (
                  <span key={s} className="legend-line">
                    <span className={`strength ${s}`}>{STRENGTH_LABEL[s].label}</span>
                    {STRENGTH_LABEL[s].note}
                  </span>
                ))}
              </p>
            </div>
          )}

          <div className="law-list">
            {(showAll ? ARTICLES.map((a) => ({ article: a, score: 0 })) : results).map((r) => (
              <div key={r.article.id} className="law-item">
                <div className="law-gist">{r.article.gist}</div>
                <ArticleCite article={r.article} />
              </div>
            ))}
          </div>
        </div>

        <div className="modal-foot">
          <span className="modal-hint">
            원문 출처 법제처 · 법적 효력은 관보에 있다
          </span>
          <button className="btn btn-quiet" onClick={onClose}>
            닫기
          </button>
        </div>
      </div>
    </div>
  )
}
