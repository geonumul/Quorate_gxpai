"""질의서 파서 시험 - 모듈 1 첫 조각.

시험 데이터는 **합성**이다. 실제 질의서는 고객 자료라 커밋하지 않는다
(가이드라인 A.2-6). 대신 **실제 질의서에서 확인한 표 구조를 그대로 흉내낸다.**

실제 질의서(지엘라파, 2025-08-11)로 돌린 결과는 이렇다. 회귀 기준으로 적어 둔다.
    방 60 / 필요 60 / 등급있음 58
    정제공정 45 / 포장(정제 및 캡슐) 11 / 캡슐공정 4
    등급 D 42 / CNC 16 / 없음 2
"""
from __future__ import annotations

from gxpai.ingest.questionnaire import parse_remark, parse_text, to_planspec

# 실제 질의서의 표 구조를 그대로 흉내낸 합성 입력.
#   제목이 앞에 몰려 있고 표가 뒤에 오는 것,
#   표 3 이 병합 소제목 다음에 헤더가 오는 것까지 같게 만들었다.
SAMPLE = """	목  차
2.1	제조공정별 Room List (가공정)	4
2.2	제조공정별 Room List (나공정)	8
제조공정별 Room List (가공정)
제조공정별 Room List (나공정)
[표 1]
프로젝트 명 |  |  |  |
[표 2]
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 탈의 | 가탈의실 | ● | ● | CNC | 남,여 통합 Cabinet 수량:4ea
 | 칭량 | 가칭량실 | ● | ● | D | 칭량부스 수량:1ea
 | 칭량 | 가보관실 | ● | ● | D | 보관량:6개(110x110)
 | 샤워 | 가샤워실 | ● | ● | - | 인원수:5개
 | 미정 | 가예비실 |  |  | D |
[표 3]
포장구역 | 포장구역 | 포장구역 | 포장구역 | 포장구역 | 포장구역 | 포장구역
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 탈의 | 포장탈의실 | ● | ● | CNC | 인원수:20명
 | 2차포장 | 종합포장실 | ● | ● | CNC | 카톤포장기 장비수량: 1EA
[표 4]
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 충전 | 나충전실 1 | ● | ● | D | 충전기 장비수량:각 1EA
"""


def test_방을_표에서_뽑는다():
    rooms = parse_text(SAMPLE)
    assert [r.name for r in rooms] == [
        "가탈의실", "가칭량실", "가보관실", "가샤워실", "가예비실",
        "포장탈의실", "종합포장실", "나충전실 1",
    ]


def test_구역이_표_순서대로_붙는다():
    """제목은 앞에 몰려 있고 표는 뒤에 온다. 최근 제목을 쓰면 전부 마지막 제목이 된다."""
    rooms = parse_text(SAMPLE)
    got = {r.name: r.section for r in rooms}
    assert got["가칭량실"] == "가공정"
    assert got["나충전실 1"] == "나공정"


def test_병합_소제목이_순번_제목을_이긴다():
    """표 3 은 `[표 3]` -> 병합 소제목 -> 헤더 순서다.

    소제목을 못 쓰면 포장 방들이 다음 순번 제목(`나공정`)으로 들어간다.
    실제 질의서에서 **포장 11실이 캡슐공정으로 들어갔던** 버그다.
    그리고 소제목을 쓴 표는 순번 제목을 **소비하지 않아야** 다음 표가 제자리를 찾는다.
    """
    rooms = parse_text(SAMPLE)
    got = {r.name: r.section for r in rooms}
    assert got["포장탈의실"] == "포장구역"
    assert got["종합포장실"] == "포장구역"
    assert got["나충전실 1"] == "나공정"     # 순번 제목이 밀리지 않았다


def test_청정도가_대시면_등급을_만들지_않는다():
    """샤워실이 `-` 로 되어 있다. CNC 로 채우면 없는 정보를 만든다."""
    rooms = {r.name: r for r in parse_text(SAMPLE)}
    assert rooms["가샤워실"].grade is None
    assert rooms["가칭량실"].grade == "D"


def test_필요가_안_찍힌_행도_버리지_않는다():
    """발주처가 나중에 켤 수 있다. 지운 행은 되살릴 수 없다."""
    rooms = {r.name: r for r in parse_text(SAMPLE)}
    assert rooms["가예비실"].needed is False
    assert rooms["가예비실"].confirmed is False
    assert rooms["가칭량실"].needed is True


def test_같은_이름이_여러_번_나와도_합치지_않는다():
    """질의서에 `탈의실(여)` 가 탈의 공정과 샤워 공정에 각각 있다. 서로 다른 방이다."""
    text = SAMPLE.replace("포장탈의실", "가탈의실")
    rooms = parse_text(text)
    same = [r for r in rooms if r.name == "가탈의실"]
    assert len(same) == 2
    assert {r.section for r in same} == {"가공정", "포장구역"}


# ───────────────────────────── 비고 파싱
def test_비고에서_인원수를_뽑는다():
    assert parse_remark("인원수:20명")["capacity_persons"] == 20
    assert parse_remark("인원수 : 5개 (남.여 각각)")["capacity_persons"] == 5


def test_비고에서_장비수량과_보관량을_뽑는다():
    assert parse_remark("카톤포장기 장비수량: 1EA")["equipment_count"] == 1
    a = parse_remark("보관량:6개(110x110)")
    assert a["storage_count"] == 6
    assert a["unit_size_mm"] == "110x110"


def test_같은_숫자를_두_칸에_넣지_않는다():
    """`Cabinet 수량:4ea` 는 cabinet_count 다. item_count 로도 넣으면
    나중에 어느 쪽을 믿을지 모른다."""
    a = parse_remark("남,여 통합 Cabinet 수량:4ea")
    assert a["cabinet_count"] == 4
    assert "item_count" not in a
    assert a["unisex"] is True


def test_비고가_비면_아무것도_넣지_않는다():
    """0 으로 채우면 '0명'과 '모른다'가 구분되지 않는다."""
    assert parse_remark("") == {}
    assert parse_remark("-") == {}


def test_planspec_은_필요하지_않은_방도_담는다():
    spec = to_planspec(parse_text(SAMPLE), project="테스트")
    assert spec["room_count"] == 8
    assert spec["needed_count"] == 7          # 가예비실 제외
    assert spec["graded_count"] == 7          # 가샤워실 제외
    assert spec["project"] == "테스트"
    assert spec["source"] == "questionnaire"
    names = [r["name"] for r in spec["rooms"]]
    assert "가예비실" in names
