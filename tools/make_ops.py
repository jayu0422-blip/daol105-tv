"""복도 TV 일정 사본(ops.json) 만들기 — Supabase ops_calendar(kind=memo)를 읽어 같은 주소에 둔다.
2026-12-08 원장 「새로고침해도 똑같다」: TV 가 일정 서버에 못 닿을 때 TV 가 이 사본을 읽는다.
쓰기 0(읽기만). 키는 공개 anon 키(config.js 와 같은 값)를 config.js 에서 읽는다."""
import json, re, sys, unicodedata, urllib.request, datetime, hashlib, os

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
# 사람 이름이 학교 · 과목 칸에 손으로 섞여 적힌 줄이 있다(12/26). 아는 낱말로만 된 한글만 남기고, 선생님 칸은 아래 이름만 남긴다.
# 새 학교 · 새 선생님이 생기면 여기에 더한다(빠뜨리면 사본 화면에서 그 낱말만 안 보인다. 실시간 화면은 그대로다).
TEACHERS = {"윤재영", "민귀홍", "김영하", "유용권", "황웅", "임결", "이종민", "이정관", "김재현", "김보현", "장지민"}
SCHOOL = r"(?:미사강변|은가람|미강|미사|윤슬|신평|하남|풍산|청아|세마)(?:중|고)"
SUBJECT = r"(?:국어|영어|수학|통합과학|생명과학|과학)"
# 붙여 쓴 한글 한 덩이가 통째로 아래 가운데 하나여야 남긴다. 낱글자를 이어 붙인 이름이 통과하지 않게 조합은 받지 않는다
WORDS = set("""통합과학 생명과학 고 중 초 예비 예비고 예비중 부 반 미사강변 은가람 미강 미사 윤슬 신평 하남 풍산 청아 세마 물리학 화학 공통수학 공통 미적분 대수 기하 확률과통계 확률과 확률 통계
수능 내신대비 내신 정규반 정규수업 정규 특강 직전 직보 국어직보 보강 추가수업 클리닉 개강 설명회 학교선택설명회 수학정규반 영어정규반 국어정규반 합반 기본 심화
파이널 마지막 역전의 기회 유형 별 문제 총정리 워크북 상시 자습 컨설팅 입시""".split())
KNOWN = re.compile(f"{SCHOOL}|{SUBJECT}")
# 이름에 붙여 적은 줄에서 살려 둘 말: 학교 · 과목 · 세 글자 넘는 말 · 이름 첫머리와 헷갈리지 않는 두 글자 말(「정규」 · 「윤슬」은 이름 앞부분일 수 있어 뺀다)
STUCK = "|".join([SCHOOL, *sorted([w for w in WORDS if len(w) >= 3] + ["국어", "영어", "수학", "과학", "수능", "직보", "특강", "보강", "내신", "개강"], key=len, reverse=True)])
DAYS = re.compile(r"\([월화수목금토일+ ]*(?:합반)?\)")   # 요일은 괄호 안에서만
dropped = 0   # 뺀 낱말 수만 센다(기록도 공개라 낱말은 찍지 않는다)


def known_words(v):
    """아는 낱말로만 된 한글만 남긴다. 숫자 · 영문 한 글자 · 괄호 안 요일 · 기호는 그대로"""
    global dropped
    if v is None:
        return None

    def one(m):
        global dropped
        w = m.group(0)
        if w in WORDS or KNOWN.fullmatch(w):
            return w
        dropped += 1
        a = re.match(STUCK, w)
        rest = w[a.end():] if a else w
        b = next((rest[k:] for k in range(len(rest)) if re.fullmatch(STUCK, rest[k:])), "")   # 가장 긴 뒤쪽 말
        return " ".join(x for x in (a.group(0) if a else "", b) if x)

    def words(part):
        part = re.sub(r"[^\W\d_A-Za-z가-힣]+", "", part)   # 풀어 쓴 자모 · 한자 같은 다른 글자는 뺀다
        return re.sub(r"[A-Za-z]{2,}", lambda m: m.group(0) if m.group(0) == "TEST" else "", re.sub(r"[가-힣]+", one, part))
    v, out, at = unicodedata.normalize("NFC", str(v)), [], 0
    for d in DAYS.finditer(v):
        out += [words(v[at:d.start()]), d.group(0)]
        at = d.end()
    t = "".join(out) + words(v[at:])
    if t == v:
        return v
    return re.sub(r"\s{2,}", " ", re.sub(r"\s+(?=[·,)])", "", t)).strip(" ·,") or None


def known_teachers(v):
    """「가 · 나」 꼴에서 아는 선생님만"""
    global dropped
    if not v:
        return None
    a = [x.strip() for x in re.split(r"[·,/]", unicodedata.normalize("NFC", str(v))) if x.strip()]
    ok = [x for x in a if x in TEACHERS]
    dropped += len(a) - len(ok)
    return " · ".join(ok) or None


def slim(r):
    try:
        b = json.loads(r.get("body") or "{}") or {}
    except ValueError:
        b = {}
    if not isinstance(b, dict) or "k" in b:   # 원장 개인 일정은 값이 비어 있어도 뺀다
        return None
    nb = {k: b[k] for k in KEEP_BODY if k in b}
    nb["memo"] = "전체 휴강" if re.search(r"전체\s*휴강", str(b.get("memo") or "")) else ""
    if "teachers" in nb:
        nb["teachers"] = known_teachers(nb["teachers"])
    base = {k: r.get(k) for k in KEEP}
    base.update(who=known_teachers(base["who"]), school=known_words(base["school"]), grade=known_words(base["grade"]), subjects=known_words(base["subjects"]))
    return {**base, "body": json.dumps(nb, ensure_ascii=False)}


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
    kst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    # 날짜로 자르지 않는다(TV 가 보는 달 앞뒤 범위를 사본이 모두 덮게) — Codex 12/8 R2
    rows = read_all(url, key)
    rows = [s for s in map(slim, rows) if s]
    h = hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    try:
        old = json.load(open(OUT, encoding="utf-8"))
        if old.get("hash") == h:
            print("바뀐 것 없음", len(rows))
            return
        if len(rows) < len(old.get("rows") or []) / 2:
            sys.exit(f"줄이 절반 아래로 줄어 덮지 않음 {len(old['rows'])} → {len(rows)}")   # 서버가 덜 준 날 빈 사본으로 덮지 않게
    except (OSError, ValueError):
        pass
    out = {"at": kst.strftime("%m/%d %H:%M"), "hash": h, "rows": rows}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("씀", len(rows), out["at"], "뺀 낱말", dropped)


if __name__ == "__main__":
    main()
