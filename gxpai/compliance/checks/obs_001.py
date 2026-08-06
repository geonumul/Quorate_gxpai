"""OBS-001 - **A/B 등급 구역을 외부에서 관찰할 설비가 없다** (major). 신규 (2026-07-30).

## 조문 - 2023 개정으로 새로 들어온 요구다

    고시 별표1 제4호 **더목**
      "A등급 및 B등급 구역 **외부에서 생산 활동을 관찰할 수 있는 시설**
       (예: 입실 없이 관찰과 감독이 가능하도록 해당 구역 및 공정의 전체를 보여주는
        **창문 또는 원격 카메라**)을 설계하여야 한다.
       이 요건은 새로운 시설을 설계하거나 기존 시설을 정비할 경우 고려되어야 한다."

    PIC/S & EU GMP Annex 1 (2022) 4.17 - 원문이 같다
      "Facilities should be designed to permit observation of production activities
       from outside the Grade A zone and Grade B area (e.g. through the provision of
       windows or remote cameras with a full view of the area and processes to allow
       observation and supervision without entry)."

**도면이 이 조문을 직접 인용한다.** 1089 장비배치평면도(6층·7층) 주기에 전문이 실려 있고
`Remote Camera(CCTV)의 설치 위치는 기본설계에서 결정한다` 는 문장이 붙어 있다.

## 무엇을 세나 - **시설 단위**로 본다

조문이 "**시설**을 설계하여야 한다"라고 말한다. 방마다 창문을 요구하는 것이 아니다.
그리고 우리는 관찰 설비 표기를 **방에 귀속시킬 수 없다**(개구부 방 귀속이 신뢰도
높음 15% 다). 그래서 방별 위반을 내지 않는다.

    A/B 구역이 있는데 관찰 설비 표기가 **하나도 없다**  -> 확인 요청
    A/B 구역 수보다 관찰 설비가 **적다**                -> 확인 요청(수량 부족 후보)
    A/B 구역이 없다                                  -> 대상 아님(0건)

도면에서 찾은 표기(2026-07-30, PDF 602장 전수):

    견시창 45 / CCTV설비 11 / CCTV 5 / CCTV용 1 / viewing 1   = 29개 도면 67건

## 하지 않는 것

- **위반이 아니라 확인 요청(minor)** 이 기본이다. 도면에 안 그려졌을 뿐일 수 있고,
  1089 자신이 "설치 위치는 기본설계에서 결정한다"고 적는다. 개념설계 단계에서
  없는 것이 정상일 수 있다. severity 를 설정으로 올릴 수 있게 둔다.
- **개수 비교를 위반으로 단정하지 않는다.** 창문 하나가 여러 방을 볼 수 있다
  (조문은 "구역 및 공정의 **전체**를 보여주는" 이라 한다). 그래서 수량 부족은
  후보일 뿐이다.
- A/B 판정은 `grade` 에만 의존한다. 등급을 모르는 방은 세지 않는다.
"""
from __future__ import annotations

from ._model import RoomView, load_rooms

# 관찰 설비로 볼 표기. 도면에서 실제로 본 것만 넣었다.
OBS_WORDS = ("견시창", "관찰창", "관찰 창", "CCTV", "Remote Camera",
             "원격카메라", "원격 카메라", "감시카메라", "view window", "viewing")
WATCHED_GRADES = ("A", "B")


def evaluate(rooms: list[RoomView], cfg: dict,
             observation_count: int | None = None) -> list[dict]:
    """A/B 구역 수와 관찰 설비 수를 견준다. **시설 단위 판정**이다.

    `observation_count` 가 None 이면 **관찰 설비 도면을 받지 못했다**는 뜻이다.
    0 과 다르다. 0 은 "찾았는데 없다", None 은 "찾을 자료가 없다".
    None 이면 판정하지 않는다.
    """
    watched = tuple(cfg.get("watched_grades") or WATCHED_GRADES)
    sev = cfg.get("severity", "minor")

    ab = [r for r in rooms if r.grade in watched]
    if not ab:
        return []                       # A/B 구역이 없다 -> 대상 아님
    if observation_count is None:
        return [{
            "severity": "minor",
            "rooms": [],
            "message": ("관찰 설비 판정 불가: A/B 구역이 "
                        f"{len(ab)}개인데 관찰 설비(견시창·CCTV) 자료가 없다"),
            "evidence": {
                "ab_rooms": [r.room_no for r in ab][:20],
                "ab_count": len(ab),
                "근거": "고시 별표1 제4호 더목 / PIC/S·EU GMP Annex 1 (2022) 4.17",
                "판단": "보류. 견시창·CCTV 표기가 있는 도면을 받아야 판정할 수 있다",
            },
        }]

    if observation_count == 0:
        return [{
            "severity": sev,
            "rooms": [],
            "message": (f"A/B 구역 {len(ab)}개가 있는데 외부에서 관찰할 설비"
                        f"(창문 또는 원격 카메라) 표기가 도면에 하나도 없다"),
            "evidence": {
                "ab_rooms": [r.room_no for r in ab][:20],
                "ab_count": len(ab), "observation_count": 0,
                "찾은_표기": list(OBS_WORDS),
                "근거": ("고시 별표1 제4호 더목 - 'A등급 및 B등급 구역 외부에서 생산 "
                       "활동을 관찰할 수 있는 시설(창문 또는 원격 카메라)을 설계하여야 "
                       "한다' / PIC/S·EU GMP Annex 1 (2022) 4.17 동일. "
                       "1089 장비배치평면도 주기가 이 조문을 직접 인용한다"),
                "판단": ("보류. 도면에 안 그려졌을 뿐일 수 있다. 1089 자신이 "
                       "'Remote Camera(CCTV)의 설치 위치는 기본설계에서 결정한다'고 "
                       "적는다 - 개념설계 단계에서 없는 것이 정상일 수 있다"),
            },
        }]

    if observation_count < len(ab):
        return [{
            "severity": "minor",
            "rooms": [],
            "message": (f"관찰 설비 수량 확인 필요: A/B 구역 {len(ab)}개에 "
                        f"관찰 설비 표기가 {observation_count}개다"),
            "evidence": {
                "ab_count": len(ab), "observation_count": observation_count,
                "근거": "고시 별표1 제4호 더목 / Annex 1 4.17",
                "판단": ("보류. **위반이 아니다.** 조문은 '구역 및 공정의 전체를 "
                       "보여주는' 설비를 요구하므로 창문 하나가 여러 방을 볼 수 있다. "
                       "수량 비교만으로는 판정할 수 없다"),
            },
        }]
    return []


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    # 관찰 설비 개수는 아직 적재 경로가 없다. 프로파일이 주면 쓴다.
    #   **없으면 None** 이고, 그러면 '판정 불가'를 낸다. 0 으로 채우지 않는다.
    cnt = cfg.get("observation_count")
    return evaluate(load_rooms(cur, run_id), cfg,
                    None if cnt is None else int(cnt))
