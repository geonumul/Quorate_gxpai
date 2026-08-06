"""**발주처 자료에서 방별 면적·천장고·체적을 읽는다.** 신규 (2026-08-01).

## 왜 필요했나

배치기(`generate/csp.py`)가 면적을 **인원수·장비수량·보관량으로 추정**한다.
그런데 우리가 이미 받아 둔 자료에 **잰 값**이 있었다.

    부하계산서_ROOM부하.csv    방 37개  면적 36  천정고 36  체적 36
    IOQ_방별등급_정답지.csv     방 17개  면적 17  천정고  -  체적 17

부하계산서는 `체적 = 면적 x 천정고` 가 정확히 맞는다(검산 어긋남 0건).
천정고는 2.7 / 3.0 / 3.5 / 4.0 / 5.0 / 12.4 여섯 가지다.

## 이 모듈이 하지 않는 것

- **CSV 를 저장소에 복사하지 않는다.** 경로로만 받는다. 발주처 자료는
  저장소 밖에 있어야 한다
- **이름이 겹치면 묶지 않는다.** 앞서 `갱의실` 이 두 시설에 있는데 이름으로
  묶었다가 등급이 바뀐 적이 있다. 같은 이름이 두 번 이상 나오면 그 이름은
  `by_name` 에서 **빼고** `ambiguous` 에 담아 알린다.
  실제로 부하계산서에는 `탈의실(여)` 가 9.0 ㎡ 와 6.0 ㎡ 로 두 번,
  `MAL` 이 세 번 나온다. 묶었으면 둘 중 하나가 조용히 이겼을 것이다
- **이름을 비슷한 것끼리 맞추지 않는다.** 공백만 지우고 **정확히 같은
  이름**만 잇는다. `갱의실(남)` 과 `남자갱의실` 을 우리가 같다고 정하는 순간
  그것은 읽은 값이 아니라 지어낸 값이 된다
- **파일에서 시설 이름을 짐작하지 않는다.** `facility` 를 받는다.
  안 주면 터진다 - 어느 시설 값인지 모르는 채로 도면에 실리면 안 된다

## 다른 시설 값이라는 것

부하계산서는 **강릉 내용고형제**고 IOQ 는 **K사**다. 지엘라파 프로젝트 값이
아니다. 그래서 값마다 `출처` 에 시설을 적는다. 쓰는 쪽(`csp.place(metrics=)`)이
그 문자열을 `area_source` 에 그대로 실어 도면 근거에 남긴다.

`project` 를 같이 주면 `foreign` 이 True/False 로 정해지고, 안 주면 **None
(모른다)** 이다. 기본값으로 False 를 두지 않는다 - 그것은 "우리 프로젝트
값이다"라고 지어내는 것이다.
"""
from __future__ import annotations

import csv as _csv
import os
from dataclasses import dataclass, field

# 열 이름 후보. **파일마다 다르다.** 부하계산서는 `천정고_m`, 다른 자료는
#   `천장고_m` 를 쓴다. 둘 다 받는다(맞춤법은 천장고가 맞지만 원자료를 고치지 않는다)
NAME_COLS = ("방이름", "실명", "실 명", "RM. NAME", "RM.NAME", "room_name", "name")
NO_COLS = ("방번호", "실번호", "RM.NO.", "RM. NO.", "room_no")
AREA_COLS = ("면적_m2", "면적_㎡", "면적", "area_m2")
CEIL_COLS = ("천정고_m", "천장고_m", "천정고", "천장고", "ceiling_h_m")
VOL_COLS = ("체적_m3", "체적_㎥", "체적", "volume_m3")

# 검산 허용 오차. 부하계산서 값이 부동소수라 `11.0 x 2.7 = 29.700000000000003`
#   같은 꼬리가 붙는다. 그것을 어긋남으로 세면 안 된다
VOL_TOL_M3 = 0.05
VOL_TOL_RATIO = 0.005


def _norm(s: str | None) -> str:
    """이름 맞대기용. **공백만 지운다.** 그 이상은 우리가 같다고 정하는 것이다."""
    return "".join((s or "").split())


def _num(s: str | None) -> float | None:
    """숫자 칸. 빈 칸과 0 을 구별한다 - 빈 칸은 `None`(모른다)이다."""
    t = (s or "").strip().replace(",", "")
    if not t:
        return None
    try:
        v = float(t)
    except ValueError:
        return None
    return v


@dataclass
class RoomMetric:
    """방 하나의 잰 값. 없는 것은 `None` 이다 - 0 으로 채우지 않는다."""
    name: str
    room_no: str = ""
    area_m2: float | None = None
    ceiling_h_m: float | None = None
    volume_m3: float | None = None
    facility: str = ""
    source: str = ""          # 도면 근거에 그대로 실릴 문자열
    line: int = 0             # 원자료 몇 줄째인가. 되짚을 때 쓴다

    def as_dict(self) -> dict:
        return {"면적_m2": self.area_m2, "천장고_m": self.ceiling_h_m,
                "체적_m3": self.volume_m3, "출처": self.source}


@dataclass
class RoomMetrics:
    """한 파일에서 읽은 것 전부. **못 읽은 것과 겹친 것을 같이 들고 다닌다.**"""
    facility: str
    path: str
    project: str | None = None
    rows: list[RoomMetric] = field(default_factory=list)
    by_name: dict[str, RoomMetric] = field(default_factory=dict)
    ambiguous: dict[str, list[RoomMetric]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    # 검산: 체적 = 면적 x 천정고. **볼 것이 없었던 것과 0 건을 구별한다**
    volume_checked: int = 0
    volume_mismatch: list[str] = field(default_factory=list)
    skipped: int = 0          # 면적도 천장고도 없어 버린 줄
    encoding: str = ""

    @property
    def foreign(self) -> bool | None:
        """이 프로젝트 값이 아닌가. `project` 를 안 받았으면 **모른다(None)**."""
        if self.project is None:
            return None
        return _norm(self.facility) != _norm(self.project)

    def get(self, name: str | None) -> RoomMetric | None:
        """이름이 정확히 같고 **겹치지 않는** 방만 돌려준다."""
        key = _norm(name)
        if not key or key in self.ambiguous:
            return None
        return self.by_name.get(key)

    def why_not(self, name: str | None) -> str:
        """왜 못 붙였나. **조용히 넘어가지 않으려고 있는 함수다.**"""
        key = _norm(name)
        if not key:
            return "이름이 없다"
        if key in self.ambiguous:
            n = len(self.ambiguous[key])
            return (f"자료에 같은 이름이 {n}번 나온다 - **묶지 않았다** "
                    f"(방번호 {', '.join(m.room_no or '?' for m in self.ambiguous[key])})")
        if key not in self.by_name:
            return "자료에 그 이름이 없다"
        return ""

    def as_dict(self) -> dict[str, dict]:
        """`{방이름: {면적_m2, 천장고_m, 체적_m3, 출처}}`. 겹친 이름은 안 들어간다."""
        return {m.name: m.as_dict() for m in self.by_name.values()}


def _pick(header: list[str], cands: tuple[str, ...]) -> str | None:
    norm = {_norm(h).upper(): h for h in header}
    for c in cands:
        h = norm.get(_norm(c).upper())
        if h is not None:
            return h
    return None


def load(path: str, *, facility: str, project: str | None = None,
         encoding: str | None = None) -> RoomMetrics:
    """CSV 하나를 읽는다.

    `facility` 는 **반드시 받는다.** 파일 이름이나 경로에서 짐작하지 않는다 -
    짐작한 시설 이름이 도면 근거에 실리면 그것은 지어낸 근거다.

    `project` 를 주면 `foreign` 이 정해진다. 안 주면 None(모른다)이다.
    """
    if not facility or not facility.strip():
        raise ValueError("facility 를 받아야 한다. **어느 시설 값인지 모르는 채로 "
                         "면적을 도면에 실으면 안 된다**")
    if not os.path.exists(path):
        raise FileNotFoundError(path)

    # 인코딩. 발주처 자료는 CP949 로 오는 일이 잦다. **틀린 인코딩으로 읽으면
    #   방 이름이 깨진 채로 조용히 안 맞는다** - 예외도 0 건도 아닌 경우다
    encs = [encoding] if encoding else ["utf-8-sig", "cp949"]
    text = None
    used = ""
    last = None
    for e in encs:
        try:
            with open(path, encoding=e) as f:
                text = f.read()
            used = e
            break
        except UnicodeDecodeError as ex:
            last = ex
    if text is None:
        raise UnicodeDecodeError(*last.args)  # type: ignore[union-attr]

    rd = _csv.DictReader(text.splitlines())
    header = list(rd.fieldnames or [])
    c_name = _pick(header, NAME_COLS)
    c_no = _pick(header, NO_COLS)
    c_area = _pick(header, AREA_COLS)
    c_ceil = _pick(header, CEIL_COLS)
    c_vol = _pick(header, VOL_COLS)

    out = RoomMetrics(facility=facility.strip(), path=path, project=project,
                      encoding=used)
    if c_name is None:
        out.warnings.append(
            f"{os.path.basename(path)}: 방 이름 열을 못 찾았다"
            f"(찾은 것: {', '.join(header[:8])}). **한 방도 못 읽었다**")
        return out
    if c_area is None and c_ceil is None:
        out.warnings.append(
            f"{os.path.basename(path)}: 면적도 천장고도 없는 표다. 읽을 것이 없다")
        return out

    # 시설 꼬리표. **값마다 붙는다.** 근거에 실려야 하기 때문이다
    base = os.path.basename(path)
    if out.foreign is True:
        tail = (f"**다른 시설 값이다** - {out.facility} 자료를 "
                f"{project} 프로젝트에 그대로 쓰면 안 된다")
    elif out.foreign is False:
        tail = f"{out.facility} 자료"
    else:
        tail = (f"출처 시설 {out.facility}. "
                "**이 프로젝트 값인지 확인 안 됐다**")

    seen: dict[str, list[RoomMetric]] = {}
    for ln, row in enumerate(rd, start=2):
        nm = (row.get(c_name) or "").strip()
        if not nm:
            out.skipped += 1
            continue
        a = _num(row.get(c_area)) if c_area else None
        h = _num(row.get(c_ceil)) if c_ceil else None
        v = _num(row.get(c_vol)) if c_vol else None
        if a is None and h is None and v is None:
            # 표 안의 머리글 줄(`RM. NAME` 같은 것)이 여기로 온다. 세어서 알린다
            out.skipped += 1
            continue
        no = (row.get(c_no) or "").strip() if c_no else ""
        m = RoomMetric(
            name=nm, room_no=no, area_m2=a, ceiling_h_m=h, volume_m3=v,
            facility=out.facility, line=ln,
            source=f"{base} 방{no or '?'} `{nm}` ({tail})")
        out.rows.append(m)
        seen.setdefault(_norm(nm), []).append(m)

        # 검산. **셋 다 있는 줄만 센다.** 없는 줄을 통과로 세면 0 건이 거짓말이 된다
        if a is not None and h is not None and v is not None:
            out.volume_checked += 1
            tol = max(VOL_TOL_M3, abs(v) * VOL_TOL_RATIO)
            if abs(a * h - v) > tol:
                out.volume_mismatch.append(
                    f"{nm}(방{no or '?'}, {ln}줄): {a} x {h} = {a * h:.2f} "
                    f"인데 체적 칸은 {v}")

    for key, ms in seen.items():
        if len(ms) == 1:
            out.by_name[key] = ms[0]
        else:
            out.ambiguous[key] = ms

    if out.ambiguous:
        # 값이 서로 다른 것과 같은 것을 나눠 적는다. 어느 쪽이든 **묶지는 않는다**
        diff = [k for k, ms in out.ambiguous.items()
                if len({(m.area_m2, m.ceiling_h_m) for m in ms}) > 1]
        names = ", ".join(f"{ms[0].name}x{len(ms)}"
                          for k, ms in list(out.ambiguous.items())[:8])
        out.warnings.append(
            f"{base}: 같은 이름이 두 번 이상 나오는 방 {len(out.ambiguous)}개를 "
            f"**묶지 않고 뺐다**({names}"
            + (" 외" if len(out.ambiguous) > 8 else "") + "). "
            + (f"그중 {len(diff)}개는 값 자체가 다르다 - "
               "이름으로 묶었으면 하나가 조용히 이겼을 것이다"
               if diff else "값은 같지만 어느 방인지 못 가른다"))
    if out.volume_mismatch:
        out.warnings.append(
            f"{base}: 체적 검산이 어긋난 방 {len(out.volume_mismatch)}개 "
            f"(센 줄 {out.volume_checked}개): {out.volume_mismatch[0]} 등")
    if out.foreign is True:
        out.warnings.append(
            f"{base}: **다른 시설 값이다** - {out.facility} 자료를 "
            f"{project} 프로젝트에 쓴다. 면적·천장고는 시설마다 다르다 - "
            "발주처 확인 없이 확정으로 읽으면 안 된다")
    elif out.foreign is None:
        out.warnings.append(
            f"{base}: 출처 시설은 {out.facility} 다. **이 프로젝트 값인지 "
            "확인 안 됐다** - `project=` 를 주면 우리가 대조해 준다")
    return out
