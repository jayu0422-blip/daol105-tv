"""복도 TV 일정 사본(ops.json) 만들기 — Supabase ops_calendar(kind=memo)를 읽어 같은 주소에 둔다.
2026-12-08 원장 「새로고침해도 똑같다」: TV 가 일정 서버에 못 닿을 때 TV 가 이 사본을 읽는다.
쓰기 0(읽기만). 키는 공개 anon 키(config.js 와 같은 값)를 config.js 에서 읽는다."""
import json, re, sys, urllib.request, datetime, hashlib, os

CFG = "https://jayu0422-blip.github.io/daol-timetable/config.js"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ops.json")


def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


# 이 저장소는 공개라 사본에는 TV 가 그리는 데 쓰는 칸만 담는다(12/26) — 내부 메모 글 · 원장 개인 일정 · 학생 · 금액 칸은 싣지 않는다
KEEP = ("id", "d", "kind", "who", "school", "grade", "subjects", "slots", "room")
KEEP_BODY = ("t", "course_id", "hideOnTv", "teachers")
PAGE = 1000


def slim(r):
    try:
        b = json.loads(r.get("body") or "{}") or {}
    except ValueError:
        b = {}
    if not isinstance(b, dict) or "k" in b:   # 원장 개인 일정은 값이 비어 있어도 뺀다
        return None
    nb = {k: b[k] for k in KEEP_BODY if k in b}
    nb["memo"] = "전체 휴강" if re.search(r"전체\s*휴강", str(b.get("memo") or "")) else ""
    return {**{k: r.get(k) for k in KEEP}, "body": json.dumps(nb, ensure_ascii=False)}


def read_all(url, key, fetch=get):
    """서버가 한 번에 주는 줄 수가 정해져 있어 빈 쪽이 나올 때까지 이어 읽는다.
    줄 번호(id) 다음부터 읽으므로 읽는 사이에 앞 줄이 지워져도 뒤 줄이 빠지지 않는다."""
    rows, last = [], ""
    while True:
        q = f"{url}/rest/v1/ops_calendar?select=*&kind=eq.memo&order=id&limit={PAGE}" + (f"&id=gt.{last}" if last else "")
        part = json.loads(fetch(q, {"apikey": key, "Authorization": "Bearer " + key}))
        if not isinstance(part, list):
            sys.exit("ops_calendar 응답 모양이 다름")
        if not part:
            return sorted(rows, key=lambda r: (str(r.get("d")), str(r.get("id"))))
        rows += part
        last = part[-1]["id"]


def main():
    cfg = get(CFG)
    url = re.search(r'url:\s*"([^"]+)"', cfg).group(1).rstrip("/")
    key = re.search(r'anonKey:\s*"([^"]+)"', cfg).group(1)
    kst = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    # 날짜로 자르지 않는다(TV 가 보는 달 앞뒤 범위를 사본이 모두 덮게) — Codex 12/8 R2
    rows = read_all(url, key)
    rows = [s for s in map(slim, rows) if s]
    h = hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    try:
        old = json.load(open(OUT, encoding="utf-8"))
        if old.get("hash") == h:
            print("바뀐 것 없음", len(rows))
            return
    except Exception:
        pass
    out = {"at": kst.strftime("%m/%d %H:%M"), "hash": h, "rows": rows}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("씀", len(rows), out["at"])


if __name__ == "__main__":
    main()
