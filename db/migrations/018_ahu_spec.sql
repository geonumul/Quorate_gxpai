-- 018: AHU 사양 - **온습도는 방 속성이 아니라 계통 속성이었다.** (2026-07-30)
--
-- ## 어디서 왔나
--
-- 공조구분도의 주기 패널이 AHU 하나마다 사양 묶음을 싣는다. 두 설계사가 표기만
-- 다르고 내용이 같다(docs/24_주기패널_설계기준_2026-07-30.md 3절, 부록 A-2).
--
-- ### 1116 HK이노엔 / 1010 내용고형제 리모델링 - **표**로 싣는다
--
--   AHU No.    | Clean Class | Temp. & Humidity              | Remark
--   AHU-W-101  | CNC         | D:20±3 P:15~25 / D:RH60% P:RH70% | 보관소 HVAC,
--                                                                24hr/day 365day,
--                                                                Pre + 1st & 2nd Medium,
--                                                                Terminal Diffuser,
--                                                                Ceiling Level + Low Level Return
--   AHU-Q-101  | Grade D     | D:20±2 P:20~25 / D:RH60% P:RH70% | Terminal HEPA
--   AHU-P303   | Grade D     | D:22±2 P:20~25 / D:RH40% P:RH50% | 저습 구역
--
--   주기 2) **D: Design Requirement, P: Process Requirement**   <- 도면이 직접 적어 준다
--   주기 7) HVAC System Numbering : Type - Zoning Area Section - Serial No.
--            Type   : AHU(Air Handling Unit) / DHU(Dehumidify Unit) / UC(Unit Cooler)
--            Zoning : P(Production Area) / W(Warehouse) / Q(QC Area)
--
-- ### 1068 병원 첨단바이오 / 1089 혁신항암치료연구센터 - **문장**으로 싣는다
--
--   P1AHU1(Grade C, D, CNC)
--     온도    : 공정 요구사항 20~25℃, 디자인 요구사항 22±2℃(목표 온도: 20~24℃)
--     상대습도 : 공정 요구사항 70%RH 이하, 디자인 요구사항 65%RH 이하
--     SA: Terminal HEPA Filter
--     RA: 80~90%(Low Level Return Type)      <- 1089 7층 P2AHU5/6 은 RA 0%(전배기)
--     EA: 종말처리시스템(HEPA Filter 통과 후 배기)
--   W1COLD(CNC) - 냉장실 : 공정 2~8℃, 디자인 3~7℃
--   Q1EHP(CNC)(EHP + 환기시스템) : 공정 15~25℃
--     "본 구역의 적용시스템은 초기 구축비용 및 유지비용 등을 고려하여
--      **기본설계에서 결정하는 것으로 함**"   <- 개념설계 단계에서 미확정
--
-- ## 무엇을 담나
--
-- - **공정 요구(process)와 설계 요구(design)를 따로** 담는다. 환기횟수와 같은 2단 구조다.
--   설계 요구가 공정 요구보다 엄격하다(온도 폭이 좁고 습도 상한이 낮다).
--   `HVAC-001` 이 `design_ach_by_grade` 를 따로 받는 것과 같은 사고다.
-- - 이름 규칙이 프로젝트마다 다르므로 **파싱한 결과와 원문을 같이** 남긴다.
--   `raw_label` 이 있으면 우리가 무엇을 보고 zone/type 을 정했는지 되짚을 수 있다.
--
-- ## 하지 않는 것
--
-- - `±` 를 풀어 min/max 로만 담지 않는다. `20±3` 과 `17~23` 은 **같은 범위지만 다른 표기**이고,
--   도면이 무엇이라 적었는지가 감사에서 중요하다. 원문(`temp_design_raw`)을 남긴다.
-- - 미확정(`기본설계에서 결정`)은 NULL 로 둔다. **0 이나 추정값으로 채우지 않는다.**
-- - 계통과 방을 잇는 것은 `room_ahu` 표로 따로 둔다. 한 AHU 가 여러 등급을 담당한다
--   (`P1AHU1(Grade C, D, CNC)`) 이므로 AHU 에 등급 하나만 적을 수 없다.

ALTER TABLE ahu ADD COLUMN IF NOT EXISTS raw_label        TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS unit_type        TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS zone             TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS serial_no        TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS clean_classes    TEXT;
-- 온도
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS temp_process_raw TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS temp_process_min DOUBLE PRECISION;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS temp_process_max DOUBLE PRECISION;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS temp_design_raw  TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS temp_design_min  DOUBLE PRECISION;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS temp_design_max  DOUBLE PRECISION;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS temp_target_raw  TEXT;
-- 상대습도(상한만 적히는 경우가 많다)
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS rh_process_raw   TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS rh_process_max   DOUBLE PRECISION;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS rh_design_raw    TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS rh_design_max    DOUBLE PRECISION;
-- 공기 구성
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS sa_filter        TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS ra_ratio_raw     TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS ra_type          TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS ea_treatment     TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS full_exhaust     BOOLEAN;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS operation_hours  TEXT;
-- 개념설계 단계에서 확정되지 않은 계통 표시
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS undecided        BOOLEAN;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS remark           TEXT;
ALTER TABLE ahu ADD COLUMN IF NOT EXISTS src_file         TEXT;

COMMENT ON COLUMN ahu.raw_label IS
  '도면에 적힌 이름 그대로(AHU-W-101, P1AHU1, W1COLD, Q1EHP …). '
  '이름 규칙이 프로젝트마다 달라 zone/type 을 무엇으로 정했는지 되짚기 위해 남긴다.';
COMMENT ON COLUMN ahu.unit_type IS
  'AHU(Air Handling Unit) | DHU(Dehumidify Unit) | UC(Unit Cooler) | EHP(Electric Heat Pump) '
  '| GHP(Gas Engine Heat Pump) | COLD(냉장). 1116 주기 5)7) 에 약어 정의가 있다.';
COMMENT ON COLUMN ahu.zone IS
  'P(Production Area) | W(Warehouse) | Q(QC Area) | D(공정개발구역). '
  '1116 주기 7) 은 P/W/Q 셋만 정의한다. 1089 는 D 를 더 쓴다.';
COMMENT ON COLUMN ahu.clean_classes IS
  '이 계통이 담당하는 등급들, 쉼표로. 한 AHU 가 여럿을 담당한다: P1AHU1(Grade C, D, CNC). '
  '**등급 하나로 적을 수 없다.**';
COMMENT ON COLUMN ahu.temp_process_raw IS
  '공정 요구 온도 원문(P:15~25, 공정 요구사항 20~25℃). ± 표기를 풀지 않고 원문을 남긴다.';
COMMENT ON COLUMN ahu.temp_design_raw IS
  '설계 요구 온도 원문(D:20±3, 디자인 요구사항 22±2℃). 1116 주기 2) '
  '"D: Design Requirement, P: Process Requirement" 가 이 두 칸의 근거다.';
COMMENT ON COLUMN ahu.ra_ratio_raw IS
  '리턴 비율 원문(80~90%, 0%). 0% 면 전배기다 → full_exhaust=true.';
COMMENT ON COLUMN ahu.ra_type IS
  'Low Level Return Type(하부리턴) | Ceiling Level | Ceiling Level + Low Level Return. '
  '1068 환기횟수 주기: "CNC구역에 발열장비가 많으면 RA 를 하부리턴을 고려하여야 한다".';
COMMENT ON COLUMN ahu.ea_treatment IS
  '종말처리시스템(HEPA Filter 통과 후 배기) 등. 생물학적 물질·바이러스 취급 구역에 붙는다.';
COMMENT ON COLUMN ahu.undecided IS
  'TRUE = 개념설계 단계에서 계통이 확정되지 않았다. 1068·1089 EHP 계통 주기: '
  '"본 구역의 적용시스템은 초기 구축비용 및 유지비용 등을 고려하여 기본설계에서 결정하는 것으로 함". '
  '**확정값으로 읽으면 안 된다.**';

-- ── 계통과 방을 잇는다 ────────────────────────────────────────
-- 공조구분도는 방을 색으로 묶어 계통을 표시한다. 한 계통이 여러 방을, 한 방은 한 계통.
-- (이중화 계통이 나오면 이 가정을 고쳐야 한다 - 아직 사례를 못 봤다)
CREATE TABLE IF NOT EXISTS room_ahu (
    id       BIGSERIAL PRIMARY KEY,
    run_id   TEXT NOT NULL,
    room_id  BIGINT REFERENCES room(id),
    ahu_id   BIGINT REFERENCES ahu(id),
    -- 어떻게 이었나. 색 매칭인지 이름 표기인지 남긴다.
    method   TEXT
);
CREATE INDEX IF NOT EXISTS room_ahu_run_idx ON room_ahu(run_id);

COMMENT ON TABLE room_ahu IS
  '방 ↔ 공조계통. 공조구분도가 방을 색으로 묶어 계통을 나눈다. '
  'method 에 근거를 남긴다(color | label | manual).';
