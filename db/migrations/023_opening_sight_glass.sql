-- 023: 문의 관찰창(Sight Glass)과 자동닫힘. (2026-07-31)
--
-- ## 근거가 둘이다 - 문장과 물량
--
-- ### 발주처 F&DS(Clean Room) 5.1 Clean Panel
--
--     "Clean Room Door 에는 내부를 확인할 수 있도록 **Sight Glass 를 설치한다.**"
--     "**탈의실과 갱의실은 Sight Glass 설치를 제외한다.**"
--     "Sight Glass 은 먼지가 누적되지 않도록 턱이 없으며 평평한 구조로 한다."
--     "**이중 유리**를 사용한다."
--     "출입문은 **Auto Close** 기능이 있는 것을 적용한다."
--
-- ### 창호산출서 `07.창호산출서.xlsx` 패널 문 코드
--
--     PD01  `*1D/패널/**시창O**`      PD01A `*1D/패널/**시창X**`
--     PD01C `*1D/패널/시창O_W:900`    PD01B `*1D/패널/시창X_W:900`
--
-- **같은 크기 문인데 코드가 다르다.** 관찰창이 설계 항목이라는 뜻이다.
--
-- ## NULL 은 '없다'가 아니라 '모른다'다
--
-- `has_sight_glass = FALSE` 는 "관찰창이 없다"이고 `NULL` 은 "자료가 없다"이다.
-- 섞으면 관찰창 자료가 없는 시설에서 **전 문을 위반으로 찍는다.**
-- `OPN-004` 가 `FALSE` 일 때만 판정한다.
--
-- ## 하지 않는 것
--
-- - 규격(이중 유리·평평한 구조·크기)을 칸으로 만들지 않는다.
--   F&DS 가 "위치 및 규격은 사용자와 협의" 라고 했다. 도면에서도 못 본다
-- - 탈의·갱의 예외를 DB 에 박지 않는다. 규칙이 프로파일 낱말로 판단한다

ALTER TABLE opening ADD COLUMN IF NOT EXISTS has_sight_glass BOOLEAN;
ALTER TABLE opening ADD COLUMN IF NOT EXISTS auto_close      BOOLEAN;

COMMENT ON COLUMN opening.has_sight_glass IS
  '문에 관찰창(Sight Glass, 시창)이 있는가. **NULL = 모른다**(자료 없음), '
  'FALSE = 없다. 섞으면 자료 없는 시설의 전 문이 위반으로 찍힌다. '
  '근거: F&DS(Clean Room) 5.1 + 창호산출서 PD01(시창O)/PD01A(시창X) 코드.';
COMMENT ON COLUMN opening.auto_close IS
  '자동닫힘(Auto Close) 기능. F&DS 5.1 "출입문은 Auto Close 기능이 있는 것을 적용한다". '
  '**규칙은 아직 없다** - 도면에 이 정보가 없다.';
