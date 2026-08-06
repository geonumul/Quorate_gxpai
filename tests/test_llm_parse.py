"""LLM 질의서 파서 시험.

**이 시험은 API 키 없이 돈다.** 가짜 클라이언트를 넣어 호출 경로만 확인한다 -
진짜 모델을 부르면 시험이 비결정적이 되고 돈이 든다.

지키는 것은 정확도가 아니라 **규율**이다.
    표가 읽히면 LLM 을 안 부른다
    같은 입력에 같은 답이 나온다(캐시)
    근거 없는 방은 버린다
    실패를 빈 목록으로 위장하지 않는다
"""
from __future__ import annotations

import json

from gxpai.ingest.llm_parse import GRADES, ROOM_SCHEMA, parse

TABLE = """제조공정별 Room List
[표 2]
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 타정 | 가타정실 | ● | ● | D | 타정기 장비수량:2EA
 | 사무 | 가사무실 | ● | ● | NC |
"""

# 표 헤더가 없다 - 표 파서가 못 읽는다
PROSE = """건축 개요서

3층은 내용고형제 작업소로 계획한다.
칭량실은 Grade D 로 하고 칭량부스를 1대 놓는다.
탈의실은 CNC 이며 인원수 8명 기준이다.
휴게실은 청정등급을 두지 않는다.
"""


class FakeClient:
    """`messages.create` 만 흉내 낸다. 호출 횟수를 센다."""

    def __init__(self, payload):
        self.payload = payload
        self.calls = 0
        outer = self

        class _Messages:
            def create(self, **kw):
                outer.calls += 1
                outer.last_kwargs = kw
                return _Resp(json.dumps(outer.payload, ensure_ascii=False))

        self.messages = _Messages()


class _Block:
    type = "text"

    def __init__(self, text):
        self.text = text


class _Resp:
    stop_reason = "end_turn"

    def __init__(self, text):
        self.content = [_Block(text)]


def _payload(rooms, note=""):
    return {"rooms": rooms, "note": note}


# ───────────────────────────── 표가 이긴다
def test_표가_읽히면_LLM_을_안_부른다(tmp_path):
    """**표가 결정적이고 싸다.** 부르면 비용만 들고 재현성을 잃는다."""
    fake = FakeClient(_payload([]))
    r = parse(TABLE, cache_dir=tmp_path, client=fake)
    assert r.source == "table"
    assert fake.calls == 0
    assert len(r.rooms) == 2
    assert "LLM 을 부르지 않았다" in r.reason


def test_표를_못_읽으면_LLM_으로_간다(tmp_path):
    fake = FakeClient(_payload([{
        "name": "칭량실", "process": "칭량", "grade": "D", "needed": True,
        "remark": "칭량부스를 1대", "evidence": "칭량실은 Grade D 로 하고 칭량부스를 1대 놓는다.",
    }]))
    r = parse(PROSE, cache_dir=tmp_path, client=fake)
    assert r.source == "llm"
    assert fake.calls == 1
    assert [x.name for x in r.rooms] == ["칭량실"]


# ───────────────────────────── 재현성
def test_두_번째부터는_캐시라_같은_답이_나온다(tmp_path):
    """**재현성이 이 저장소의 절대 원칙이다.** LLM 은 그 약속을 깬다."""
    payload = _payload([{
        "name": "탈의실", "process": "탈의", "grade": "CNC", "needed": True,
        "remark": "인원수 8명", "evidence": "탈의실은 CNC 이며 인원수 8명 기준이다.",
    }])
    fake = FakeClient(payload)
    first = parse(PROSE, cache_dir=tmp_path, client=fake)
    assert fake.calls == 1 and not first.cached

    # 두 번째 호출은 캐시에서 - 모델을 안 부른다
    fake2 = FakeClient(_payload([]))       # 다른 답을 주는 모델
    second = parse(PROSE, cache_dir=tmp_path, client=fake2)
    assert fake2.calls == 0
    assert second.cached
    assert [x.name for x in second.rooms] == [x.name for x in first.rooms]


def test_프롬프트를_고치면_캐시가_갈린다(tmp_path):
    """안 갈리면 옛 프롬프트의 답을 새 프롬프트의 답인 척 쓰게 된다."""
    from gxpai.ingest import llm_parse

    fake = FakeClient(_payload([]))
    parse(PROSE, cache_dir=tmp_path, client=fake)
    before = {p.name for p in tmp_path.iterdir()}

    old = llm_parse.PROMPT_VERSION
    try:
        llm_parse.PROMPT_VERSION = old + "-x"
        parse(PROSE, cache_dir=tmp_path, client=FakeClient(_payload([])))
    finally:
        llm_parse.PROMPT_VERSION = old
    after = {p.name for p in tmp_path.iterdir()}
    assert len(after) == len(before) + 1


# ───────────────────────────── 지어내지 못하게
def test_근거가_원문에_없으면_버린다(tmp_path):
    """**지어낸 방은 지어낸 근거를 달고 온다.** 대조하면 걸린다."""
    fake = FakeClient(_payload([
        {"name": "칭량실", "process": "칭량", "grade": "D", "needed": True,
         "remark": "", "evidence": "칭량실은 Grade D 로 하고 칭량부스를 1대 놓는다."},
        {"name": "무균충전실", "process": "충전", "grade": "B", "needed": True,
         "remark": "", "evidence": "무균충전실은 Grade B 로 계획한다."},   # 원문에 없다
    ]))
    r = parse(PROSE, cache_dir=tmp_path, client=fake)
    assert [x.name for x in r.rooms] == ["칭량실"]
    assert r.dropped == ["무균충전실"]


def test_방_이름도_원문에_있어야_한다(tmp_path):
    """근거만 베끼고 이름을 지어내는 경우를 막는다."""
    fake = FakeClient(_payload([{
        "name": "정제수제조실", "process": "", "grade": None, "needed": True,
        "remark": "", "evidence": "3층은 내용고형제 작업소로 계획한다.",
    }]))
    r = parse(PROSE, cache_dir=tmp_path, client=fake)
    assert r.rooms == []
    assert r.dropped == ["정제수제조실"]


def test_모르는_등급은_비운다(tmp_path):
    """**스키마가 허용값만 받는다.** 그래도 이상한 값이 오면 여기서 막는다."""
    fake = FakeClient(_payload([{
        "name": "휴게실", "process": "부대", "grade": "아마도D", "needed": True,
        "remark": "", "evidence": "휴게실은 청정등급을 두지 않는다.",
    }]))
    r = parse(PROSE, cache_dir=tmp_path, client=fake)
    assert r.rooms[0].grade is None


def test_스키마가_등급을_열거값으로_묶는다():
    """프롬프트는 부탁이고 스키마는 규칙이다."""
    g = ROOM_SCHEMA["properties"]["rooms"]["items"]["properties"]["grade"]
    assert None in g["enum"]
    assert set(GRADES) <= set(g["enum"])
    items = ROOM_SCHEMA["properties"]["rooms"]["items"]
    assert items["additionalProperties"] is False
    assert "evidence" in items["required"]


# ───────────────────────────── 실패를 숨기지 않는다
def test_LLM_이_터지면_이유를_적는다(tmp_path):
    """**빈 목록을 주면 '방이 없는 질의서'로 읽힌다.**"""
    class Boom:
        class messages:
            @staticmethod
            def create(**kw):
                raise RuntimeError("키 없음")

    r = parse(PROSE, cache_dir=tmp_path, client=Boom())
    assert r.source == "none"
    assert r.rooms == []
    assert "실패" in r.reason and "키 없음" in r.reason


def test_LLM_을_끌_수_있다(tmp_path):
    r = parse(PROSE, cache_dir=tmp_path, allow_llm=False)
    assert r.source == "none"
    assert "LLM 이 꺼져 있다" in r.reason


def test_LLM_결과는_검수_대상임을_밝힌다(tmp_path):
    fake = FakeClient(_payload([{
        "name": "칭량실", "process": "칭량", "grade": "D", "needed": True,
        "remark": "", "evidence": "칭량실은 Grade D 로 하고 칭량부스를 1대 놓는다.",
    }]))
    r = parse(PROSE, cache_dir=tmp_path, client=fake)
    assert "사람이 검수해야 한다" in r.reason


# ───────────────────────────── 호출 모양
def test_스키마와_모델을_제대로_넘긴다(tmp_path):
    fake = FakeClient(_payload([]))
    parse(PROSE, cache_dir=tmp_path, client=fake)
    kw = fake.last_kwargs
    assert kw["model"] == "claude-opus-5"
    assert kw["output_config"]["format"]["schema"] is ROOM_SCHEMA
    assert "원문에 있는 방만" in kw["system"]


def test_비고에서_수치를_그대로_뽑는다(tmp_path):
    """표 경로와 같은 함수를 쓴다 - 두 경로가 다르게 읽으면 안 된다."""
    fake = FakeClient(_payload([{
        "name": "탈의실", "process": "탈의", "grade": "CNC", "needed": True,
        "remark": "인원수:8명", "evidence": "탈의실은 CNC 이며 인원수 8명 기준이다.",
    }]))
    r = parse(PROSE, cache_dir=tmp_path, client=fake)
    assert r.rooms[0].attrs.get("capacity_persons") == 8
