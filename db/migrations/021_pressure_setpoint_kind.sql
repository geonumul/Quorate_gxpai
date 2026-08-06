-- 021: 차압 설정값이 **목표값인지 하한인지** 구분한다. (2026-07-31)
--
-- ## 왜 지금인가 - 근거가 둘이 됐고 뜻이 다르다
--
-- 그동안 `setpoint_pa` 하나에 도면 화살표 레이어 이름(`Air Flow 15Pa`)만 담았다.
-- 그건 **목표값**이라 `|실측 - 설정| <= 허용오차` 로 본다.
--
-- 발주처 IOQ `차압 검증` 서식을 열었더니 같은 구간에 값이 또 있는데 뜻이 다르다.
--
--     Clean Room(양압) | Clean Room(음압) | **허용기준(Pa)이상** | 결과(Pa)
--     P107 갱의실       | P106 복도-1      | 12                 | (빈칸)
--     P108 조제/투석/분쇄실| P114 복도-2     | 6                  | (빈칸)
--     P118 칭량전 보관실  | P119 물류전실-1  | 18                 | (빈칸)
--
-- **`이상` 이다. 하한이다.** 이걸 `setpoint_pa` 에 그냥 담으면
-- `6Pa 이상` 구간이 실제 20Pa 일 때 "설정값 불일치" 로 찍힌다 - 거짓 위반이다.
-- 하한을 넘는 것은 위반이 아니다. 환기횟수에서 상한을 안 보는 것과 같은 이유다.
--
-- ## setpoint_kind
--
--     target  도면 화살표 레이어. **목표값.** |실측 - 값| <= 허용오차
--     min     IOQ 차압 검증 서식. **하한.**   실측 >= 값
--
-- 기존 행은 전부 도면에서 온 것이라 `target` 으로 채운다.
-- NULL 은 `target` 과 같게 다룬다(예전 동작 보존).
--
-- ## source - 어느 자료에서 왔나
--
-- 근거가 둘 이상이면 **어긋나는 곳이 우리 버그**다. 출처를 안 적으면
-- 어긋났을 때 어느 쪽이 틀렸는지 못 가린다.
--
--     drawing  차압도 화살표 레이어
--     ioq      IOQ 차압 검증 서식
--     urs      URS 표
--     manual   사람이 넣음
--
-- ## 이 자료가 우리 추정을 실제로 채점했다
--
-- IOQ 표의 34쌍으로 `_regime.infer_regime` 의 방향 예측을 채점했다.
--
--     방향 맞음  12
--     **반대**    7
--     같은 유형이라 판정 불가  15
--
-- 틀린 7개가 전부 한 모양이다 - **복도가 갱의실·전실보다 고압**인데
-- 우리는 복도를 `neutral`, 갱의실을 `protect` 로 봤다. 캐스케이드가 뒤집힌다.
-- 판정 불가 15개도 전부 갱의 사슬이다(로비 < 탈의실 < 갱의실 < 복도).
--
-- **방 유형 4값으로는 캐스케이드를 표현할 수 없다.** 다만 시설 하나로
-- 기본 추정을 바꾸지 않는다([[learn-conventions-not-answers]]).
-- 도면 4곳에서 3곳이 복도 > 갱의실이었지만 시설 평균 비교라 거칠다.
-- **발주처 표가 있으면 추정할 이유가 없다** - 그 경로를 여는 것이 이 마이그레이션이다.

ALTER TABLE pressure_relation
  ADD COLUMN IF NOT EXISTS setpoint_kind TEXT;
ALTER TABLE pressure_relation
  ADD COLUMN IF NOT EXISTS source        TEXT;

UPDATE pressure_relation SET setpoint_kind = 'target'
 WHERE setpoint_kind IS NULL AND setpoint_pa IS NOT NULL;
UPDATE pressure_relation SET source = 'drawing' WHERE source IS NULL;

COMMENT ON COLUMN pressure_relation.setpoint_kind IS
  'target(목표값 - 도면 레이어 `Air Flow 15Pa`. |실측-값| <= 허용오차) | '
  'min(하한 - IOQ `허용기준(Pa)이상`. 실측 >= 값, 넘는 것은 위반이 아니다). '
  'NULL 은 target 과 같게 다룬다. **섞으면 하한을 넘은 구간이 불일치로 찍힌다.**';
COMMENT ON COLUMN pressure_relation.source IS
  'drawing(차압도 화살표) | ioq(IOQ 차압 검증 서식) | urs(URS 표) | manual. '
  '근거가 둘이면 어긋나는 곳이 우리 버그다 - 출처가 없으면 어느 쪽이 틀렸는지 못 가린다.';
