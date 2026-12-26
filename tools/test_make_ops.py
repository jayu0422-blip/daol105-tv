"""사본 만들기 시험 - 네트워크 0. python tools/test_make_ops.py"""
import json
import os
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ops as M  # noqa: E402

row = lambda body, **k: {"id": "1", "d": "2026-12-26", "kind": "memo", "who": "김영하", "school": "미강고1", "grade": None, "subjects": "국어",
                         "slots": None, "room": "본관1", "student": "비밀", "amount": 5, "updated_by": "비밀", "body": json.dumps(body, ensure_ascii=False), **k}
for v in ("개인", "", None, 0, False):
    assert M.slim(row({"t": "메모", "k": v, "memo": "비밀"})) is None, v
out = M.slim(row({"t": "휴강", "memo": "비밀 메모", "course_id": "c", "hideOnTv": "h", "teachers": "김영하 · 임결", "room": "비밀", "x": "비밀"}))
assert "비밀" not in json.dumps(out, ensure_ascii=False), out
assert json.loads(out["body"]) == {"t": "휴강", "course_id": "c", "hideOnTv": "h", "teachers": "김영하 · 임결", "memo": ""}
assert out["room"] == "본관1" and out["who"] == "김영하"
assert json.loads(M.slim(row({"t": "메모", "memo": "설 전체 휴강 안내"}))["body"])["memo"] == "전체 휴강"
# 학교 · 과목 · 선생님 칸에 섞인 이름은 싣지 않고, 쓰는 말은 그대로 둔다
n = M.slim(row({"t": "직보", "teachers": "김영하 · 홍길동"}, school="윤슬중3 홍길동·미사중3", who="홍길동", subjects="영어 홍길동"))
assert "홍길동" not in json.dumps(n, ensure_ascii=False), n
assert n["school"] == "윤슬중3·미사중3" and n["who"] is None and n["subjects"] == "영어" and json.loads(n["body"])["teachers"] == "김영하"
for v in ("미강고1 · 미강고2", "중3 영어정규반 (화목토) 미강·윤슬·은가람·미사·하남중", "예비 고1 설명회 3 청아고·풍산고", "고1 공통수학1 A(월금)-정규", "중3 내신대비 1:1 (토일) 미사중", "풍산고2 워크북 TEST", "예비고1 학교선택설명회 1부"):
    assert M.known_words(v) == v, (v, M.known_words(v))
# 낱글자를 이어 붙인 이름 · 학교 · 과목에 붙여 적은 이름(지어낸 이름)
for v, want in (("고수일", None), ("금별", None), ("미강고1 고수일", "미강고1"), ("미강고수일", "미강고"), ("미강고홍길동", "미강고"), ("홍길동미강고 영어", "미강고 영어"),
                ("영어홍길동", "영어"), ("미강고1홍길동 직보", "미강고1 직보"), ("중2 (고수일)", "중2 ()"), ("중2 (화수)", "중2 (화수)"),
                ("공통수학홍길동", "공통수학"), ("홍길동공통수학", "공통수학"), ("미사중홍길동영어", "미사중 영어"), ("홍길동정규반", "정규반"), ("홍길동통합과학", "통합과학"), ("생명과학홍길동", "생명과학"), ("정규민", None), ("윤슬기", None),
                (unicodedata.normalize("NFD", "미강고1 홍길동"), "미강고1"), ("미강고1 ㅎㄱㄷ", "미강고1"), ("미강고1 洪吉童", "미강고1"), ("미강고1 Hong", "미강고1")):
    assert M.known_words(v) == want, (v, M.known_words(v))
# 쓰는 낱말과 똑같은 이름 — 정해진 자리가 아니면 뺀다. 자리가 맞는 반 이름은 그대로(12/26)
for v, want in (("미사중3 윤슬", "미사중3"), ("윤슬", None), ("은가람 직보", "직보"), ("미강고1 정규", "미강고1"), ("미강고1 하남", "미강고1"), ("영어 기하", "영어"), ("미강고2 기하", "미강고2"), ("청아 미강고1", "미강고1"),
                ("홍길동미사중영어", "미사중 영어"), ("미사중영어홍길동", "미사중 영어"), ("미사중홍길동영어직보", "미사중 영어 직보"), ("미사중영어", "미사중 영어"), ("홍길동미사중영어김철수", "미사중 영어"),
                ("미사중 영어 - 정규 직보", "미사중 영어 - 직보"), ("미강고1 - 정규", "미강고1 -"), ("- 정규", "-"), ("미사중 (심화)", "미사중 ()"), ("(기본)", "()"), ("미사중 (윤슬)", "미사중 ()"), ("홍길동정규반(심화)", "정규반()"), ("미사중 정규반(심화)", "미사중 정규반()"), ("미강고1 화학홍길동", "미강고1 화학"), ("홍길동물리학", "물리학"), ("홍길동수학- 정규", "수학-"), ("영어 - 정규민", "영어 -"), ("고1 공통수학1 A(월금) 정규", "고1 공통수학1 A(월금)")):
    assert M.known_words(v) == want, (v, M.known_words(v))
for v in ("중3 미강,은가람(월수금+화목토 합반)", "중3 영어정규반 (화목토) 미강·윤슬·은가람중", "26Y 중3 국어(토)- 정규", "고1 공통수학1 B(월금)-정규", "26Y 미사고1 영어 (화)- 정규", "중3 수학 (월수금) - 정규", "고2 수학- 정규",
          "예비고1 수학 정규반(기본)", "수능 영어 마지막 역전의 기회 [ 유형 별 문제 총정리 ]", "미강고1, 2 클리닉", "예비고1 학교선택설명회 2부", "미강중3, 윤슬중3 직보", "풍산고2 워크북 TEST"):
    assert M.known_words(v) == v, (v, M.known_words(v))
for v, want in (("영어 윤슬", "영어"), ("영어 직보", "영어"), ("국어 · 영어", "국어 · 영어"), ("설명회", "설명회"), ("영어정규반", "영어"), ("화학홍길동", "화학"), ("홍길동 영어 정규", "영어"), ("윤슬", None), ("", None), (None, None)):
    assert M.known_subjects(v) == want, (v, M.known_subjects(v))
assert "윤슬" not in json.dumps(M.slim(row({"t": "직보"}, school="미사중3 윤슬", subjects="영어 윤슬", who="윤슬")), ensure_ascii=False)
# 빈 응답 · 못 읽는 사본이면 덮지 않는다
import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "ops.json")
    assert M.refuse([], path) and not M.refuse([1], path)        # 파일이 없는 첫 회는 줄이 있어야 만든다
    for bad in ("", "{", "[]", "{}", '{"rows": null}', '{"rows": "broken"}', '{"rows": {"a": 1, "b": 2}}', '{"rows": [1, 2]}'):
        with open(path, "w", encoding="utf-8") as f:
            f.write(bad)
        assert M.refuse([1] * 500, path), bad
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"rows": [{}] * 100}, f)
    assert M.refuse([1] * 49, path) and not M.refuse([1] * 50, path) and M.refuse([], path)
# 받은 줄이 서버 전체 줄 수와 다르면(100줄 중 50 · 99줄) 쓰지 않는다. 읽는 사이에 바뀐 것이면 다시 읽어 맞춘다
def stops(fn):
    try:
        fn()
    except SystemExit as e:
        return "덮지 않음" in str(e)
    return False
for n in (0, 50, 99, 101):
    assert stops(lambda: M.read_full(lambda: [{}] * n, lambda: 100)), n
assert len(M.read_full(lambda: [{}] * 100, lambda: 100)) == 100
counts = iter([100, 101, 101, 101])
sizes = iter([100, 101])
assert len(M.read_full(lambda: [{}] * next(sizes), lambda: next(counts))) == 101
class Reply:
    def __init__(self, cr): self.headers = {"Content-Range": cr} if cr else {}
    def __enter__(self): return self
    def __exit__(self, *_): return False
assert M.count_all("https://x", "k", lambda req, timeout: Reply("0-0/331")) == 331
assert M.count_all("https://x", "k", lambda req, timeout: Reply("*/0")) == 0
for cr in (None, "0-0/*", ""):
    assert stops(lambda: M.count_all("https://x", "k", lambda req, timeout: Reply(cr))), cr
import urllib.parse as U  # noqa: E402

DB = [{"id": f"{i:05d}", "d": f"2026-{12 - i % 3:02d}-01"} for i in range(2350)]


def server(db, drop_after_first=None):
    calls = []

    def fetch(q, _h):
        p = U.parse_qs(U.urlparse(q).query)
        last = p.get("id", ["gt."])[0][3:]
        out = [r for r in db if r["id"] > last][:min(int(p["limit"][0]), 700)]   # 서버가 더 적게 줘도 다 읽는지
        calls.append(q)
        if len(calls) == 1 and drop_after_first:
            db[:] = [r for r in db if r["id"] not in drop_after_first]           # 읽는 사이에 앞 줄이 지워짐
        return json.dumps(out)
    return fetch


got = M.read_all("http://x", "k", server(list(DB)))
assert got == sorted(DB, key=lambda r: (r["d"], r["id"])) and len(got) == 2350
got = M.read_all("http://x", "k", server(list(DB), {"00003", "00699"}))
assert {r["id"] for r in got} == {r["id"] for r in DB}, "앞 줄이 지워질 때 뒤 줄이 빠짐"
print("사본 만들기 시험 통과")
