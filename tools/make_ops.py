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


def main():
    cfg = get(CFG)
    url = re.search(r'url:\s*"([^"]+)"', cfg).group(1).rstrip("/")
    key = re.search(r'anonKey:\s*"([^"]+)"', cfg).group(1)
    kst = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    lo = (kst - datetime.timedelta(days=45)).strftime("%Y-%m-%d")
    hi = (kst + datetime.timedelta(days=75)).strftime("%Y-%m-%d")
    q = f"{url}/rest/v1/ops_calendar?select=*&kind=eq.memo&d=gte.{lo}&d=lte.{hi}&order=d"
    rows = json.loads(get(q, {"apikey": key, "Authorization": "Bearer " + key}))
    if not isinstance(rows, list):
        sys.exit("ops_calendar 응답 모양이 다름")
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
