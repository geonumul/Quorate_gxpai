"""도면에서 관례 배우기. **분포를 내지 정답을 고르지 않는다.**"""
from __future__ import annotations

from gxpai.learn import precedent as P


def _rows(*triples):
    return [{"시설": f, "방이름": n, "등급": g, "파일": "x.pdf"}
            for f, n, g in triples]


def test_시설수로_센다_행수가_아니라():
    """한 시설이 라벨을 40번 달았다고 40표가 되면 **큰 시설 하나가 전부를 이긴다.**"""
    rows = _rows(*[("A동", "탈의실", "CNC")] * 40,
                 *[("B동", "탈의실", "D")], *[("C동", "탈의실", "D")])
    a = P.ask(P.build_corpus(rows), "탈의실")
    assert a.counts == [("D", 2), ("CNC", 1)]


def test_한시설_안에서_갈리는_것은_다른_뜻이다():
    """`계단실` 이 그랬다. 같은 시설에 NC 계단과 CNC 계단이 둘 다 있다."""
    rows = _rows(("A동", "계단실", "NC"), ("A동", "계단실", "CNC"),
                 ("B동", "계단실", "NC"), ("C동", "계단실", "NC"))
    a = P.ask(P.build_corpus(rows), "계단실")
    assert a.within == ["A동"]
    assert "이름으로 등급을 배정하면 안 되는 방" in a.verdict


def test_시설끼리만_갈리면_정책_차이다():
    rows = _rows(("A동", "전실", "CNC"), ("B동", "전실", "CNC"),
                 ("C동", "전실", "D"))
    a = P.ask(P.build_corpus(rows), "전실")
    assert a.within == [] and a.disagreement
    assert "발주처 정책 차이" in a.verdict


def test_두곳뿐이면_관례라고_안_한다():
    rows = _rows(("A동", "칭량실", "D"), ("B동", "칭량실", "D"))
    a = P.ask(P.build_corpus(rows), "칭량실")
    assert "관례라고 못 한다" in a.verdict
    assert P.conventions(P.build_corpus(rows)) == []


def test_전부_같아도_제안이다():
    """만장일치라고 확정이 되는 것이 아니다. 발주처 값이 이긴다."""
    rows = _rows(("A동", "칭량실", "D"), ("B동", "칭량실", "D"),
                 ("C동", "칭량실", "D"))
    a = P.ask(P.build_corpus(rows), "칭량실")
    assert "그래도 제안" in a.verdict


def test_못_찾으면_없다고_말하지_않는다():
    a = P.ask(P.build_corpus(_rows(("A동", "칭량실", "D"))), "무균충전실")
    assert "우리 코퍼스에 없는 것" in a.verdict
    assert a.top is None


# --- 이름 정규화 -------------------------------------------------------------

def test_방번호는_뗀다():
    assert P.normalize("집진기실 (4103)") == "집진기실"
    assert P.normalize("갱의실(남) 202-1") == "갱의실(남)"


def test_남녀_구분은_안_뗀다():
    """`갱의실(남)` 을 `갱의실` 로 줄이면 **두 방이 한 방이 된다.**"""
    assert P.normalize("탈의실(여)") == "탈의실(여)"
    assert P.normalize("탈의실(남)") != P.normalize("탈의실(여)")


def test_층과_등급_접두를_뗀다():
    """안 떼면 `NC 계단실` 과 `계단실` 이 남남이라 **증거가 반으로 쪼개진다.**"""
    assert P.normalize("3F NC 복도") == "복도"
    assert P.normalize("CNC세탁실") == "세탁실"
    assert P.normalize("Grade NC 계단실") == "계단실"


def test_낱글자_등급은_안_뗀다():
    """`D` 를 떼면 `D동 창고` 가 `동 창고` 가 된다. **뗄 만큼 확실하지 않다.**"""
    assert P.normalize("D동 창고") == "D동창고"   # 공백은 지운다


def test_범례_문장은_방이_아니다():
    """`NC구역과 접한 Grade D구역의 완충구역` 이 방 이름 칸에 들어와 있었다."""
    assert not P.is_room_name("NC구역과 접한 Grade D구역의 완충구역")
    assert not P.is_room_name("※ 상세설계 시 협의하여야 한다")
    assert P.is_room_name("칭량실")

    cp = P.build_corpus(_rows(("A동", "NC구역과 접한 완충구역", "D"),
                              ("A동", "칭량실", "D")))
    assert [o.name for o in cp.obs] == ["칭량실"]
    assert cp.dropped


# --- 자기가 만든 것을 배우지 않기 ----------------------------------------------

def test_우리_산출물은_코퍼스에_안_넣는다():
    """넣으면 **우리 제안값이 한 바퀴 만에 '20개 시설의 관례'가 된다.**"""
    rows = [{"시설": "gen", "방이름": "칭량실", "등급": "D",
             "파일": "artifacts/_rehearsal/osd_tablet/청정도.dxf"},
            {"시설": "A동", "방이름": "칭량실", "등급": "D", "파일": "real.pdf"}]
    cp = P.build_corpus(rows)
    assert cp.facilities() == {"A동"}
    assert cp.generated == ["gen"]


# --- 한 글자 차이 -------------------------------------------------------------

def test_한글자_차이를_찾아준다():
    """`달의실` 은 `탈의실` 의 OCR 오독이었다. 따로 세면 **둘 다 관례에서 탈락한다.**"""
    rows = _rows(("A동", "탈의실", "CNC"), ("B동", "달의실", "CNC"))
    dup = P.near_duplicates(P.build_corpus(rows))
    assert ("달의실", "탈의실", 2) in dup


def test_한글자_차이를_자동으로_합치지_않는다():
    """`세척실` 과 `세탁실` 도 한 글자 차이인데 **진짜 다른 방이다.**

    `갱의실` 과 `탈의실` 도 그렇다. 자동 병합은 진짜 방 두 개를 하나로 만든다.
    """
    rows = _rows(("A동", "세척실", "D"), ("B동", "세탁실", "CNC"))
    cp = P.build_corpus(rows)
    assert P.ask(cp, "세척실").counts == [("D", 1)]
    assert P.ask(cp, "세탁실").counts == [("CNC", 1)]


def test_숫자만_다른_짝은_유사이름이_아니다():
    rows = _rows(("A동", "제1창고", "NC"), ("B동", "제2창고", "NC"))
    assert P.near_duplicates(P.build_corpus(rows)) == []


# --- 빈 값 -------------------------------------------------------------------

def test_빈_등급은_관찰이_아니다():
    """빈 칸이 48,234개다. 세면 '대부분 등급이 없다'는 관례가 나온다."""
    rows = _rows(("A동", "칭량실", ""), ("A동", "칭량실", "-"),
                 ("B동", "칭량실", "D"))
    cp = P.build_corpus(rows)
    assert len(cp.obs) == 1


def test_모르는_등급값은_버린다():
    cp = P.build_corpus(_rows(("A동", "칭량실", "아마 D")))
    assert cp.obs == []


def test_산출물에_충돌을_숨기지_않는다():
    rows = _rows(("A동", "전실", "CNC"), ("B동", "전실", "CNC"),
                 ("C동", "전실", "D"))
    j = P.to_json(P.build_corpus(rows))
    assert j["시설마다_다름"] and j["시설마다_다름"][0]["방"] == "전실"
    assert any("도면 세트 번호" in n for n in j["주의"])


# --- 저장·되읽기·대조 ---------------------------------------------------------

def test_저장하고_되읽으면_같은_답이_나온다(tmp_path):
    rows = _rows(("A동", "칭량실", "D"), ("B동", "칭량실", "D"),
                 ("C동", "칭량실", "D"), ("A동", "전실", "CNC"),
                 ("B동", "전실", "CNC"), ("C동", "전실", "D"))
    cp = P.build_corpus(rows)
    p = P.save(cp, tmp_path / "관례.json")
    back = P.load(p)
    assert P.ask(back, "칭량실").counts == P.ask(cp, "칭량실").counts
    # **충돌도 되읽어야 한다.** 관례만 저장하면 충돌이 조용히 사라진다
    assert P.ask(back, "전실").counts == [("CNC", 2), ("D", 1)]


def test_없는_코퍼스는_None(tmp_path):
    assert P.load(tmp_path / "없다.json") is None


class _R:
    def __init__(self, name, grade):
        self.name, self.grade = name, grade


def test_질의서가_남들과_다르면_짚는다():
    cp = P.build_corpus(_rows(("A동", "칭량실", "D"), ("B동", "칭량실", "D"),
                              ("C동", "칭량실", "D")))
    got = P.review([_R("칭량실", "C")], cp)
    assert len(got) == 1 and got[0]["질의서"] == "C"
    assert "틀렸다는 뜻이 아니다" in got[0]["판단"]


def test_같으면_안_짚는다():
    cp = P.build_corpus(_rows(("A동", "칭량실", "D"), ("B동", "칭량실", "D"),
                              ("C동", "칭량실", "D")))
    assert P.review([_R("칭량실", "D")], cp) == []


def test_한시설_안에서_갈리는_방은_안_짚는다():
    """`계단실` 은 이름만으로 등급이 안 정해진다. **다르다고 말할 근거가 없다.**"""
    cp = P.build_corpus(_rows(("A동", "계단실", "NC"), ("A동", "계단실", "CNC"),
                              ("B동", "계단실", "NC"), ("C동", "계단실", "NC")))
    assert P.review([_R("계단실", "D")], cp) == []


def test_근거가_얇으면_안_짚는다():
    cp = P.build_corpus(_rows(("A동", "칭량실", "D"), ("B동", "칭량실", "D")))
    assert P.review([_R("칭량실", "C")], cp) == []


def test_등급이_없는_방은_안_짚는다():
    cp = P.build_corpus(_rows(("A동", "칭량실", "D"), ("B동", "칭량실", "D"),
                              ("C동", "칭량실", "D")))
    assert P.review([_R("칭량실", None)], cp) == []


def test_대조를_안_했으면_통과가_아니라고_적는다(monkeypatch):
    """**대조 안 함**과 **대조했는데 문제없음**은 다르다."""
    from gxpai.generate.pipeline import _precedent_review
    monkeypatch.delenv("GXPAI_PRECEDENT", raising=False)
    got = _precedent_review([_R("칭량실", "D")])
    assert got["대조"] is False and "통과한 것이 아니다" in got["이유"]


# =============================================================================
# 숫자값(차압·천장고·환기횟수). **등급과 달리 "같다"가 자명하지 않다**
# =============================================================================

def _cp(key, *triples):
    """(시설, 방, 값). 방 이름은 전부 합성이다 - 실제 방 이름은 안 넣는다."""
    rows = [{"시설": f, "방이름": n, "값": v, "파일": "x.dxf"}
            for f, n, v in triples]
    return P.build_corpus(rows, value_key="값", key=key)


# --- 단위·부호 ---------------------------------------------------------------

def test_천장고_단위가_섞여도_한_값이다():
    """`2.7m` 과 `2700mm` 과 `2,700` 은 같은 결정이다. 따로 세면 증거가 쪼개진다."""
    cp = _cp("ceiling", ("1동", "가실", "2.7"), ("2동", "가실", "2700"),
             ("3동", "가실", "2,700mm"))
    a = P.ask(cp, "가실", "ceiling")
    assert a.counts == [("2.7", 3)]


def test_쉼표는_소수점이_아니다():
    """`2,700mm` 을 `2.700` 으로 읽어 0.0027m 을 만든 적이 있다."""
    assert P.parse_number("ceiling", "2,700") == 2.7


def test_차압_부호는_방향이다():
    """`-15` 를 절댓값으로 만들면 **음압실이 양압실이 된다.**"""
    assert P.parse_number("pressure", "-15") == -15.0
    cp = _cp("pressure", ("1동", "가실", "-15"), ("2동", "가실", "15"),
             ("3동", "가실", "15"))
    a = P.ask(cp, "가실", "pressure")
    assert a.mixed_sign and not a.tight and not a.agreed
    assert "반대 설계" in a.verdict


def test_mmAq_는_Pa_로_바꾼다():
    """옛 도면이 `1.5mmAq` 로 적는다. 1.5 Pa 로 읽으면 열 배가 틀린다."""
    assert P.parse_number("pressure", "1.5mmAq") == 14.7


def test_차압_0_은_빈_값이_아니라_관찰이다():
    """`0Pa` 는 **기준방이라는 결정**이다. 빈 칸과 같이 취급하면 안 된다."""
    cp = _cp("pressure", ("1동", "가실", "0"), ("2동", "가실", "0"),
             ("3동", "가실", "0"))
    assert P.ask(cp, "가실", "pressure").counts == [("0", 3)]


def test_환기_0_은_관찰이_아니다():
    """환기 0회/h 인 방은 없다. 값이 안 적힌 칸이다."""
    cp = _cp("ach", ("1동", "가실", "0"), ("2동", "가실", "22"))
    assert [o.value for o in cp.obs] == ["22"]


# --- 말이 안 되는 값 ----------------------------------------------------------

def test_범위_밖_숫자는_오독으로_보고_뺀다():
    """천장고 칸에 `1015` 가 들어와 있었다. 1.0m 짜리 방은 없다 - 설비 높이다."""
    cp = _cp("ceiling", ("1동", "가실", "1015"), ("2동", "가실", "2700"))
    assert [o.value for o in cp.obs] == ["2.7"]
    assert cp.out_of_range
    assert any("말이 안 되는 숫자" in n for n in cp.notes)


def test_뺀_것을_조용히_안_버린다():
    """못 쓴 데이터를 **못 썼다고 적는다.** 빈 결과만 주면 안 된다."""
    cp = _cp("ach", ("1동", "가실", "9999"))
    assert cp.obs == [] and cp.out_of_range


# --- 시설 가르기 --------------------------------------------------------------

def test_총칭_폴더명은_시설이_아니다():
    """서로 다른 프로젝트 둘이 같은 `dxf` 폴더명으로 들어와 한 시설이 됐었다."""
    rows = [{"시설": "dxf", "방이름": "가실", "값": "15", "파일": "x.dxf"},
            {"시설": "2동", "방이름": "가실", "값": "15", "파일": "x.dxf"}]
    cp = P.build_corpus(rows, value_key="값", key="pressure")
    assert cp.facilities() == {"2동"}
    assert cp.no_facility == ["dxf"]
    assert any("시설을 못 가른" in n for n in cp.notes)


def test_경로에서_시설을_뽑는다():
    """맨 끝이 아니라 **총칭이 아닌 첫 폴더**가 시설이다."""
    assert P.facility_from_path(r"d:\a\2동\dxf") == "2동"
    assert P.facility_from_path("/srv/3동/pdf/") == "3동"
    # 모음 폴더만 남으면 포기한다. 스무 시설이 든 상자를 한 시설로 세면 안 된다
    assert P.facility_from_path(r"d:\01_발주처도면\dxf") == ""


# --- 세는 방식 ---------------------------------------------------------------

def test_숫자도_시설수로_센다():
    """한 시설이 같은 값을 마흔 번 적어도 한 표다."""
    cp = _cp("pressure", *[("1동", "가실", "30")] * 40,
             ("2동", "가실", "15"), ("3동", "가실", "15"))
    assert P.ask(cp, "가실", "pressure").counts == [("15", 2), ("30", 1)]


def test_평균을_내지_않는다():
    """`(12.5+15)/2 = 13.75` 는 **어느 시설도 쓴 적 없는 값**이다."""
    a = P.ask(_cp("pressure", ("1동", "가실", "12.5"), ("2동", "가실", "15"),
                  ("3동", "가실", "15")), "가실", "pressure")
    assert a.median == "15"
    assert "평균이 아니다" in a.verdict


def test_짝수개여도_보간하지_않는다():
    """`statistics.median` 은 두 값을 평균한다. 그래서 안 쓴다."""
    a = P.ask(_cp("pressure", ("1동", "가실", "12.5"), ("2동", "가실", "15"),
                  ("3동", "가실", "12.5"), ("4동", "가실", "15")),
              "가실", "pressure")
    assert a.median in ("12.5", "15")     # 실측값 중 하나. 13.75 가 아니다


# --- 얼마나 벌어지면 다른 관행인가 ----------------------------------------------

def test_폭이_좁으면_같은_관행으로_본다():
    """12.5 와 15 를 다른 관행이라고 하면 **숫자는 전부 충돌이 된다.**"""
    cp = _cp("pressure", ("1동", "가실", "12.5"), ("2동", "가실", "15"),
             ("3동", "가실", "15"))
    a = P.ask(cp, "가실", "pressure")
    assert a.disagreement and a.tight and a.agreed
    assert "같은 관행으로 본다" in a.verdict
    # 값이 갈렸어도 관례 쪽에 실린다. 충돌 쪽에 실리면 안 된다
    assert [x.name for x in P.conventions(cp, "pressure")] == ["가실"]
    assert P.conflicts(cp, "pressure") == []


def test_폭이_넓으면_시설마다_다른_것이다():
    a = P.ask(_cp("pressure", ("1동", "가실", "12.5"), ("2동", "가실", "37.5"),
                  ("3동", "가실", "50")), "가실", "pressure")
    assert not a.tight and not a.agreed
    assert "시설마다 다르다" in a.verdict


def test_천장고_2_7_과_3_0_은_다른_결정이다():
    """이 둘이 한 관행으로 묶이면 천장고 관례는 아무 말도 안 하는 셈이다."""
    a = P.ask(_cp("ceiling", ("1동", "가실", "2700"), ("2동", "가실", "3000"),
                  ("3동", "가실", "3000")), "가실", "ceiling")
    assert not a.tight


def test_한_시설_안_반올림_차이는_충돌이_아니다():
    """같은 시설이 `12.5` 와 `15` 를 같이 쓴 것은 도면마다 반올림이 다른 것이다."""
    a = P.ask(_cp("pressure", ("1동", "가실", "12.5"), ("1동", "가실", "15"),
                  ("2동", "가실", "15"), ("3동", "가실", "15")),
              "가실", "pressure")
    assert a.within == []


def test_한_시설_안에서_크게_갈리면_이름으로_안_정해진다():
    """복도가 그렇다. 같은 시설에 12.5Pa 복도와 45Pa 복도가 둘 다 있다."""
    a = P.ask(_cp("pressure", ("1동", "가실", "12.5"), ("1동", "가실", "45"),
                  ("2동", "가실", "15"), ("3동", "가실", "15")),
              "가실", "pressure")
    assert a.within == ["1동"] and not a.agreed
    assert "배정하면 안 되는 방" in a.verdict


# --- 값 팔레트 ---------------------------------------------------------------

def test_방_이름을_못_묶어도_값_후보는_좁힌다():
    """방마다 시설이 모자랄 때가 있다. 그래도 **쓰는 값**은 셀 수 있다."""
    cp = _cp("ceiling", ("1동", "가실", "2700"), ("2동", "나실", "2700"),
             ("3동", "다실", "2700"), ("1동", "라실", "3600"))
    pal = P.palette(cp, "ceiling")
    assert pal[0][0] == "2.7" and pal[0][1] == 3
    assert all(v != "3.6" for v, _, _ in pal)    # 한 시설뿐이면 관례가 아니다


# --- 저장·되읽기 -------------------------------------------------------------

def test_숫자_코퍼스도_되읽으면_같은_답이_나온다(tmp_path):
    """**최빈값만 저장하면 12.5 쓴 시설이 15 쓴 것으로 둔갑한다.**"""
    cp = _cp("pressure", ("1동", "가실", "12.5"), ("2동", "가실", "15"),
             ("3동", "가실", "15"), ("1동", "나실", "12.5"),
             ("2동", "나실", "45"), ("3동", "나실", "0"))
    back = P.load(P.save(cp, tmp_path / "차압.json", "pressure"))
    assert P.ask(back, "가실", "pressure").counts == [("15", 2), ("12.5", 1)]
    assert P.ask(back, "나실", "pressure").counts == P.ask(cp, "나실",
                                                         "pressure").counts


def test_산출물이_평균이_아니라고_적는다():
    cp = _cp("pressure", ("1동", "가실", "12.5"), ("2동", "가실", "15"),
             ("3동", "가실", "15"))
    j = P.to_json(cp, "pressure")
    assert j["값종류"] == "pressure"
    assert any("평균은 안 냈다" in n for n in j["주의"])
    assert any("부호는 방향" in n for n in j["주의"])
    assert j["관례"][0]["중앙값"] == "15" and j["관례"][0]["단위"] == "Pa"


# --- 질의서 대조 -------------------------------------------------------------

class _NR:
    """질의서 방. 숫자는 `attrs` 에 들어 있다(`questionnaire.parse_remark`)."""
    def __init__(self, name, **attrs):
        self.name, self.attrs = name, attrs


def test_남들_폭_안이면_안_짚는다():
    """12.5 와 15 를 짚기 시작하면 **전부가 지적이 되어 아무도 안 읽는다.**"""
    cp = _cp("pressure", ("1동", "가실", "12.5"), ("2동", "가실", "15"),
             ("3동", "가실", "15"))
    assert P.review([_NR("가실", pressure_pa=15)], cp, "pressure") == []


def test_남들_폭_밖이면_짚는다():
    cp = _cp("pressure", ("1동", "가실", "12.5"), ("2동", "가실", "15"),
             ("3동", "가실", "15"))
    got = P.review([_NR("가실", pressure_pa=50)], cp, "pressure")
    assert len(got) == 1 and "틀렸다는 뜻이 아니다" in got[0]["판단"]


def test_못_읽은_값을_다르다고_하지_않는다():
    cp = _cp("ceiling", ("1동", "가실", "2700"), ("2동", "가실", "2700"),
             ("3동", "가실", "2700"))
    assert P.review([_NR("가실", ceiling_height_m="추후협의")], cp, "ceiling") == []


# --- 빠진 방 짚기 (2026-07-31) -----------------------------------------------

class _N:
    def __init__(self, name):
        self.name = name


def _big(*names, facs=("A동", "B동", "C동", "D동")):
    return [{"시설": f, "방이름": n, "등급": "D", "파일": "x.pdf"}
            for f in facs for n in names]


def test_남들은_다_있는데_없으면_짚는다():
    """질의서에 폐기물실이 없어서 동선 5장을 못 그린다. **빠뜨린 것일 수 있다.**"""
    cp = P.build_corpus(_big("칭량실", "포장실", "폐기물실"))
    got = P.missing_rooms([_N("칭량실"), _N("포장실")], cp)
    assert [g["빠진 방"] for g in got] == ["폐기물실"]
    assert got[0]["있던 시설"] == "4/4곳"


def test_방을_만들어_넣지_않는다():
    """**짚기만 한다.** 없는 방을 추가하면 없는 방을 그리는 것이 된다."""
    cp = P.build_corpus(_big("칭량실", "폐기물실"))
    got = P.missing_rooms([_N("칭량실")], cp)
    assert "우리가 방을 만들어 넣지는 않는다" in got[0]["판단"]


def test_소수_시설에만_있던_방은_안_짚는다():
    """한두 곳에만 있던 방을 '빠졌다'고 하면 **경고가 잡음이 된다.**"""
    rows = _big("칭량실") + [{"시설": "A동", "방이름": "특수실", "등급": "D",
                            "파일": "x.pdf"}]
    got = P.missing_rooms([_N("칭량실")], P.build_corpus(rows))
    assert [g["빠진 방"] for g in got] == []


def test_시설이_적으면_아예_안_짚는다():
    cp = P.build_corpus(_big("칭량실", "폐기물실", facs=("A동", "B동")))
    assert P.missing_rooms([_N("칭량실")], cp) == []


def test_시설유형을_모른다고_적는다():
    """주사제에 있다고 내용고형제에도 있어야 하는 게 아니다. **헛짚을 수 있다.**"""
    cp = P.build_corpus(_big("칭량실", "폐기물실"))
    got = P.missing_rooms([_N("칭량실")], cp)
    assert "시설 유형 태그가 없어" in got[0]["판단"]


def test_이름_정규화를_거쳐_비교한다():
    """`NC 폐기물실` 과 `폐기물실` 이 남남이면 있는 방을 없다고 한다."""
    cp = P.build_corpus(_big("칭량실", "폐기물실"))
    assert P.missing_rooms([_N("칭량실"), _N("NC 폐기물실")], cp) == []


# --- 인접 관례 (2026-07-31) --------------------------------------------------

def _erow(fac, a, b, conf="높음", kind="door"):
    return {"폴더": f"d:/x/{fac}/dxf", "room_a": a, "room_b": b,
            "신뢰도": conf, "종류": kind}


def test_이웃을_시설수로_센다():
    """행으로 세면 **문이 많은 방 하나가 이긴다.** 등급에서 겪은 것과 같다."""
    rows = [_erow("A동", "칭량실", "전실"), _erow("A동", "칭량실", "전실"),
            _erow("B동", "칭량실", "복도")]
    edges, _ = P.build_edges(rows)
    got = P.neighbours(edges, "칭량실")
    assert {g["이웃"]: g["시설수"] for g in got} == {"전실": 1, "복도": 1}


def test_신뢰도가_낮으면_뺀다():
    """귀속이 틀린 쌍을 넣으면 '이런 방이 붙어 있더라'가 거짓이 된다."""
    edges, drop = P.build_edges([_erow("A동", "칭량실", "전실", conf="낮음")])
    assert edges == [] and drop["신뢰도"] == 1


def test_뺀_건수를_세어_준다():
    """**조용히 사라지면 안 된다.**"""
    rows = [_erow("A동", "칭량실", "칭량실"),
            _erow("A동", "NC구역과 접한 완충구역", "전실")]
    _edges, drop = P.build_edges(rows)
    assert drop["자기자신"] == 1 and drop["이름아님"] == 1


def test_방향을_안_따진다():
    """A-B 와 B-A 는 같은 인접이다. 따로 세면 절반씩 나뉜다."""
    edges, _ = P.build_edges([_erow("A동", "전실", "칭량실"),
                              _erow("B동", "칭량실", "전실")])
    assert P.neighbours(edges, "칭량실")[0]["시설수"] == 2


def test_사슬이_붙은_시설을_센다():
    """`복도-전실-칭량실` 이 실제로 그 순서로 붙나."""
    rows = []
    for f in ("A동", "B동", "C동"):
        rows += [_erow(f, "복도", "전실"), _erow(f, "전실", "칭량실")]
    rows.append(_erow("D동", "복도", "전실"))          # 사슬이 끊긴 시설
    edges, _ = P.build_edges(rows)
    got = P.chain(edges, ["복도", "전실", "칭량실"])
    assert got["시설수"] == 3
    assert got["일부만 맞는 시설"] == {"D동": 1}


def test_사슬이_없으면_없다고_말한다():
    edges, _ = P.build_edges([_erow("A동", "복도", "전실")])
    got = P.chain(edges, ["복도", "칭량실"])
    assert got["시설수"] == 0 and "이 순서를 쓴 시설이 없다" in got["판단"]


def test_가지는_안_본다고_적는다():
    """부분그래프 매칭의 최소판이다. **못 보는 것을 적는다.**"""
    edges, _ = P.build_edges([_erow("A동", "복도", "전실")])
    assert "가지가 갈라지는 모양은 안 본다" in P.chain(edges, ["복도", "전실"])["판단"]


def test_한_방짜리는_사슬이_아니다():
    edges, _ = P.build_edges([_erow("A동", "복도", "전실")])
    assert P.chain(edges, ["복도"])["시설수"] == 0


def test_값_묶음이_통째로_같으면_복사본으로_의심한다():
    """**시설 수로 세는 것만으로는 부족하다.** 환기횟수 범례표가 9번 복사돼 있었다.

    한 번의 결정이 아홉 번 복사된 것을 아홉 표로 세면 관례가 아닌 것이
    가장 강한 관례가 된다.
    """
    rows = []
    for f in ("A동", "B동", "C동"):
        for v in ("7", "22", "600"):
            rows.append({"시설": f, "방이름": f"방{v}", "환기": v, "파일": "x.pdf"})
    rows.append({"시설": "D동", "방이름": "방9", "환기": "9", "파일": "x.pdf"})
    cp = P.build_corpus(rows, value_key="환기", key="ach")
    got = P.copied_sets(cp, "ach")
    assert got and got[0]["시설수"] == 3
    assert got[0]["값 묶음"] == ["22", "600", "7"]
    assert "합치지는 않았다" in got[0]["판단"]


def test_값이_하나뿐인_시설은_복사본이_아니다():
    """값 하나가 같은 건 우연이다. 묶음이어야 복사를 의심한다."""
    rows = [{"시설": f, "방이름": "방", "환기": "22", "파일": "x.pdf"}
            for f in ("A동", "B동", "C동")]
    cp = P.build_corpus(rows, value_key="환기", key="ach")
    assert P.copied_sets(cp, "ach") == []


def test_공백_때문에_같은_방이_갈리지_않는다():
    """`화장실 (여)` 와 `화장실(여)` 가 남남이라 **76회 나온 방이 1곳으로** 세어졌다."""
    assert P.normalize("화장실 (여)") == P.normalize("화장실(여)")
    assert P.normalize("칭량 실") == P.normalize("칭량실")


def test_공백을_지워도_범례_문장은_걸린다():
    """공백을 지우니 `구역의완충구역` 이 통과했다. `\b` 가 한글에선 안 걸린다."""
    assert not P.is_room_name(P.normalize("Grade D구역의 완충구역"))
    assert not P.is_room_name(P.normalize("NC구역과 접한 완충구역"))
    assert P.is_room_name(P.normalize("충전구역 복도"))
