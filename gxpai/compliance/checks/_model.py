# -*- coding: utf-8 -*-
"""검사(check) 입력용 순수 데이터 모델.

설계 의도: 규칙 판정 로직을 DB 커서에서 떼어내 '방 데이터만 받아 위반을 돌려주는'
순수 함수로 만든다. 그래야
  1) 합성 데이터로 DB 없이 빠르게 회귀 시험(T2.3.3),
  2) Stage 3 생성에서 '만든 배치가 규칙을 지키는지' 자기검증에 같은 함수를 재사용,
  3) 실제 도면 검사 결과는 그대로(변경 후에도 기준값 3/17 불변)
할 수 있다.

각 check 모듈은 두 층으로 나뉜다.
  - evaluate(...) : 순수 함수. RoomView 등 평범한 객체만 받는다(DB, psycopg 의존 없음).
  - run(cur, ...) : 얇은 DB 어댑터. 행을 읽어 evaluate 에 넘긴다.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RoomView:
    """한 방(번호 기준 병합 엔티티)의 검사에 필요한 최소 뷰.

    모든 필드 선택적: 평면도에만 있는 방은 pressure_name 이 None,
    차압도에만 있는 방은 plan_x/plan_y 가 None 이다(LBL-002 판정 근거).
    grade(청정등급)는 Grade 도면 수령 전까지 None → grade 의존 규칙은 자연히 0건.
    """
    room_no: str | None = None
    name: str | None = None
    pressure_name: str | None = None
    floor: str | None = None
    grade: str | None = None
    plan_x: float | None = None
    plan_y: float | None = None
    # 차압도에서의 좌표. **'차압도에 존재하는가'는 이름이 아니라 좌표로 판단한다.**
    #   예전엔 pressure_name 유무로 판단했다가, 차압도에 방번호만 있고 이름이 없는 도면
    #   (참고도면)에서 51개 방을 전부 '차압도에 없음'으로 찍었다 - 거짓 위반.
    pres_x: float | None = None
    # 아래 3개는 migration 007. 압력 규칙 재설계(PRES-001/002/003)에 필요하다.
    #   pressure_pa   : 도면에 표기된 절대 정압(Pa). 없으면 None → 수치 규칙은 조용히 건너뜀
    #   regime        : protect | contain | hazard | neutral (압력 방향 유형)
    #   regime_source : inferred | profile | drawing | manual (감사 추적)
    # regime 이 None 이면 검사 쪽에서 방 이름으로 **추정**한다(_regime.infer_regime).
    pressure_pa: float | None = None
    regime: str | None = None
    regime_source: str | None = None
    # migration 011. 이 방에 붙은 **인터락(연동장치)** 개수 (별표1 4-파)
    #   None = 인터락 도면이 없는 시설 → 판정 불가. "인터락이 없다"와 혼동하면 안 된다.
    interlock_count: int | None = None
    # 급기 풍량(CMH). migration 012. **방 경계 안**에 들어가는 급기구만 합산한 값이다.
    airflow_cmh: float | None = None
    area_m2: float | None = None
    # 등급이 **어디서 왔나** (migration 013): drawing / zone / product_default
    #   `product_default` 는 **추정**이다(제형에서 온 기본값). 도면에 적힌 등급과 **같이 취급하면 안 된다.**
    #   규칙이 근거(evidence)에 이 값을 실어 보내야 검수자가 구분할 수 있다.
    grade_source: str | None = None
    # 천장고(m). **도면이 방 이름 옆에 적어 뒀다**: '(N)타정4실 (4.5m)'
    #   HVAC-001 이 "천장고가 없어서 판정 불가"라고 발주처에 요청까지 올렸는데,
    #   도면이 이미 갖고 있었다. 우리가 임시 레이어(TMP_TXT)를 읽느라 못 봤을 뿐이다.
    ceiling_height_m: float | None = None
    # migration 016. 주기 패널 156장 전수 정독으로 **축이 여럿임을 알았다**
    #   (docs/24_주기패널_설계기준_2026-07-30.md).
    #
    #   importance_level  중요도 LEVEL 1~5 - **제품 품질** 위험 (1116·1010 중요도 구분도)
    #   contaminant_level 오염도 LEVEL 1~5 - **독성 노출** 위험 (1073 오염도 구분도)
    #     ↑ 라벨이 똑같이 `LEVEL 1~5` 다. **한 칸에 담으면 조용히 섞인다.**
    #       폐기물 처리구역은 중요도로는 낮고 오염도로는 3 이다.
    #   biosafety_level   BL1/BL2/BL3 (1068·1089 제조공정구역 표시도)
    #   slab_height_m     슬라브고 - 천장고와 **쌍으로** 적힌다(`3M/7M`). 1010 은 8조합
    #   room_height_m     실고(Room Height) - 1068·1089. 숫자 없는 방이 정상으로 있다
    #   fumigation        vhp | vhp_option - 훈증 여부가 **클린판넬 규격**을 바꾼다
    #
    #   전부 None 이면 "없다"가 아니라 **"모른다"**다. 규칙이 판정하지 않는다.
    importance_level: int | None = None
    contaminant_level: int | None = None
    biosafety_level: str | None = None
    slab_height_m: float | None = None
    room_height_m: float | None = None
    fumigation: str | None = None
    # migration 020. **발주처 IOQ 검증 서식이 준 값들이다.**
    #   volume_m3          방 체적. 우리가 `면적 x 천장고` 로 낸 값과 다르다.
    #                      발주처 값이 있으면 그것이 이긴다
    #   design_airflow_cmh 발주처 설계 풍량. `airflow_cmh`(우리가 도면 급기구를
    #                      방 경계로 묶어 합한 값)와 **따로 둔다.**
    #                      둘이 어긋나는 것이 곧 발견이다 - 섞으면 신호가 사라진다
    #   required_ach       **방별** 요구 환기횟수. 등급별이 아니다.
    #                      같은 등급 안에서 갱의실 20, 갱의실-2 가 30 이었다.
    #                      등급 기준으로만 판정하면 거짓 위반이 난다
    volume_m3: float | None = None
    design_airflow_cmh: float | None = None
    required_ach: float | None = None
    airflow_source: str | None = None
    # migration 022. IOQ 방별 서식이 준 기준값.
    #   recovery_limit_min  청정도 회복시간 허용기준(분). **REC-001 이 환기횟수와 대 본다**
    #                       ln(100)/ACH x 60 이 이 값을 넘으면 못 맞춘다.
    #                       **환기횟수에서 유도해 채우면 안 된다** - 자기가 만든 값을
    #                       검사하게 되고 반드시 통과한다
    #   lux_min             조도 하한(Lux). K사 전 방 500 이상
    #   noise_max_db        소음 상한(dB). K사 전 방 70 이하
    #   뒤 둘은 **규칙이 아직 없다.** 우리 도면에 조명 배치도 소음원도 없다
    recovery_limit_min: float | None = None
    lux_min: float | None = None
    noise_max_db: float | None = None


@dataclass(frozen=True)
class OpeningView:
    """벽을 뚫는 것 하나. migration 017.

    **문만 있는 게 아니다.** 도면 범례를 전수로 읽고 나서야 알았다.

        door             일반 문 (Airtight Door, Roll up door, SPEED DOOR, 자동문 …)
        pass_box         P/B - 인터락 필수, HEPA, 환기횟수 보증, 등급 상속
        pass_through     P/T - 패스박스와 같은 요구
        mouse_hole       컨베이어 구멍. **문이 아니다.** 차압만 걸린다
        equipment_panel  장비반입용 판넬 = Removable Wall Panel
        window           Emergency Window, 관찰 창문

    `has_interlock=None` 은 **'없다'가 아니라 '인터락 도면이 없다'** 다.
    규칙이 이 둘을 섞으면 진짜 위반을 놓치거나 없는 위반을 만든다.
    """
    kind: str
    room_a_no: str | None = None
    room_b_no: str | None = None
    raw_label: str | None = None
    width_mm: float | None = None
    height_mm: float | None = None
    has_interlock: bool | None = None
    alarm_kind: str | None = None
    has_hepa: bool | None = None
    delta_pa: float | None = None
    grade: str | None = None
    layer: str | None = None
    # migration 023. **NULL 은 '없다'가 아니라 '모른다'다.**
    #   has_sight_glass  관찰창(시창). F&DS 5.1 이 "Clean Room Door 에는 설치,
    #                    **탈의실과 갱의실은 제외**" 라고 적었다.
    #                    창호산출서도 `PD01`(시창O) / `PD01A`(시창X) 로 코드를 가른다
    #   auto_close       자동닫힘. F&DS 요구지만 도면에 정보가 없어 규칙은 없다
    has_sight_glass: bool | None = None
    auto_close: bool | None = None


@dataclass(frozen=True)
class PressureRel:
    """차압 관계 한 건: high 쪽이 low 쪽보다 고압이라는 방향.

    approx=True 는 화살표 기하만 있고 두 방 귀속이 확정되지 않은 원시 상태.
    room_high_no / room_low_no 가 채워져야(=방 귀속 확정) 규칙이 판정한다.

    아래 3개는 migration 008.
      head_deg    : 화살촉의 **세계 각도**(블록 기하에서 잰 값. 회전각 가정이 아니다).
                    None = 화살촉을 못 읽음 → 추측하지 않고 규칙이 건너뛴다.
      layer       : 화살표가 놓인 레이어. 이름이 곧 차압 설정값이다.
                    'Air Flow 10Pa' / 'Air Flow 15Pa' / 'Air Flow no차압'
      setpoint_pa : 레이어에서 읽은 목표 차압. None + layer 에 'no차압' →
                    **차압 기준이 없는 구간**(도면 범례 3번). 기준을 들이대면 거짓 위반이다.
    """
    room_high_no: str | None = None
    room_low_no: str | None = None
    approx: bool = False
    head_deg: float | None = None
    layer: str | None = None
    setpoint_pa: float | None = None
    # migration 010. 이 구간에 **차압계가 설치돼 있는가** (별표1 4-너)
    #   None = 차압계 도면이 없는 시설 → 판정 불가. "차압계가 없다"와 혼동하면 안 된다.
    has_gauge: bool | None = None
    gauge_kind: str | None = None
    # migration 021. **설정값이 목표인지 하한인지.**
    #   target  도면 레이어 `Air Flow 15Pa`. 목표값이라 |실측 - 값| <= 허용오차
    #   min     IOQ `허용기준(Pa)이상`. 하한이라 실측 >= 값. **넘는 것은 위반이 아니다**
    #   None 은 target 과 같게 다룬다(예전 동작 보존).
    #   섞어 두면 `6Pa 이상` 구간이 20Pa 일 때 불일치로 찍힌다 - 거짓 위반이다.
    setpoint_kind: str | None = None
    source: str | None = None


@dataclass(frozen=True)
class AdjPair:
    """인접한 두 방(번호).

    via_door: **문으로 이어졌는가**(동선). migration 009.
        True  = 문이 있다 → 사람이 오간다. ADJ-001(등급 급변)이 판정한다
        False = 벽만 맞댔다 → 오갈 수 없다. 동선 위반이 아니다
        None  = 문 데이터가 없는 도면 → 판정 불가. 벽 인접으로 폴백하되 근거에 남긴다
    """
    a: str
    b: str
    via_door: bool | None = None


def load_rooms(cur, run_id: str) -> list[RoomView]:
    """room 테이블에서 한 run 의 방들을 RoomView 로 적재."""
    cur.execute(
        """SELECT room_no, name, pressure_name, floor, grade, plan_x, plan_y,
                  pressure_pa, regime, regime_source, interlock_count, pres_x,
                  airflow_cmh, area_m2, grade_source, ceiling_height_m,
                  importance_level, contaminant_level, biosafety_level,
                  slab_height_m, room_height_m, fumigation,
                  volume_m3, design_airflow_cmh, required_ach, airflow_source,
                  recovery_limit_min, lux_min, noise_max_db
             FROM room WHERE run_id=%s""",
        (run_id,),
    )
    return [
        RoomView(room_no=r[0], name=r[1], pressure_name=r[2], floor=r[3],
                 grade=(r[4].strip().upper() if isinstance(r[4], str) else r[4]),
                 plan_x=r[5], plan_y=r[6],
                 pressure_pa=r[7], regime=r[8], regime_source=r[9],
                 interlock_count=r[10], pres_x=r[11],
                 airflow_cmh=r[12], area_m2=r[13],
                 # 등급 문자열 정규화 - `(D)` 대신 ` d` 나 `D ` 가 오면 rank 사전에 없어
                 #   등급 규칙 6개가 **전부 조용히 0건**을 냈다. 한 곳에서 정규화한다.
                 grade_source=r[14], ceiling_height_m=r[15],
                 importance_level=r[16], contaminant_level=r[17],
                 biosafety_level=r[18], slab_height_m=r[19],
                 room_height_m=r[20], fumigation=r[21],
                 volume_m3=r[22], design_airflow_cmh=r[23],
                 required_ach=r[24], airflow_source=r[25],
                 recovery_limit_min=r[26], lux_min=r[27], noise_max_db=r[28])
        for r in cur.fetchall()
    ]


def load_pressure_rels(cur, run_id: str) -> list[PressureRel]:
    """pressure_relation(방 id) → 방번호로 변환해 적재.

    room_high/room_low 가 NULL 이면(현재 원시 상태) 방번호도 None → 규칙이 건너뛴다.
    """
    cur.execute(
        """SELECT rh.room_no, rl.room_no, pr.approx,
                  pr.head_deg, pr.layer, pr.setpoint_pa,
                  pr.has_gauge, pr.gauge_kind, pr.setpoint_kind, pr.source
             FROM pressure_relation pr
             LEFT JOIN room rh ON rh.id = pr.room_high
             LEFT JOIN room rl ON rl.id = pr.room_low
            WHERE pr.run_id=%s""",
        (run_id,),
    )
    return [PressureRel(room_high_no=r[0], room_low_no=r[1], approx=bool(r[2]),
                        head_deg=r[3], layer=r[4], setpoint_pa=r[5],
                        has_gauge=r[6], gauge_kind=r[7],
                        setpoint_kind=r[8], source=r[9])
            for r in cur.fetchall()]


def load_adjacency(cur, run_id: str) -> list[AdjPair]:
    """room_adjacency(방 id 쌍) → 방번호 쌍으로 변환해 적재."""
    cur.execute(
        """SELECT ra.room_no, rb.room_no, adj.via_door
             FROM room_adjacency adj
             JOIN room ra ON ra.id = adj.room_a
             JOIN room rb ON rb.id = adj.room_b
            WHERE adj.run_id=%s""",
        (run_id,),
    )
    return [AdjPair(a=r[0], b=r[1], via_door=r[2]) for r in cur.fetchall()
            if r[0] is not None and r[1] is not None]


def load_openings(cur, run_id: str) -> list[OpeningView]:
    """opening(migration 017) 을 방번호 기준 뷰로 적재.

    **표가 비어 있는 것이 정상이다.** 추출기가 아직 없다. 규칙은 빈 목록을 받으면
    판정하지 않는다 - '위반 없음'이 아니라 '판정 불가'다. 그 구분은 규칙이 지킨다.
    """
    cur.execute(
        """SELECT o.kind, ra.room_no, rb.room_no, o.raw_label,
                  o.width_mm, o.height_mm, o.has_interlock, o.alarm_kind,
                  o.has_hepa, o.delta_pa, o.grade, o.layer,
                  o.has_sight_glass, o.auto_close
             FROM opening o
             LEFT JOIN room ra ON ra.id = o.room_a
             LEFT JOIN room rb ON rb.id = o.room_b
            WHERE o.run_id=%s""",
        (run_id,),
    )
    return [OpeningView(kind=r[0], room_a_no=r[1], room_b_no=r[2],
                        raw_label=r[3], width_mm=r[4], height_mm=r[5],
                        has_interlock=r[6], alarm_kind=r[7], has_hepa=r[8],
                        delta_pa=r[9],
                        grade=(r[10].strip().upper()
                               if isinstance(r[10], str) else r[10]),
                        layer=r[11],
                        has_sight_glass=r[12], auto_close=r[13])
            for r in cur.fetchall()]
