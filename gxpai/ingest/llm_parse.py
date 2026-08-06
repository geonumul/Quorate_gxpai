"""**아무 양식의 질의서**를 방 목록으로. 모듈 ① LLM 파서. 신규 (2026-07-31).

## LLM 은 표 파서를 대체하지 않는다. 표가 못 읽은 것만 맡는다

`questionnaire.py` 는 `공정|실명|청정도` 헤더가 있는 표를 **결정적으로** 읽는다.
그런데 실제 발주처 질의서는 양식이 제각각이다.

    칸 이름이 다르다     `실명` 대신 `실 이름` `Room Name` `구분`
    칸 순서가 다르다     청정도가 맨 앞에 오기도 한다
    표가 아니다         "탈의실과 갱의실은 CNC 로 하고..." 같은 서술
    셀이 병합돼 있다     공정 칸이 여러 줄에 걸친다

여기서 LLM 을 쓴다. 다만 **순서가 중요하다.**

    1. 표 파서를 먼저 돌린다. 읽히면 그것으로 끝 - LLM 을 부르지 않는다
    2. 표가 0건이거나 헤더를 못 찾았을 때만 LLM 에 넘긴다

표가 읽히는데 LLM 을 부르면 비용만 들고 재현성을 잃는다.

## [원칙 충돌] 재현성 vs LLM

가이드라인 A.2-3: **"동일 입력 + 동일 코드 버전 = 동일 출력."**
LLM 은 그 약속을 깬다. 같은 질의서에 다른 답이 나올 수 있다.

세 가지로 막는다.

1. **결과를 캐시한다.** 입력 해시 + 모델 + 프롬프트 판을 키로 삼는다.
   캐시가 있으면 API 를 안 부른다 - 두 번째 실행부터는 결정적이다.
   캐시 파일을 저장소에 넣으면 **팀 전체가 같은 답**을 본다.
2. **스키마를 강제한다**(structured outputs). 모양이 틀린 답이 아예 안 나온다.
3. **출처를 방마다 적는다.** `source='llm'` 인 방은 사람이 검수해야 한다.
   표에서 온 방과 섞이면 무엇을 믿을지 모른다.

## 지어내지 못하게 막는 것

프롬프트가 아니라 **스키마와 후처리**로 막는다. 프롬프트는 부탁이고 스키마는 규칙이다.

- 청정도는 정해진 값이거나 `null` 이다. `"아마 D"` 같은 답이 스키마에서 걸린다
- 질의서에 없는 방을 만들지 않는다. 낸 방마다 **근거 문장**을 같이 받아
  원문에 그 문장이 없으면 버린다(`_verify`)
- 수치(인원·장비·보관량)는 **원문에 숫자가 있을 때만** 채운다

## 하지 않는 것

- **API 키가 없으면 조용히 빈 목록을 돌려주지 않는다.** 그러면 "방이 없는 질의서"로
  읽힌다. 왜 못 했는지 `reason` 에 적는다.
- LLM 답을 표 결과와 **합치지 않는다.** 표가 읽혔으면 표가 이긴다.
- 등급을 못 읽었다고 기본값을 넣지 않는다. `csp.place()` 가 등급 없는 방을
  배치에서 빼고 경고한다 - 그것이 맞다.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from .questionnaire import SpecRoom, parse_remark, parse_text

# 프롬프트를 고치면 이 판을 올린다. **캐시 키에 들어간다** -
#   안 올리면 옛 프롬프트의 답을 새 프롬프트의 답인 척 쓰게 된다.
PROMPT_VERSION = "1"
MODEL = "claude-opus-5"

# 청정도로 받을 값. **스키마가 이것만 허용한다** - 프롬프트로 부탁하지 않는다.
GRADES = ["A", "B", "C", "D", "E", "F", "G", "CNC", "NC", "UC"]

ROOM_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "rooms": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string",
                             "description": "방 이름. 원문 그대로. 정규화 금지"},
                    "process": {"type": "string",
                                "description": "공정 구분. 없으면 빈 문자열"},
                    "grade": {
                        "type": ["string", "null"],
                        "enum": [*GRADES, None],
                        "description": "청정도. **원문에 없으면 반드시 null.** 추측 금지",
                    },
                    "needed": {"type": "boolean",
                               "description": "필요 표시가 있나. 모르면 true"},
                    "remark": {"type": "string",
                               "description": "비고 원문. 없으면 빈 문자열"},
                    "evidence": {
                        "type": "string",
                        "description": "이 방이 나온 **원문 그대로의 한 줄**. "
                                       "지어내면 검증에서 버려진다",
                    },
                },
                "required": ["name", "process", "grade", "needed", "remark",
                             "evidence"],
                "additionalProperties": False,
            },
        },
        "note": {"type": "string", "description": "읽으면서 이상했던 점"},
    },
    "required": ["rooms", "note"],
    "additionalProperties": False,
}

SYSTEM = """\
너는 GMP 시설 설계 질의서에서 **방 목록**만 뽑는다.

지켜야 할 것:
- **원문에 있는 방만** 낸다. 흔히 같이 있는 방이라도 원문에 없으면 내지 않는다.
- **청정도는 원문에 적힌 것만** 낸다. 없으면 null 이다. 방 이름으로 추측하지 않는다.
  `-` 나 빈칸도 null 이다.
- 방 이름을 **바꾸지 않는다.** `탈의실(여)` 를 `탈의실` 로 줄이면 남녀 구분이 사라진다.
- 같은 이름이 여러 번 나오면 **그대로 여러 번** 낸다. 서로 다른 방이다.
- `evidence` 에는 그 방이 나온 **원문 한 줄을 그대로** 옮긴다. 요약하거나 다듬지 않는다.

내지 말아야 할 것:
- 층·면적·치수만 적힌 표
- 장비 목록(방이 아니다)
- 목차, 표지, 개정 이력
"""


@dataclass
class ParseResult:
    rooms: list[SpecRoom] = field(default_factory=list)
    source: str = ""              # table | llm | none
    reason: str = ""              # 왜 이 경로였나 / 왜 못 했나
    dropped: list[str] = field(default_factory=list)   # 근거가 없어 버린 방
    note: str = ""                # LLM 이 남긴 관찰
    cached: bool = False


def _key(text: str) -> str:
    h = hashlib.sha256()
    h.update(text.encode("utf-8"))
    h.update(f"|{MODEL}|{PROMPT_VERSION}".encode())
    return h.hexdigest()[:32]


def _cache_path(root: str | Path, text: str) -> Path:
    return Path(root) / f"{_key(text)}.json"


def _norm(s: str) -> str:
    """비교용. 공백과 표 구분자만 지운다 - **글자는 건드리지 않는다.**"""
    return "".join(ch for ch in (s or "") if not ch.isspace() and ch != "|")


def _verify(rooms: list[dict], text: str) -> tuple[list[dict], list[str]]:
    """근거 문장이 **원문에 실제로 있는** 방만 남긴다.

    LLM 이 그럴듯한 방을 지어내는 것을 프롬프트로 막을 수는 없다. 근거를 받아
    대조하면 막을 수 있다 - 지어낸 방은 지어낸 근거를 달고 오기 때문이다.
    """
    hay = _norm(text)
    keep, dropped = [], []
    for r in rooms:
        ev = _norm(r.get("evidence", ""))
        nm = _norm(r.get("name", ""))
        # 근거가 원문에 있고, 방 이름도 원문에 있어야 한다
        if ev and ev in hay and nm and nm in hay:
            keep.append(r)
        else:
            dropped.append(r.get("name", "(이름 없음)"))
    return keep, dropped


def _to_specrooms(rooms: list[dict]) -> list[SpecRoom]:
    out = []
    for r in rooms:
        g = r.get("grade")
        remark = r.get("remark") or ""
        out.append(SpecRoom(
            name=r.get("name", ""),
            process=r.get("process") or "",
            grade=g if g in GRADES else None,
            needed=bool(r.get("needed", True)),
            remark=remark,
            attrs=parse_remark(remark),
        ))
    return out


def parse(text: str, *, cache_dir: str | Path | None = None,
          allow_llm: bool = True, client=None) -> ParseResult:
    """질의서 텍스트 -> 방 목록. **표를 먼저 보고, 못 읽었을 때만 LLM.**"""
    rooms = parse_text(text)
    if rooms:
        return ParseResult(rooms=rooms, source="table",
                           reason=f"표에서 {len(rooms)}실을 읽었다. "
                                  "**LLM 을 부르지 않았다** - 표가 결정적이고 싸다")

    if not allow_llm:
        return ParseResult(source="none",
                           reason="표를 못 읽었고 LLM 이 꺼져 있다")

    cache_dir = cache_dir or os.environ.get(
        "GXPAI_LLM_CACHE", "artifacts/_llm_cache")
    cp = _cache_path(cache_dir, text)
    if cp.exists():
        data = json.loads(cp.read_text(encoding="utf-8"))
        keep, dropped = _verify(data.get("rooms", []), text)
        return ParseResult(rooms=_to_specrooms(keep), source="llm",
                           reason=f"캐시에서 읽었다({cp.name}). "
                                  "**같은 입력에 같은 답이 나온다**",
                           dropped=dropped, note=data.get("note", ""),
                           cached=True)

    try:
        data = _ask(text, client)
    except Exception as e:                      # noqa: BLE001
        # **조용히 빈 목록을 주지 않는다.** 그러면 '방이 없는 질의서'로 읽힌다
        return ParseResult(source="none",
                           reason=f"표를 못 읽었고 LLM 호출도 실패했다: "
                                  f"{type(e).__name__}: {e}")

    cp.parent.mkdir(parents=True, exist_ok=True)
    cp.write_text(json.dumps(data, ensure_ascii=False, indent=1),
                  encoding="utf-8")
    keep, dropped = _verify(data.get("rooms", []), text)
    return ParseResult(
        rooms=_to_specrooms(keep), source="llm",
        reason=(f"표를 못 읽어 LLM 으로 {len(keep)}실을 읽었다. "
                f"**사람이 검수해야 한다.** 캐시에 남겼다({cp.name}) - "
                "다음부터는 같은 답이 나온다"),
        dropped=dropped, note=data.get("note", ""))


def _ask(text: str, client=None) -> dict:
    """Claude 에 묻는다. **스키마로 모양을 강제한다.**

    `client` 를 주면 SDK 를 import 하지 않는다. 처음엔 무조건 import 했더니
    **클라이언트를 주입한 시험까지 `anthropic` 설치를 요구**했다 - 주입의 뜻이
    없어진다. SDK 는 진짜로 부를 때만 필요하다.
    """
    if client is None:
        import anthropic

        client = anthropic.Anthropic()
    c = client
    resp = c.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        output_config={"format": {"type": "json_schema",
                                  "schema": ROOM_SCHEMA}},
        messages=[{"role": "user",
                   "content": f"다음 질의서에서 방 목록을 뽑아라.\n\n{text}"}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("모델이 응답을 거절했다")
    body = next(b.text for b in resp.content if b.type == "text")
    return json.loads(body)
