/**
 * 조문 근거 목록.
 *
 * 원칙 하나. **법 조문을 우리가 다시 쓰지 않는다.** 인용은 원문 그대로 옮기고,
 * 해석은 인용과 분리해서 적는다. 판정 문구를 만들어 내면 그게 곧 오답이 된다.
 *
 * 출처: 워크스페이스 `10_법규/조문근거_색인.md` (원문에서 발췌·대조된 색인).
 * 법령ID·시행일자는 법제처 Open API 로 조회해 확인했다 (2026-07-31, OC=quorate_gxpai).
 */

/** 근거의 강도. 이걸 섞으면 "법에 있다"고 잘못 말하게 된다. */
export type Strength =
  /** 조문에 수치·요건이 명시됨. 하드 판정 가능 */
  | 'hard'
  /** 조문에 의무는 있으나 수치가 없거나 "참고치"·"가급적". 하드 판정 불가 */
  | 'soft'
  /** 조문 없음. 업계 관행이거나 사내 기준 */
  | 'practice'

export const STRENGTH_LABEL: Record<Strength, { label: string; note: string }> = {
  hard: { label: '조문 명시', note: '조문에 요건이 그대로 있다. 위반이면 위반이다.' },
  soft: {
    label: '수치 없음',
    note: '의무는 조문에 있으나 수치는 없다. 자사 기준서와 대조해야 판정된다.',
  },
  practice: {
    label: '관행',
    note: '조문 근거가 없다. 설계 관행이거나 사내 표준이다. 발주처 확인이 필요하다.',
  },
}

export type LawKind = 'law' | 'admrul' | 'intl' | 'guide'

export interface LawSource {
  id: string
  /** 법령 정식 명칭 */
  name: string
  kind: LawKind
  /** 법제처 법령일련번호. 링크의 기준이 된다. */
  mst?: string
  /** 조회 시점의 시행일자 */
  effective?: string
}

export const SOURCES: Record<string, LawSource> = {
  safety_rule: {
    id: 'safety_rule',
    name: '의약품 등의 안전에 관한 규칙',
    kind: 'law',
    mst: '284019',
    effective: '2026-03-05',
  },
  facility_rule: {
    id: 'facility_rule',
    name: '의약품 등의 제조업 및 수입자의 시설기준령 시행규칙',
    kind: 'law',
    mst: '257929',
  },
  gmp_notice: {
    id: 'gmp_notice',
    name: '의약품 제조 및 품질관리에 관한 규정 (식약처 고시)',
    kind: 'admrul',
    mst: '2100000252026',
    effective: '2024-12-30',
  },
  building_decree: {
    id: 'building_decree',
    name: '건축법 시행령',
    kind: 'law',
    mst: '288339',
  },
  escape_rule: {
    id: 'escape_rule',
    name: '건축물의 피난ㆍ방화구조 등의 기준에 관한 규칙',
    kind: 'law',
    mst: '279461',
    effective: '2025-10-31',
  },
  osh_rule: {
    id: 'osh_rule',
    name: '산업안전보건기준에 관한 규칙',
    kind: 'law',
    mst: '273603',
    effective: '2026-03-02',
  },
  pharm_act: {
    id: 'pharm_act',
    name: '약사법',
    kind: 'law',
    mst: '279725',
  },
  nfpc501a: {
    id: 'nfpc501a',
    name: '특별피난계단의 계단실 및 부속실 제연설비의 화재안전성능기준(NFPC 501A)',
    kind: 'admrul',
    mst: '2100000253152',
    effective: '2024-03-18',
  },
  eu_annex1: {
    id: 'eu_annex1',
    name: 'EU GMP Annex 1 (2022)',
    kind: 'intl',
  },
  guide2010: {
    id: 'guide2010',
    name: '의약품 제조소 시설기준 및 구조설비 안내서 (2010, 식약처)',
    kind: 'guide',
  },
}

export function sourceUrl(s: LawSource): string | null {
  if (s.kind === 'law' && s.mst) return `https://www.law.go.kr/lsInfoP.do?lsiSeq=${s.mst}`
  if (s.kind === 'admrul' && s.mst)
    return `https://www.law.go.kr/admRulInfoP.do?admRulSeq=${s.mst}`
  return null
}

export interface Article {
  id: string
  sourceId: keyof typeof SOURCES
  /** 조문 위치. 예: "별표1 제4호 하목" */
  locus: string
  /** 한 줄 요지. 우리가 쓴 말이다. */
  gist: string
  /** 원문 인용. 절대 고쳐 쓰지 않는다. */
  quote: string
  strength: Strength
  /** 어긴 경우의 제재. 없으면 미상 */
  penalty?: string
  /** 검색용 키워드 */
  tags: string[]
  /** 우리 해석·주의점. 인용과 반드시 분리한다. */
  note?: string
}

export const ARTICLES: Article[] = [
  {
    id: 'PRES-DUTY',
    sourceId: 'safety_rule',
    locus: '별표1 제2.3호 나목 (환경관리)',
    gist: '청정등급과 작업실 간 차압을 유지할 의무. 제형을 가리지 않는다.',
    quote:
      '공기조화장치의 성능을 정기적으로 점검하고 청정등급 및 작업실 간의 차압(압력차)이 유지되도록 할 것',
    strength: 'soft',
    penalty: 'GMP 기준 위반: 징역 1년 이하 또는 벌금 1천만원 이하 (약사법 제95조제1항제7호의2)',
    tags: ['차압', '압력', '청정등급', '환경관리', '공조', 'PRES'],
    note:
      '의무는 "설정하고 유지하고 기록할 것"이지 특정 수치가 아니다. 실사 지적 문구도 "자사 기준서에 정해진 기준에 맞게 유지하지 아니함"이다. 절대 수치로 위반을 단정하면 안 된다.',
  },
  {
    id: 'PRES-10PA',
    sourceId: 'gmp_notice',
    locus: '별표1 제4호 하목 (무균의약품 제조)',
    gist: '서로 다른 청정등급의 인접 작업실은 최소 10Pa 이상. 다만 "참고치"다.',
    quote:
      '서로 다른 청정등급의 인접한 작업실은 최소 10 파스칼(참고치) 이상의 차압을 유지하여야 한다',
    strength: 'soft',
    tags: ['차압', '10Pa', '무균', '인접', 'PRES'],
    note:
      '괄호의 "참고치"가 핵심이다. 이 조항은 무균의약품에만 적용된다. 내용고형제 등 비무균에는 이 수치가 없다.',
  },
  {
    id: 'PRES-EU414',
    sourceId: 'eu_annex1',
    locus: '§4.14',
    gist: '위 국내 조문의 원문. 같은 문장이 guidance value 로 되어 있다.',
    quote: 'a minimum of 10 Pascals (guidance value)',
    strength: 'soft',
    tags: ['차압', '10Pa', 'EU', 'Annex', 'guidance'],
  },
  {
    id: 'PRES-MONITOR',
    sourceId: 'eu_annex1',
    locus: '§4.16',
    gist: '중요 차압은 연속 감시·기록하고 실패 시 즉시 경보.',
    quote: '중요 차압은 연속적으로 모니터링하고 기록하며, 기준을 벗어나면 즉시 경보되어야 한다',
    strength: 'hard',
    tags: ['차압', '모니터링', '경보', '기록'],
  },
  {
    id: 'AIRLOCK-INTERLOCK',
    sourceId: 'gmp_notice',
    locus: '별표1 제4호 파목',
    gist: 'A·B 구역 에어락은 인터락 필수. 양쪽 문 동시 개방 금지.',
    quote: '에어락의 입구와 출구 문은 동시에 열리지 않도록 인터락 등을 설치하여야 한다',
    strength: 'hard',
    penalty: 'GMP 기준 위반: 징역 1년 이하 또는 벌금 1천만원 이하',
    tags: ['에어락', '인터락', '문', '동시개방', 'DOOR'],
  },
  {
    id: 'AIRLOCK-GRADE',
    sourceId: 'gmp_notice',
    locus: '별표1 제4호 타목',
    gist: '에어락 최종단은 인접 청정실과 같은 등급. 동선은 D → C → B.',
    quote: '에어락의 최종 단계는 인접한 청정실과 동일한 청정등급으로 관리하여야 한다',
    strength: 'hard',
    tags: ['에어락', '청정등급', '동선', 'ADJ'],
  },
  {
    id: 'AB-NO-SINK',
    sourceId: 'gmp_notice',
    locus: '별표1 제4호 자목',
    gist: 'A·B 구역에는 싱크대와 배수구를 두지 못한다.',
    quote: 'A급 및 B급 구역에는 싱크대와 배수구를 설치하여서는 아니 된다',
    strength: 'hard',
    tags: ['싱크', '배수', '무균', 'A급', 'B급'],
  },
  {
    id: 'SEP-PRODUCT',
    sourceId: 'facility_rule',
    locus: '제2조제1항제1호',
    gist: '무균·페니실린·세팔로스포린·성호르몬·세포독성·생물학적제제는 각각 분리.',
    quote:
      '무균의약품, 페니실린제제, 세팔로스포린제제, 카바페넴제제, 모노박탐제제, 성호르몬제제, 세포독성 의약품, 생물학적제제의 작업소는 각각 분리하여야 한다',
    strength: 'hard',
    penalty: '시설기준 위반: 허가취소 또는 업무정지 (약사법 제76조제2항)',
    tags: ['분리', '무균', '페니실린', '성호르몬', '세포독성', 'ADJ'],
    note:
      '분리는 제품군(위험군) 축이다. 전용 인동선·물동선·공조·설비·원료보관까지 전부 전용이어야 한다(2010 안내서 p.20~21).',
  },
  {
    id: 'SEP-DOSAGE',
    sourceId: 'facility_rule',
    locus: '제2조제1항제2호',
    gist: '제형이 다른 작업소는 각각 구획. 내용고형제가 여기 해당한다.',
    quote:
      '주사제, 점안제, 내용고형제, 내용액제, 외용액제, 연고제 등 제형이 다른 의약품의 작업소는 각각 구획하여야 한다',
    strength: 'hard',
    penalty: '시설기준 위반: 허가취소 또는 업무정지 (약사법 제76조제2항)',
    tags: ['구획', '제형', '내용고형제', '주사제', 'ADJ'],
    note:
      '구획은 제형 축이고 분리보다 약하다. 두 축은 독립이다. 강도를 섞으면 판정이 틀린다.',
  },
  {
    id: 'SEP-EXEMPT',
    sourceId: 'facility_rule',
    locus: '제2조제2항',
    gist: '폐쇄식 설비로 교차오염 우려가 없으면 구획 면제.',
    quote: '폐쇄식 설비를 사용하여 교차오염의 우려가 없는 경우에는 그러하지 아니하다',
    strength: 'hard',
    tags: ['구획', '면제', '폐쇄식', 'isolator'],
  },
  {
    id: 'STERILE-ANTEROOM',
    sourceId: 'facility_rule',
    locus: '제2조제6항',
    gist: '무균시험실에는 전실을 두어야 한다.',
    quote: '무균시험실에는 전실(前室)을 설치하여야 한다',
    strength: 'hard',
    tags: ['전실', '무균시험실', '에어락'],
  },
  {
    id: 'STORE-DIVIDE',
    sourceId: 'facility_rule',
    locus: '제2조제7항',
    gist: '보관소는 원료·자재·제품별로 구획.',
    quote: '보관소는 원료·자재 및 제품별로 구획하여야 한다',
    strength: 'hard',
    tags: ['보관소', '창고', '구획', '원료', '자재'],
  },
  {
    id: 'SEAL-OPENING',
    sourceId: 'facility_rule',
    locus: '제3조',
    gist: '완제의약품 작업소의 출입구와 창은 완전히 밀폐.',
    quote: '작업소의 출입구 및 창은 완전히 밀폐되어야 한다',
    strength: 'hard',
    tags: ['출입구', '창', '밀폐', '문'],
  },
  {
    id: 'STERILE-PREP',
    sourceId: 'facility_rule',
    locus: '제4조',
    gist: '무균 작업소에는 작업준비실과 전용 탈의실.',
    quote: '무균의약품 작업소에는 작업준비실 및 전용 탈의실을 설치하여야 한다',
    strength: 'hard',
    tags: ['무균', '작업준비실', '탈의실', '갱의실'],
  },
  {
    id: 'STAIRS-TWO',
    sourceId: 'building_decree',
    locus: '제34조제2항제4호',
    gist: '3층 이상이고 거실 바닥면적 합계 400㎡ 이상이면 직통계단 2개소 이상.',
    quote:
      '3층 이상인 층으로서 그 층의 거실의 바닥면적의 합계가 400제곱미터 이상인 것은 직통계단을 2개소 이상 설치하여야 한다',
    strength: 'hard',
    penalty: '건축법 위반: 인허가 불가',
    tags: ['직통계단', '피난', '건축법', '층', '거실'],
    note: '기준 시설 3·4층이 여기 직격이다. 청정 구획을 짜기 전에 먼저 확인해야 하는 제약이다.',
  },
  {
    id: 'WALK-DIST',
    sourceId: 'building_decree',
    locus: '제34조제1항',
    gist: '거실에서 직통계단까지 보행거리 30m 이하 (구조·용도에 따라 50m·75m).',
    quote:
      '거실의 각 부분으로부터 직통계단에 이르는 보행거리가 30미터 이하가 되도록 설치하여야 한다',
    strength: 'hard',
    penalty: '건축법 위반: 인허가 불가',
    tags: ['보행거리', '직통계단', '피난', '동선'],
  },
  {
    id: 'FIRE-DAMPER',
    sourceId: 'escape_rule',
    locus: '제14조제2항제3호',
    gist: '풍도가 방화구획을 관통하면 방화댐퍼를 설치해야 한다.',
    quote:
      '환기ㆍ난방 또는 냉방시설의 풍도가 방화구획을 관통하는 경우에는 그 관통부분에 방화댐퍼를 설치할 것',
    strength: 'hard',
    penalty: '건축법 위반: 인허가 불가',
    tags: ['방화댐퍼', '풍도', '덕트', '방화구획', '공조'],
    note:
      '청정 공조와 방화구획이 실제로 충돌하는 지점이다. 면제 규정은 반도체공장 한정이라 제약 시설에는 적용되지 않는다.',
  },
  {
    id: 'VENT-RATE',
    sourceId: 'osh_rule',
    locus: '제430조 (국소배기장치의 성능 등)',
    gist: '유해물질 취급 시 필요환기량은 계산식으로 정해진 법정 최소치다.',
    quote: '사업주는 유해물질을 취급하는 작업장에 대하여 필요환기량을 계산하여 환기하여야 한다',
    strength: 'hard',
    tags: ['환기', 'ACH', '유해물질', '용제', '분진'],
    note:
      '청정도 목적의 환기횟수(ACH)는 법에 없지만, 용제·분진 같은 유해물질 목적의 환기는 의무다. 목적을 나눠서 봐야 한다.',
  },
  {
    id: 'CTRL-VELOCITY',
    sourceId: 'osh_rule',
    locus: '제429조 및 별표13',
    gist: '국소배기장치의 제어풍속 법정 최소치.',
    quote: '국소배기장치의 제어풍속은 별표 13에서 정하는 기준 이상이 되도록 하여야 한다',
    strength: 'hard',
    tags: ['제어풍속', '국소배기', '환기', '분진'],
  },
  {
    id: 'EMERGENCY-EXIT',
    sourceId: 'osh_rule',
    locus: '제17조 (비상구의 설치)',
    gist: '비상구는 출입구와 다른 방향, 3m 이상 이격, 0.75m × 1.5m 이상.',
    quote:
      '비상구는 출입구와 같은 방향에 있지 아니하고, 출입구로부터 3미터 이상 떨어져 있을 것. 너비 0.75미터 이상, 높이 1.5미터 이상일 것',
    strength: 'hard',
    tags: ['비상구', '피난', '문', '기하'],
  },
  {
    id: 'SMOKE-PRESS',
    sourceId: 'nfpc501a',
    locus: '제6조 (차압 등)',
    gist: '부속실 최소 차압 40Pa. 스프링클러가 있으면 12.5Pa. 문 개방력 110N 이하.',
    quote:
      '제연구역과 옥내와의 사이에 유지하여야 하는 최소차압은 40파스칼 이상으로 하여야 한다. 다만, 옥내에 스프링클러설비가 설치된 경우에는 12.5파스칼 이상으로 한다',
    strength: 'hard',
    tags: ['제연', '부속실', '차압', '40Pa', '계단', '소방'],
    note:
      '청정 차압과 제연 차압은 목적이 다르고 값도 다르다. 계단실에 접한 문은 두 기준을 동시에 만족해야 한다.',
  },
  {
    id: 'PENALTY-FACILITY',
    sourceId: 'pharm_act',
    locus: '제76조제2항',
    gist: '시설기준 위반은 허가취소 또는 업무정지.',
    quote: '시설기준에 미달한 경우에는 허가를 취소하거나 업무의 정지를 명할 수 있다',
    strength: 'hard',
    tags: ['제재', '허가취소', '업무정지', '시설기준'],
  },
  {
    id: 'PENALTY-GMP',
    sourceId: 'pharm_act',
    locus: '제95조제1항제7호의2',
    gist: 'GMP 기준 위반은 징역 1년 이하 또는 벌금 1천만원 이하.',
    quote: '1년 이하의 징역 또는 1천만원 이하의 벌금에 처한다',
    strength: 'hard',
    tags: ['제재', '벌금', '징역', 'GMP'],
  },
  {
    id: 'PRES-CONTAIN',
    sourceId: 'guide2010',
    locus: 'p.24 그림6 (분진 발생 지역의 차압 흐름)',
    gist: '분진이 많이 나는 작업실은 일부러 저압으로 만든다. 일반 캐스케이드와 반대다.',
    quote:
      '분진이 많이 생겨 교차오염 가능성이 높은 작업실의 경우 다양한 차압 흐름이 생성될 수 있다',
    strength: 'soft',
    tags: ['분진', '봉쇄', 'containment', '음압', '타정', '과립', '혼합', '칭량'],
    note:
      '내용고형제가 정확히 이 경우다. "깨끗한 방이 고압"이라는 규칙을 분진 발생실에 적용하면 전부 거짓 위반이 난다. 방마다 보호 대상인지 봉쇄 대상인지 먼저 물어야 한다.',
  },
  {
    id: 'PRES-CASCADE',
    sourceId: 'guide2010',
    locus: 'p.23 (차압 흐름의 형태)',
    gist: '차압 흐름은 Cascade · Sink · Bubble 세 형태가 있다.',
    quote:
      '교차오염 및 미생물 오염을 방지하기 위해서는 적절한 차압관리가 필요하다. 일반적인 차압 흐름에 대한 형태는 Cascade, Sink, Bubble 형태가 있다',
    strength: 'soft',
    tags: ['Cascade', 'Sink', 'Bubble', '차압', '전실'],
    note: '도면 범례의 SINK ZONE 표기가 이 Sink 형태를 가리킨다.',
  },
  {
    id: 'ACH-NO-BASIS',
    sourceId: 'guide2010',
    locus: '해당 조문 없음',
    gist: '청정도 목적의 환기횟수(ACH) 수치는 국내외 어느 조문에도 없다.',
    quote: '(해당 수치를 정한 조문이 확인되지 않음)',
    strength: 'practice',
    tags: ['ACH', '환기횟수', '관행', '근거없음'],
    note:
      '흔히 쓰는 "C급 20회/h" 같은 값은 관행이다. 유해물질 목적 환기는 별개로 법정 의무가 있다(산안규칙 제430조).',
  },
  {
    id: 'SAME-GRADE-PRES',
    sourceId: 'guide2010',
    locus: '해당 조문 없음',
    gist: '같은 등급 사이 5~10Pa 같은 값은 규격에 없다.',
    quote: '(해당 수치를 정한 조문이 확인되지 않음)',
    strength: 'practice',
    tags: ['차압', '동일등급', '관행', '근거없음', '5Pa', '10Pa'],
    note:
      '설계사 사내 표준일 가능성이 높다. 도면 범례에 적힌 값이 곧 그 시설의 자사 기준이므로, 그 범례와 대조해야 한다.',
  },
]

export const ARTICLE_BY_ID = new Map(ARTICLES.map((a) => [a.id, a]))

/**
 * 아주 단순한 검색이다. 형태소 분석 없이 토큰 겹침으로 점수를 낸다.
 * 법령 검색에서 중요한 건 순위가 아니라 **원문을 그대로 보여주는 것**이라
 * 이 정도로도 쓸 만하다. 답을 지어내지 않는 게 핵심이다.
 */
export function searchArticles(q: string): { article: Article; score: number }[] {
  const query = q.trim()
  if (!query) return []
  const terms = query
    .split(/[\s,·]+/)
    .map((t) => t.replace(/[?!.]/g, ''))
    .filter((t) => t.length > 0)

  const scored = ARTICLES.map((a) => {
    const hay = `${a.gist} ${a.quote} ${a.locus} ${a.note ?? ''} ${SOURCES[a.sourceId].name}`
    let score = 0
    for (const t of terms) {
      if (a.tags.some((tag) => tag.includes(t) || t.includes(tag))) score += 3
      if (hay.includes(t)) score += 2
      // 두 글자 이상이면 부분 일치도 본다
      if (t.length >= 2 && hay.toLowerCase().includes(t.toLowerCase())) score += 1
    }
    return { article: a, score }
  }).filter((r) => r.score > 0)

  return scored.sort((a, b) => b.score - a.score)
}
