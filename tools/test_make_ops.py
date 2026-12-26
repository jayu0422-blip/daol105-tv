"""사본 만들기 시험 - 네트워크 0. python tools/test_make_ops.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ops as M  # noqa: E402

row = lambda body, **k: {"id": "1", "d": "2026-12-26", "kind": "memo", "who": "가", "school": "나", "grade": None, "subjects": "국어",
                         "slots": None, "room": "본관1", "student": "비밀", "amount": 5, "updated_by": "비밀", "body": json.dumps(body, ensure_ascii=False), **k}
for v in ("개인", "", None, 0, False):
    assert M.slim(row({"t": "메모", "k": v, "memo": "비밀"})) is None, v
out = M.slim(row({"t": "휴강", "memo": "비밀 메모", "course_id": "c", "hideOnTv": "h", "teachers": "가 · 나", "room": "비밀", "x": "비밀"}))
assert "비밀" not in json.dumps(out, ensure_ascii=False), out
assert json.loads(out["body"]) == {"t": "휴강", "course_id": "c", "hideOnTv": "h", "teachers": "가 · 나", "memo": ""}
assert out["room"] == "본관1" and out["who"] == "가"
assert json.loads(M.slim(row({"t": "메모", "memo": "설 전체 휴강 안내"}))["body"])["memo"] == "전체 휴강"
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
