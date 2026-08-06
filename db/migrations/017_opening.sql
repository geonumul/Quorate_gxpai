-- 017: 개구부(opening) - **문만 있는 게 아니었다.** (2026-07-30)
--
-- ## 왜 이 표가 필요한가
--
-- 지금까지 우리는 방과 방 사이를 `door_adjacency`(009) 하나로만 봤다. 그런데 도면
-- 범례를 전수로 읽어 보니 벽을 뚫는 것이 **다섯 가지**다. 각각 규칙이 다르다.
--
--   door             일반 문. `Airtight Door` 같은 종류 표기가 따로 붙기도 한다(1089)
--   pass_box         P/B. **인터락 필수**, HEPA 필터, 환기횟수 보증, 등급 상속, 크기 표기
--   pass_through     P/T. 패스박스와 같은 요구를 받는다
--   mouse_hole       컨베이어가 지나가는 구멍. **문이 아니다.** 차압만 걸린다
--   equipment_panel  장비반입용 판넬 = `Removable Wall Panel`. 미사용시 밀폐
--
-- ## 근거 (docs/24_주기패널_설계기준_2026-07-30.md)
--
-- 인터락 필수 - **출처 4건**
--   1116 CD-C6-1F-009 / 1010 3F-009 (영문 원문)
--     "Interlock device should be necessarily installed in pass box."
--     "Both airlock doors should not be opened simultaneously."
--   1068 A07  "Pass Box & Pass Through는 Interlock Device 설치 필수"
--   1089 A07  "모든 Pass Box & Pass Through는 Interlock Device 설치 필수"
--
-- 등급 상속 - **출처 4건**
--   1068 A02  "Pass Box(P/B)의 설계는 인접한 청정실의 높은 청정도 등급을 따른다"
--   580 범례 / 고시 별표1 제4호 타목 / 새GMP QnA 문16 (전실 규칙과 같다)
--
-- HEPA + 환기횟수
--   1068 A02  "청정구역(Grade B, C & D)에 설치되는 Pass Box에는 HEPA Filter 설치 및
--              환기횟수를 보증하여야 함"
--
-- 마우스홀
--   1077 "Mouse Hole 사이즈는 장비(Conveyor) 사이즈 및 이송하는 반제품 규격에
--         적합하게 정압을 고려하여 설계한다"
--   994 는 0Pa(통압), 1077 은 ΔP 10~15, 879 는 15Pa→0Pa. **프로젝트마다 다르다.**
--
-- 장비반입용 판넬
--   1089 A18 "장비반입문은 미사용시에는 밀폐되어있어야 함"
--            "장비반입동선은 장비의 수리 등을 위한 장비반출동선과 동일하다"
--
-- ## 하지 않는 것
--
-- - **추출기가 아직 없다.** 이 표는 비어 있는 채로 시작한다. 규칙은 행이 없으면
--   판정하지 않는다(0건). "위반 없음"이 아니라 **"판정 불가"** 다.
--   그 구분을 규칙 쪽에서 지킨다.
-- - `kind` 를 CHECK 로 묶지 않는다. 도면마다 새 종류가 나온다(`Airtight Door`,
--   `Roll up door`, `SPEED DOOR`, `자동문`, `Emergency Window`).
--   대신 아래 주석에 지금까지 본 값을 적어 둔다.

CREATE TABLE IF NOT EXISTS opening (
    id            BIGSERIAL PRIMARY KEY,
    run_id        TEXT NOT NULL,
    -- 어느 두 방을 잇나. 한쪽이 NULL 이면 외벽(반입구, 비상창 등)이다.
    room_a        BIGINT REFERENCES room(id),
    room_b        BIGINT REFERENCES room(id),
    kind          TEXT NOT NULL,
    -- 도면에 적힌 이름 그대로. 우리가 kind 로 옮길 때 무엇을 봤는지 남긴다.
    raw_label     TEXT,
    -- 크기(mm). 1073 은 `P/B 600*600`, 화장품은 `AIR LOCK (3000x4000H)`.
    width_mm      DOUBLE PRECISION,
    height_mm     DOUBLE PRECISION,
    -- 인터락: TRUE/FALSE/NULL. **NULL 은 '없다'가 아니라 '인터락 도면이 없다'** 다.
    has_interlock BOOLEAN,
    -- 경보 방식. 1116/1010 영문 주기가 `Visual and/or audible` 이라 한다.
    alarm_kind    TEXT,
    has_hepa      BOOLEAN,
    -- 이 개구부에 요구되는 차압(Pa). 마우스홀은 0(통압)일 수 있다.
    delta_pa      DOUBLE PRECISION,
    -- 개구부 자체에 등급이 적혀 있으면 그 값(패스박스는 인접 상위를 따른다).
    grade         TEXT,
    -- 도면 좌표. 어느 벽에 있는지 되짚기 위해.
    x             DOUBLE PRECISION,
    y             DOUBLE PRECISION,
    layer         TEXT,
    src_file      TEXT
);

CREATE INDEX IF NOT EXISTS opening_run_idx  ON opening(run_id);
CREATE INDEX IF NOT EXISTS opening_kind_idx ON opening(run_id, kind);

COMMENT ON TABLE opening IS
  '벽을 뚫는 모든 것. 문만이 아니다 - 패스박스, 패스스루, 마우스홀, 장비반입용 판넬. '
  '각각 규칙이 다르다. docs/24_주기패널_설계기준_2026-07-30.md 참조.';
COMMENT ON COLUMN opening.kind IS
  'door | pass_box | pass_through | mouse_hole | equipment_panel | window | other. '
  '도면에서 본 원문: Airtight Door, Roll up door, SPEED DOOR, 자동문, Emergency Window, '
  'P/B, Pass Through, Mouse Hole, Removable Wall Panel, 장비반입용 판넬.';
COMMENT ON COLUMN opening.has_interlock IS
  'TRUE/FALSE/NULL. **NULL 은 판정 불가**(인터락 도면이 없는 시설). FALSE 와 다르다.';
COMMENT ON COLUMN opening.alarm_kind IS
  'visual | audible | both | null. 1116·1010 "A visual and/or audible warning system".';

-- 추가 (2026-07-30, 같은 날): 패스박스에 **방향**이 적힌다.
--   06_의료기기필러_A 의 `X_PLAN$0$크린장비(패스박스)` 레이어 텍스트가 `IN` / `OUT` 이다.
--   입고용과 출고용을 나눠 쓴다(1068 장비배치평면도의 `Airlock in` / `Airlock out` 과 같은 사고).
ALTER TABLE opening ADD COLUMN IF NOT EXISTS direction TEXT;
COMMENT ON COLUMN opening.direction IS
  'in | out | both | null. 06_의료기기필러_A 패스박스 레이어에 IN/OUT 이 적혀 있다. '
  '입실 체인과 퇴실 체인이 따로인 것과 같은 사고(1073, 1068).';

-- 추가 2 (2026-07-30): **에어커튼이 개구부 자리에 온다.**
--   913 세포배양산업 지원센터 실간차압도가 입고전실·출하전실·폐기물전실·탈의실 경계마다
--   `Air Curtain` 을 표기한다. 문이 아니라 **기류로 차단**하는 방식이다.
--   물리적 분리가 아니므로 GMP 관점에서 논쟁적이고, 그래서 **따로 세야 한다**.
--   같은 도면에 `Auto Sliding Door`, `Air gun`, `LINE MARKING` 도 있다.
--     - Air gun 은 개구부가 아니라 유틸리티 사용점이다(여기 넣지 않는다)
--     - LINE MARKING 은 벽 없이 바닥선으로 나눈 **구획**이다. 개구부도 벽도 아니다.
--       방 폴리곤 추출기가 벽으로 읽으면 가짜 방이 생긴다. 별도 처리가 필요하다.
COMMENT ON COLUMN opening.kind IS
  'door | pass_box | pass_through | mouse_hole | equipment_panel | air_curtain | window | other. '
  '도면에서 본 원문: Airtight Door, Roll up door, SPEED DOOR, 자동문, Auto Sliding Door, '
  'Emergency Window, P/B, Pass Through, Mouse Hole, Removable Wall Panel, 장비반입용 판넬, '
  'Air Curtain.';
