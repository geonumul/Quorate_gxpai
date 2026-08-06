-- 019: 회전 버그를 고치고 나서 새로 읽은 것들. (2026-07-30)
--
-- 주기 패널 추출의 회전 버그를 고쳐 도면 294 -> 577장을 읽게 됐다
-- (docs/25_주기패널_회전버그_수정후_2026-07-30.md). 거기서 나온 칸들이다.
--
-- ## capacity_persons - 탈의실에 인원수가 적힌다
--
--   1. 의료기기,필러 컨셉도면 1층 : `탈의실(남) (16명)`  `탈의실(여) (3명)`
--   갱의실 규모 산정 근거다. 남녀 분리 여부와 함께 봐야 한다
--   (1068 평면도 Remark: "면적이 협소하여서 ... 갱의실의 남녀구분이 반영되지 않았음").
--
-- ## ceiling_height_approx - `약` 이 붙은 값이 있다
--
--   `일반 복도 1 (NC) (약 2.3m)`   `Deck (약 2.5m)`   `식당 (약 2.5m)`
--   개념설계 단계라 확정이 아니다. 숫자만 담으면 개략값과 확정값이 섞인다.
--
-- ## storage_temp - 보관 온도 조건이 세 종류다
--
--   관공서 컨셉도면 : 실온(1~30℃) / 냉장(2~8℃) / 냉동(-20℃ 이하)
--   1068 공조구분도 : W1COLD(CNC) 냉장실 공정 2~8℃, 디자인 3~7℃
--   1116 공조구분도 : AHU-W-102 P:1~30
--   -> 실온·냉장 각각 근거 2건. 냉동은 1건.
--
-- ## spec_undecided - 도면이 스스로 "미정"이라 적는다
--
--   관공서 컨셉도면 : `세척실??`
--   922 보툴리눔    : `냉동기실(?)`, "기계실의 구획 및 Black Utility의 배치는 상세설계시 결정함"
--   1068·1089      : "본 구역의 적용시스템은 ... 기본설계에서 결정하는 것으로 함"
--   1089 A08       : "실고(Room Height) ; 장비 설치에 적합한 실고를 적용한다"
--   -> 근거 4건. **확정값으로 읽으면 안 된다.** 규칙이 이 방을 판정하면 근거에 적어야 한다.
--
-- ## 하지 않는 것
--
-- - `storage_temp_min/max` 를 우리가 채우지 않는다. 도면이 `냉장` 이라고만 쓰면
--   `storage_temp='cold'` 만 넣고 수치는 NULL 이다. 2~8℃ 는 **다른 도면의 값**이다.
-- - 파렛트 랙은 방 속성이 아니라 가구다. `equipment` 표에 들어갈 것이라 여기 안 넣는다.

ALTER TABLE room ADD COLUMN IF NOT EXISTS capacity_persons      SMALLINT;
ALTER TABLE room ADD COLUMN IF NOT EXISTS ceiling_height_approx BOOLEAN;
ALTER TABLE room ADD COLUMN IF NOT EXISTS storage_temp          TEXT;
ALTER TABLE room ADD COLUMN IF NOT EXISTS storage_temp_min_c    DOUBLE PRECISION;
ALTER TABLE room ADD COLUMN IF NOT EXISTS storage_temp_max_c    DOUBLE PRECISION;
ALTER TABLE room ADD COLUMN IF NOT EXISTS spec_undecided        BOOLEAN;
ALTER TABLE room ADD COLUMN IF NOT EXISTS wall_spec             TEXT;
ALTER TABLE room ADD COLUMN IF NOT EXISTS room_code             TEXT;

COMMENT ON COLUMN room.capacity_persons IS
  '수용 인원. 도면이 방 이름 옆에 적는다: 탈의실(남) (16명). 갱의실 규모 산정 근거.';
COMMENT ON COLUMN room.ceiling_height_approx IS
  'TRUE = 천장고가 `약 2.3m` 처럼 개략값이다. 개념설계 단계 표기. '
  '확정값과 섞으면 안 된다.';
COMMENT ON COLUMN room.storage_temp IS
  'ambient(실온 1~30℃) | cold(냉장 2~8℃) | frozen(냉동 -20℃ 이하) | null. '
  '도면이 `냉장(2~8℃)` 처럼 이름과 범위를 같이 적기도 하고 `냉장실` 만 적기도 한다.';
COMMENT ON COLUMN room.spec_undecided IS
  'TRUE = 도면이 스스로 미정이라 적었다. `세척실??`, `냉동기실(?)`, '
  '"기본설계에서 결정하는 것으로 함", "장비 설치에 적합한 실고를 적용한다". '
  '근거 4건. 이 방을 판정할 때는 근거에 미확정임을 적어야 한다.';
COMMENT ON COLUMN room.wall_spec IS
  '벽 사양 원문. `THK150 64K그라스울 판넬`, `클린판넬 t50`, `몰탈위 지정색 수성페인트`. '
  '훈증구역은 규격이 다르다(1089). 두께만 담으면 심재와 훈증 적합성을 잃는다.';
COMMENT ON COLUMN room.room_code IS
  '도면이 쓴 방 코드 원문. 프로젝트마다 체계가 다르다: `3203`(1116, 네 자리 숫자), '
  '`S223`/`D332`(내용고형제 건축도면, 문자+세 자리). 정규식 하나로 못 판다.';
