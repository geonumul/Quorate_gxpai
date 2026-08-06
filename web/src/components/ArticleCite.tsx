import {
  ARTICLE_BY_ID,
  SOURCES,
  STRENGTH_LABEL,
  sourceUrl,
  type Article,
} from '../data/regulations'

/**
 * 조문 인용 블록.
 * 원문은 인용부호 안에 그대로 두고, 우리 해석은 아래에 따로 붙인다.
 * 이 둘이 섞이면 "법에 이렇게 쓰여 있다"고 잘못 말하게 된다.
 */
export function ArticleCite({ article, compact }: { article: Article; compact?: boolean }) {
  const src = SOURCES[article.sourceId]
  const url = sourceUrl(src)
  const st = STRENGTH_LABEL[article.strength]

  return (
    <div className={`cite${compact ? ' compact' : ''}`}>
      <div className="cite-top">
        <span className={`strength ${article.strength}`} title={st.note}>
          {st.label}
        </span>
        <span className="cite-locus">{article.locus}</span>
      </div>

      <div className="cite-law">
        {url ? (
          <a href={url} target="_blank" rel="noreferrer">
            {src.name}
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="M7 17 17 7M9 7h8v8" />
            </svg>
          </a>
        ) : (
          <span>{src.name}</span>
        )}
        {src.effective && <em>시행 {src.effective}</em>}
      </div>

      <blockquote className="cite-quote">{article.quote}</blockquote>

      {!compact && article.note && <p className="cite-note">{article.note}</p>}
      {!compact && article.penalty && (
        <p className="cite-penalty">
          <b>제재</b> {article.penalty}
        </p>
      )}
    </div>
  )
}

export function ArticleCiteList({ ids, compact }: { ids: string[]; compact?: boolean }) {
  const found = ids.map((id) => ARTICLE_BY_ID.get(id)).filter((a): a is Article => !!a)
  if (found.length === 0) {
    return <p className="cite-none">근거 조문이 연결되지 않았다. 판정 근거를 확인해야 한다.</p>
  }
  return (
    <div className="cites">
      {found.map((a) => (
        <ArticleCite key={a.id} article={a} compact={compact} />
      ))}
    </div>
  )
}
