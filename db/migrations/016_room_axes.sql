-- 016: 방의 위험도 축과 높이 축을 **각각** 나눠 담는다. (2026-07-30)
--
-- ## 왜
--
-- 개념설계 도면 156장의 우측 주기 패널을 전수로 읽고 나서, 우리가 한 칸에 담으려던
-- 것들이 **서로 다른 것**임을 알았다. 자세히는 docs/24_주기패널_설계기준_2026-07-30.md.
--
-- ### 위험도가 한 축이 아니다 - 넷이다
--
--   중요도(품질)   1116·1010 `중요도 구분도`  LEVEL 1~5
--                  [Core & Critical / Major / Minor / CNC / NC(Black Area)]
--                  재는 것: **제품 품질**에 미치는 위험
--
--   오염도(독성)   1073 `오염도 구분도`        LEVEL 1~5
--                  [High / Medium / Low / Rare / No Contaminant]
--                  재는 것: **독성 원료·제품 노출** 위험(작업자, 환경)
--
--   생물안전등급   1068·1089 `제조공정구역 표시도`   BL1 / BL2 / BL3
--   교차오염 위험  같은 도면   Open Process | Closed Process × Low/Moderate/High
--
-- **중요도와 오염도는 라벨이 똑같이 `LEVEL 1~5` 다.** 이름만 보고 한 칸에 넣으면
-- 조용히 섞인다. 폐기물 처리구역은 중요도로는 낮고 오염도로는 Level 3 이다.
-- 무균공정실은 둘 다 Level 1 이다. **방향은 같고 재는 대상이 다르다.**
--
-- ### 높이가 네 가지다
--
--   ceiling_height_m  천장고(Ceiling Height)   015 에서 이미 만들었다
--   slab_height_m     슬라브고                 1116 `3M/7M_(Ceiling Height/슬라브고)`
--                                              1010 은 조합이 8종이다
--                                              (2.7/6.8, 2.7/4.5, 3/6.8, 3/4.5,
--                                               3.2/4.5, 3.5/4.5, 4/6.8, 4.5/6.8)
--   room_height_m     실고(Room Height)        1068·1089 `실고(Room Height) ; 2500mm`
--   floor_level_m     계획고(FH) / 상대레벨(EL) 화장품 컨셉도면 `FH+48.0 (EL+200)`
--
-- 천장고만 저장하면 1010 에서 **절반을 버린다**.
--
-- ### 훈증 여부가 벽 사양을 바꾼다
--
--   1089 `청정실 훈증구역 표시도`:
--     "과산화수소 훈증구역의 클린판넬은 훈증에 적합한 규격을 적용하여야 한다"
--   1068 `청정도구분도`: `Grade B(과산화수소 훈증구역)` - 등급 이름에 붙여 쓴다
--
-- ## 하지 않는 것
--
-- - **기본값을 넣지 않는다.** 전부 NULL 허용이고, 도면에 없으면 NULL 로 둔다.
--   NULL 은 "없다"가 아니라 "**모른다**"다. 규칙이 판정하지 않는다.
-- - 값 목록을 CHECK 로 묶지 않는다. 프로젝트마다 문자가 다르다
--   (CNC 가 580 은 E~H 4종, 1116 은 E/F 2종, 1089 는 이름 그대로).

-- ── 위험도 축 ─────────────────────────────────────────────────
ALTER TABLE room ADD COLUMN IF NOT EXISTS importance_level  SMALLINT;
ALTER TABLE room ADD COLUMN IF NOT EXISTS contaminant_level SMALLINT;
ALTER TABLE room ADD COLUMN IF NOT EXISTS biosafety_level   TEXT;
ALTER TABLE room ADD COLUMN IF NOT EXISTS process_openness  TEXT;
ALTER TABLE room ADD COLUMN IF NOT EXISTS cross_contam_risk TEXT;

COMMENT ON COLUMN room.importance_level IS
  '중요도 LEVEL 1~5 (1116·1010 중요도 구분도). 1=Core&Critical/High Risk … 5=NC/No Risk. '
  '**제품 품질** 위험이다. contaminant_level 과 라벨이 같지만 다른 축이다.';
COMMENT ON COLUMN room.contaminant_level IS
  '오염도 LEVEL 1~5 (1073 오염도 구분도). 1=High Contaminant … 5=No Contaminant. '
  '**독성 물질 노출** 위험이다. importance_level 과 섞으면 안 된다.';
COMMENT ON COLUMN room.biosafety_level IS
  '생물안전등급 BL1/BL2/BL3 (1068·1089 제조공정구역 표시도). 작업자 안전 축.';
COMMENT ON COLUMN room.process_openness IS
  'open | closed. 1068·1089 "교차오염 위험: Open Process / Closed Process".';
COMMENT ON COLUMN room.cross_contam_risk IS
  'low | moderate | high. 위 도면의 교차오염 위험 등급.';

-- ── 높이 축 ───────────────────────────────────────────────────
ALTER TABLE room ADD COLUMN IF NOT EXISTS slab_height_m DOUBLE PRECISION;
ALTER TABLE room ADD COLUMN IF NOT EXISTS room_height_m DOUBLE PRECISION;
ALTER TABLE room ADD COLUMN IF NOT EXISTS floor_level_m DOUBLE PRECISION;

COMMENT ON COLUMN room.slab_height_m IS
  '슬라브고(m). 1116·1010 높이표시도가 "3M/7M_(Ceiling Height/슬라브고)" 로 **쌍**으로 적는다. '
  '천장고만 읽으면 절반을 버린다.';
COMMENT ON COLUMN room.room_height_m IS
  '실고(Room Height, m). 1068·1089 청정실 높이표시도. 청정실 마감 실내고. '
  '"장비 설치에 적합한 실고를 적용한다" 처럼 **숫자가 없는 방**이 정상으로 존재한다 → NULL.';
COMMENT ON COLUMN room.floor_level_m IS
  '계획고 FH(m, 절대). 화장품 컨셉도면 "FH+48.0 (EL+200)". EL(상대)은 층 기준면과 함께 봐야 해서 '
  '지금은 담지 않는다.';

-- ── 훈증 ──────────────────────────────────────────────────────
ALTER TABLE room ADD COLUMN IF NOT EXISTS fumigation TEXT;

COMMENT ON COLUMN room.fumigation IS
  'vhp | vhp_option | null. 1089 청정실 훈증구역 표시도. '
  'vhp=청정실 및 Pass Box 훈증(Grade B 무균구역), vhp_option=생물학적 물질 간접 오염구역(Option). '
  '훈증구역은 클린판넬 규격이 다르다 → 벽 사양 결정 요소.';
