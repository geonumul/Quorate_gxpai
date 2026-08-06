-- 020: IOQ 검증 서식이 준 방별 부피·설계풍량·요구 환기횟수. (2026-07-31)
--
-- ## 왜 지금인가 - HVAC-001 을 못 켜던 이유가 자료를 안 열어서였다
--
-- `hvac_001` 은 급기 풍량을 **도면에서 뽑은 급기구 합**으로만 받았다.
-- 그리고 부피를 `면적 x 천장고` 로 계산했다. 둘 다 우리가 만든 값이다.
-- 우리가 만든 값으로 우리 값을 검증하면 아무것도 증명하지 않는다.
--
-- 발주처 IOQ `서식 11 풍량 및 환기횟수 검증.docx` 에 다 있었다.
--
--     HEPA Filter No. | RoomName | 부피(m3) | 설계풍량(m3/hr) | 환기횟수(회/hr)
--     P107-HP01       | 갱의실     | 31.3    | 630            | 20
--     Q201-HP01       | 한도시험실  | 18.63   | 880            | 30
--
-- 630 / 31.3 = 20.1. 계산이 맞는다. **발주처가 스스로 검산해 둔 자료다.**
--
-- ## required_ach - 등급별이 아니라 **방별**이다
--
-- 이게 제일 중요하다. 우리 `ach_by_grade` 는 등급 하나에 값 하나였다.
-- 그런데 IOQ 는 **같은 등급 안에서도 방마다 다르게** 적는다.
--
--     갱의실     20 회/hr      갱의실-2   30 회/hr
--     탈의실     20 회/hr      한도시험실  30 회/hr
--
-- 등급 기준만 갖고 판정하면 `갱의실 20회` 를 미달로 찍는다 - 거짓 위반이다.
-- **방별 값이 있으면 그것이 이긴다.** 등급 기준은 방별 값이 없을 때 쓰는 폴백이다.
--
-- ## design_airflow_cmh 를 airflow_cmh 와 따로 두는 이유
--
--     airflow_cmh         **우리가** 도면 급기구를 방 경계로 묶어 합한 값
--     design_airflow_cmh  **발주처가** 설계서에 적은 값
--
-- 한 칸에 담으면 어느 쪽인지 모른다. 그리고 **둘이 어긋나는 것이 곧 발견**이다.
-- 우리 추출이 틀렸거나, 도면과 설계서가 어긋났거나 둘 중 하나다.
-- 섞어 버리면 그 신호가 사라진다. `core/value.py` 의 basis 구분과 같은 이유다.
--
-- ## [주의] 이건 설계값이지 실측값이 아니다
--
-- IOQ 서식에 `급기풍량(m3/hr)` 칸이 따로 있는데 **빈 양식이라 비어 있다.**
-- 시험 때 사람이 적는 칸이다. 그러니 `origin="design"`, `basis="client"` 다.
-- 실측을 받으면 그때 또 다른 칸(`measured_airflow_cmh`)이 필요해진다 - 지금은 안 만든다.
--
-- ## [함정] 설계풍량은 방 값이지 HEPA 값이 아니다
--
-- 한 방에 HEPA 가 넷이면 행이 넷인데 **네 행에 같은 값이 적혀 있다.**
-- 합쳤더니 HEPA 2개 방은 60회, 4개 방은 120회가 나왔다 - 요구값 30회의 정확한 배수.
-- 요구값과 대 보지 않았으면 전 방을 2~4배로 부풀린 채 넘어갔다.
-- 적재하는 쪽에서 합치지 않는다.
--
-- ## 하지 않는 것
--
-- - 부피를 우리가 계산해 채우지 않는다. 발주처 값이 있을 때만 넣는다
-- - 요구 환기횟수의 기본값을 두지 않는다. 없으면 NULL 이고 등급 기준으로 간다
-- - 설계풍량을 airflow_cmh 에 복사하지 않는다. 출처가 다르다

ALTER TABLE room ADD COLUMN IF NOT EXISTS volume_m3           DOUBLE PRECISION;
ALTER TABLE room ADD COLUMN IF NOT EXISTS design_airflow_cmh  DOUBLE PRECISION;
ALTER TABLE room ADD COLUMN IF NOT EXISTS required_ach        DOUBLE PRECISION;
ALTER TABLE room ADD COLUMN IF NOT EXISTS airflow_source      TEXT;

COMMENT ON COLUMN room.volume_m3 IS
  '방 체적(m3). **발주처 자료가 준 값만 넣는다.** IOQ 서식 11, 부하계산서 ROOM부하. '
  '면적 x 천장고로 우리가 계산한 값은 여기 넣지 않는다 - 그건 규칙이 그때그때 계산한다. '
  '이 칸이 있으면 HVAC-001 이 이것을 먼저 쓴다(발주처 값이 우리 계산을 이긴다).';
COMMENT ON COLUMN room.design_airflow_cmh IS
  '발주처 설계서의 급기 풍량(CMH). `airflow_cmh`(우리가 도면 급기구를 합한 값)와 '
  '**따로 둔다.** 둘이 어긋나는 것이 발견이다 - 한 칸에 담으면 그 신호가 사라진다. '
  'IOQ 서식 11 은 한 방에 HEPA 가 여럿이어도 방 값을 행마다 반복해 적는다. 합치면 안 된다.';
COMMENT ON COLUMN room.required_ach IS
  '이 방에 요구되는 환기횟수(회/hr). **등급별이 아니라 방별이다.** '
  'IOQ 에서 같은 등급 안의 갱의실이 20, 갱의실-2 가 30 이었다. '
  '등급 기준(ach_by_grade)만으로 판정하면 거짓 위반이 난다. 이 값이 있으면 이것이 이긴다.';
COMMENT ON COLUMN room.airflow_source IS
  'drawing(도면 급기구 합) | ioq(IOQ 검증 서식) | load_calc(부하계산서) | manual. '
  '감사 추적용. 어느 자료에서 온 값인지 모르면 어긋났을 때 어느 쪽이 틀렸는지 못 가린다.';
