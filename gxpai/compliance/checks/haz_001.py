"""HAZ-001 - **위험물 옥내저장소의 구조 기준** (major). 신규 (2026-08-01).

## 왜 지금 만드나 - 재료가 세 겹으로 다 있는데 잇는 규칙만 없었다

    별동 위험물보관소가 도면에 있다        설계개요 판독 20세트 중 11세트
    지정수량을 조문으로 확정해 뒀다        `10_법규/위험물_지정수량_확정_2026-07-31.md`
    별표5 구조기준이 코퍼스에 있다         법제처 XML 원문

`90_임시작업/0728분석_2026-07-29/out/법규_활용감사.md` §5-3 이 짚었다.
코드에서 `위험물` 은 관찰 낱말 목록 한 줄뿐이었다.

## 조문 (법제처 XML 원문을 직접 읽었다)

`10_법규/03_소방_건축/법령_위험물안전관리법시행규칙.xml`
[별표 5] **옥내저장소의 위치ㆍ구조 및 설비의 기준(제29조관련)**
(행정안전부령, 시행 2026-07-01)

    Ⅰ. 4. 저장창고는 위험물의 저장을 전용으로 하는 **독립된 건축물**로 하여야 한다.
       5. 저장창고는 지면에서 처마까지의 높이(이하 "처마높이"라 한다)가 **6m 미만인
          단층건물**로 하고 그 바닥을 지반면보다 높게 하여야 한다.
          **다만, 제2류 또는 제4류의 위험물만을 저장하는 창고로서 다음 각목의 기준에
          적합한 창고의 경우에는 20m 이하로 할 수 있다.**
            가. 벽ㆍ기둥ㆍ보 및 바닥을 내화구조로 할 것
            나. 출입구에 60분+방화문 또는 60분방화문을 설치할 것
            다. 피뢰침을 설치할 것 ...
       6. 하나의 저장창고의 바닥면적(2 이상의 구획된 실이 있는 경우에는 각 실의
          바닥면적의 합계)은 다음 각목의 구분에 의한 면적 이하로 하여야 한다.
          이 경우 가목의 위험물과 나목의 위험물을 같은 저장창고에 저장하는 때에는
          가목의 위험물을 저장하는 것으로 보아 그에 따른 바닥면적을 적용한다.
          가. 다음의 위험물을 저장하는 창고 : **1,000㎡**
            ... 3) **제4류 위험물 중 특수인화물, 제1석유류 및 알코올류**
          나. 가목의 위험물 외의 위험물을 저장하는 창고 : **2,000㎡**
          다. 가목의 위험물과 나목의 위험물을 내화구조의 격벽으로 완전히 구획된 실에
              각각 저장하는 창고 : **1,500㎡**(가목의 위험물을 저장하는 실의 면적은
              500㎡를 초과할 수 없다)

**감사 보고서가 놓친 단서를 원문에서 찾았다.** Ⅰ.5 는 처마높이 6m 미만을
절대 요건처럼 적어 뒀는데 **제4류(우리 알코올류가 여기다)에는 20m 단서가 있다.**
우리는 처마높이를 재지 않으므로 결론은 안 바뀌지만, **단층 요건도 같은 문장에 있다**는
점은 중요하다 - 같은 별표 Ⅱ(다층건물 특례)가 제4류 중 **인화점 70℃ 이상**만 다층을
허용하므로, 인화점을 모르면 단층 위반을 단정할 수 없다.

    Ⅱ. 다층건물의 옥내저장소의 기준
      옥내저장소중 제2류의 위험물(인화성고체는 제외한다) 또는 제4류의 위험물
      (**인화점이 70℃ 미만인 것은 제외한다**)만을 저장 또는 취급하는 저장창고가
      다층건물인 옥내저장소의 ... 기준은 ...

## 적용 대상 - 지정수량 미만이면 **옥내저장소가 아니다**

`10_법규/03_소방_건축/법률_위험물안전관리법.xml`

    제5조(위험물의 저장 및 취급의 제한)
      ① **지정수량 이상의 위험물**을 저장소가 아닌 장소에서 저장하거나
         제조소등이 아닌 장소에서 취급하여서는 아니된다.

그래서 **저장량과 지정수량을 모르면 이 규칙은 판정하지 않는다.**
용제 드럼 몇 통을 두는 창고에 별표5 를 들이대면 **없는 의무를 만들어내는 판정**이다.
알코올류 지정수량 400L 는 시행령 별표1 로 확정돼 있으나(위 문서), **60중량% 단서**가
있어 품명 확정 자체가 발주처 몫이다. 그래서 코드가 400 을 기본값으로 갖지 않는다.

## 하지 않는 것

- **처마높이를 판정하지 않는다.** 도면에 없다. 위 20m 단서까지 걸려 있어 더욱 그렇다
- **보유공지(Ⅰ.2)를 판정하지 않는다.** 지정수량 배수별 표는 있으나 배치도에서
  이웃 건축물까지의 거리를 재야 한다. 그 기하가 없다
- **Ⅰ.6 다목(내화 격벽으로 완전 구획)은 판정하지 않는다.** 격벽의 내화 여부가
  도면에 없다. 프로파일이 `hazard_group: 다` 를 주면 판정 못 함을 낸다
"""
from __future__ import annotations

# 위험물 보관실로 볼 이름
HAZMAT_WORDS = ("위험물", "옥내저장", "저장창고", "용제", "유기용제",
                "인화성", "SOLVENT", "FLAMMABLE")
# Ⅰ.6 각목의 바닥면적 상한(㎡)
AREA_LIMIT_M2 = {"가": 1000.0, "나": 2000.0}
# 다목은 1,500(가목 실은 500 이하)이지만 격벽의 내화 여부를 도면에서 못 본다
AREA_LIMIT_MIXED_M2 = 1500.0


def _blocked(why: str, **extra) -> dict:
    d = {"rule": "HAZ-001", "severity": "blocked", "판정": "못 함", "이유": why,
         "message": f"위험물 옥내저장소 판정 못 함: {why}"}
    d.update(extra)
    return d


def _is_hazmat(name: str | None, words) -> bool:
    if not name:
        return False
    n = name.replace(" ", "").upper()
    return any(w.replace(" ", "").upper() in n for w in words)


def evaluate(rooms, cfg: dict) -> list[dict]:
    """위험물 보관실을 모아 별표5 Ⅰ의 4ㆍ5ㆍ6호를 본다."""
    cfg = cfg or {}
    words = tuple(cfg.get("hazmat_room_words") or HAZMAT_WORDS)

    hz = [r for r in rooms if _is_hazmat(getattr(r, "name", ""), words)]
    if not hz:
        # **0건과 '볼 것이 없었다'는 다르다.** 대상 방이 없었음을 적어 둔다
        return [{
            "rule": "HAZ-001", "severity": "info",
            "message": ("위험물 보관실로 볼 방이 없다. 별표5 는 적용 대상이 없다. "
                        "**검사해서 통과한 것이 아니라 볼 것이 없었다**"),
            "이유": f"찾은 낱말: {list(words)}",
        }]

    nos = [getattr(r, "room_no", None) for r in hz]
    nos = [n for n in nos if n]
    stored = cfg.get("stored_liters")
    designated = cfg.get("designated_quantity_liters")
    out: list[dict] = []

    # ── 적용 대상 게이트: 지정수량 이상이라야 '옥내저장소'다 (법 제5조제1항)
    if stored is None or designated is None:
        return [_blocked(
            f"위험물 보관실 {len(hz)}개를 찾았으나 **저장량**과 **지정수량**을 모른다"
            f"(stored_liters={stored}, designated_quantity_liters={designated}). "
            "지정수량 미만이면 옥내저장소가 아니라 별표5 자체가 적용되지 않는다"
            "(위험물안전관리법 제5조제1항). 알코올류 400L 는 시행령 별표1 로 확정돼 "
            "있으나 **60중량% 단서** 때문에 품명 확정이 발주처 몫이다. "
            "**통과한 것이 아니다**", rooms=nos)]
    try:
        ratio = float(stored) / float(designated)
    except (TypeError, ValueError, ZeroDivisionError):
        return [_blocked(f"저장량ㆍ지정수량이 숫자가 아니다"
                         f"({stored!r} / {designated!r})", rooms=nos)]
    if ratio < 1.0:
        return [{
            "rule": "HAZ-001", "severity": "info", "rooms": nos,
            "message": (f"저장량이 지정수량의 {ratio:.2f}배라 **옥내저장소가 아니다**. "
                        "별표5 를 적용하지 않는다(위험물안전관리법 제5조제1항). "
                        "시ㆍ도 조례상 소량위험물 기준은 별개다 - 우리는 판정하지 않는다"),
            "이유": "지정수량 미만",
        }]

    common = {"지정수량_배수": round(ratio, 2), "저장량_L": stored,
              "지정수량_L": designated, "방": nos}

    # ── Ⅰ.4 독립된 건축물
    sep = cfg.get("separate_building")
    if sep is None:
        out.append(_blocked(
            "저장창고가 **독립된 건축물**인지 모른다(`separate_building`). "
            "별표5 Ⅰ.4 가 요구하는 것인데 도면 세트만으로는 별동인지 "
            "생산동에 붙은 실인지 확정할 수 없다", rooms=nos, **common))
    elif sep is False:
        out.append({
            "rule": "HAZ-001", "severity": "major", "rooms": nos,
            "message": ("위험물 저장창고가 **독립된 건축물이 아니다.** "
                        "별표5 Ⅰ.4 는 위험물 저장 전용의 독립된 건축물을 요구한다"),
            "clause": ("위험물안전관리법 시행규칙 [별표 5] 옥내저장소의 위치ㆍ구조 및 "
                       "설비의 기준(제29조관련) Ⅰ.4 - '저장창고는 위험물의 저장을 "
                       "전용으로 하는 독립된 건축물로 하여야 한다'"),
            "evidence": dict(common, 판단=("보류. 발주처 확인 필요. "
                                         "설계개요 판독에서 20세트 중 11세트가 별동으로 "
                                         "뺐다 - 별동이 실무 관행이다")),
        })

    # ── Ⅰ.5 단층건물 (처마높이는 판정하지 않는다)
    floors = sorted({str(getattr(r, "floor", "") or "").strip().upper()
                     for r in hz} - {""})
    multistory_ok = cfg.get("multistory_exempt")
    n_floors = cfg.get("storage_building_floors")
    if len(floors) >= 2:
        if multistory_ok is True:
            out.append(_blocked(
                f"저장창고가 여러 층에 걸쳐 있고({', '.join(floors)}) "
                "다층건물 특례(별표5 Ⅱ) 대상이라고 한다. Ⅱ 는 층고 6m 미만과 "
                "바닥면적 합계 1,000㎡ 등 **다른 기준**을 쓴다 - 그 기준은 "
                "아직 구현하지 않았다", rooms=nos, **common))
        elif multistory_ok is None:
            out.append(_blocked(
                f"저장창고가 여러 층에 걸쳐 있다({', '.join(floors)}). "
                "별표5 Ⅱ 는 제2류(인화성고체 제외) 또는 제4류 중 **인화점 70℃ 이상**만 "
                "다층을 허용한다. 취급 물질의 인화점을 모르면 위반을 단정할 수 없다"
                "(`multistory_exempt`)", rooms=nos, **common))
        else:
            out.append({
                "rule": "HAZ-001", "severity": "major", "rooms": nos,
                "message": (f"위험물 저장창고가 **단층이 아니다**({', '.join(floors)}). "
                            "별표5 Ⅰ.5 는 단층건물을 요구하고, 다층 특례(Ⅱ)의 "
                            "대상도 아니다"),
                "clause": ("위험물안전관리법 시행규칙 [별표 5] Ⅰ.5 - '저장창고는 "
                           "지면에서 처마까지의 높이(이하 \"처마높이\"라 한다)가 6m "
                           "미만인 단층건물로 하고 그 바닥을 지반면보다 높게 하여야 "
                           "한다' / 같은 별표 Ⅱ(다층건물 특례)는 제2류(인화성고체 제외) "
                           "또는 제4류(인화점이 70℃ 미만인 것은 제외) 한정"),
                "evidence": dict(common, **{
                    "층": floors,
                    "처마높이": ("판정하지 않았다. 도면에 없다. Ⅰ.5 단서가 제2류ㆍ제4류 "
                             "전용 창고에 내화구조ㆍ60분+방화문ㆍ피뢰침을 갖추면 "
                             "20m 이하까지 허용하므로 더더욱 재 봐야 안다"),
                    "판단": "보류. 발주처 확인 필요",
                }),
            })
    elif n_floors is None:
        out.append(_blocked(
            "위험물 보관실이 한 층에만 있지만 **그 저장창고 건물이 단층인지**는 "
            "모른다(`storage_building_floors`). 우리는 3ㆍ4층 도면만 받았다 - "
            "받은 층에만 없다는 것이 단층이라는 뜻은 아니다", rooms=nos, **common))
    elif int(n_floors) > 1:
        out.append({
            "rule": "HAZ-001", "severity": "major", "rooms": nos,
            "message": (f"위험물 저장창고 건물이 {int(n_floors)}층이다. "
                        "별표5 Ⅰ.5 는 **단층건물**을 요구한다"),
            "clause": ("위험물안전관리법 시행규칙 [별표 5] Ⅰ.5 - "
                       "'저장창고는 ... 6m 미만인 단층건물로 하고'"),
            "evidence": dict(common, 층수=int(n_floors), 판단="보류. 발주처 확인 필요"),
        })

    # ── Ⅰ.6 바닥면적
    group = cfg.get("hazard_group")
    areas = [getattr(r, "area_m2", None) for r in hz]
    if group is None:
        out.append(_blocked(
            "저장하는 위험물이 별표5 Ⅰ.6 의 **가목인지 나목인지** 모른다"
            "(`hazard_group`). 가목이면 1,000㎡, 나목이면 2,000㎡ 다. "
            "알코올류ㆍ제1석유류ㆍ특수인화물은 가목 3) 이지만, 무엇을 저장하는지는 "
            "발주처가 정한다 - 우리가 고르면 없는 의무를 만들거나 놓친다",
            rooms=nos, **common))
    elif str(group) not in AREA_LIMIT_M2:
        out.append(_blocked(
            f"`hazard_group={group!r}` 은 판정할 수 없다. 다목(가목ㆍ나목 위험물을 "
            f"**내화구조의 격벽으로 완전히 구획**해 각각 저장, {AREA_LIMIT_MIXED_M2:g}㎡, "
            "가목 실은 500㎡ 이하)은 격벽의 내화 여부가 도면에 없어 판정하지 않는다",
            rooms=nos, **common))
    elif any(a is None for a in areas):
        out.append(_blocked(
            f"위험물 보관실 {sum(1 for a in areas if a is None)}개의 면적을 모른다. "
            "조문이 '각 실의 바닥면적의 **합계**'라 하나만 빠져도 합계가 틀린다",
            rooms=nos, **common))
    else:
        total = sum(float(a) for a in areas)
        limit = AREA_LIMIT_M2[str(group)]
        if total > limit:
            out.append({
                "rule": "HAZ-001", "severity": "major", "rooms": nos,
                "message": (f"위험물 저장창고 바닥면적 합계가 {total:,.0f}㎡ 로 "
                            f"{group}목 상한 {limit:,.0f}㎡ 를 넘는다"),
                "clause": ("위험물안전관리법 시행규칙 [별표 5] Ⅰ.6 - '하나의 저장창고의 "
                           "바닥면적(2 이상의 구획된 실이 있는 경우에는 각 실의 "
                           "바닥면적의 합계)은 다음 각목의 구분에 의한 면적 이하로 "
                           "하여야 한다. 가. 다음의 위험물을 저장하는 창고 : 1,000㎡ "
                           "... 3) 제4류 위험물 중 특수인화물, 제1석유류 및 알코올류 / "
                           "나. 가목의 위험물 외의 위험물을 저장하는 창고 : 2,000㎡'"),
                "evidence": dict(common, **{
                    "바닥면적_합계_m2": round(total, 1),
                    "상한_m2": limit, "구분": f"{group}목",
                    "판단": ("보류. 발주처 확인 필요. 방 이름으로 위험물 보관실을 "
                           "골랐으므로 **관계없는 방이 섞였을 수 있다** - "
                           "합계에 넣은 방 목록을 눈으로 확인할 것"),
                }),
            })

    # 판정하지 않은 것을 세어서 알린다
    out.append({
        "rule": "HAZ-001", "severity": "info", "rooms": nos,
        "message": ("판정하지 않은 항목: **처마높이**(도면에 없음), "
                    "**보유공지 Ⅰ.2**(이웃 건축물까지의 거리 기하가 없음), "
                    "**Ⅰ.6 다목**(내화 격벽 여부가 도면에 없음). "
                    "안 한 것이지 통과가 아니다"),
        "이유": "자료 없음",
    })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    from ._model import load_rooms
    return evaluate(load_rooms(cur, run_id), cfg)
