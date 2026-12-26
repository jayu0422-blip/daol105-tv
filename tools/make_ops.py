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
# 붙여 쓴 한글 한 덩이가 통째로 아래 가운데 하나여야 남긴다. 낱글자를 이어 붙인 이름이 통과하지 않게 조합은 받지 않는다.
# 사람 이름일 수도 있는 말(윤슬 · 은가람 · 정규 · 기하 …)은 여기 넣지 않고 아래 PLACE 의 정해진 자리에서만 남긴다
WORDS = set("""통합과학 생명과학 고 중 초 예비 예비고 예비중 부 반 물리학 화학 공통수학 미적분 확률과통계
수능 내신대비 정규반 정규수업 특강 직전 직보 국어직보 보강 추가수업 클리닉 설명회 학교선택설명회 수학정규반 영어정규반 국어정규반 합반
파이널 총정리 워크북 상시 자습 컨설팅 입시 개강""".split())
SUBJECT_WORDS = {"국어", "영어", "수학", "과학", "통합과학", "생명과학", "물리학", "화학", "공통수학", "미적분", "확률과통계", "설명회"}   # 과목 칸은 이것만
KNOWN = re.compile(f"{SCHOOL}|{SUBJECT}")
# 다른 말에 붙여 적은 줄에서 살려 둘 말: 학교 · 과목 · 세 글자 넘는 말 · 이름 첫머리와 헷갈리지 않는 두 글자 말
STUCK = "|".join([SCHOOL, *sorted({w for w in WORDS if len(w) >= 3} | SUBJECT_WORDS | {"수능", "직보", "특강", "보강"}, key=len, reverse=True)])
AREA = r"(?:미사강변|은가람|미강|미사|윤슬|신평|하남|풍산|청아|세마)"
# 자리가 정해진 말 — 이 꼴일 때만 그대로 둔다
PLACE = re.compile("|".join([
    r"\([월화수목금토일+ ]*(?:합반)?\)",                                   # 괄호 안 요일
    rf"(?<![가-힣]){AREA}(?:\s*[·,]\s*{AREA})+(?:중|고)?(?![가-힣])",     # 학교 앞이름을 둘 넘게 이어 적은 것(「미강·윤슬·하남중」)
    r"(?<![가-힣])(?:국어|영어|수학|과학|공통수학)\d?(?: [A-Z])?\s?(?:\([월화수목금토일 ]+\))?\s?-\s?정규\s*$",   # 「과목 (요일) - 정규」 · 「공통수학1 B(월금)-정규」로 칸이 끝날 때만
    r"(?<![가-힣])정규반\((?:기본|심화)\)\s*$",                             # 「정규반(기본)」으로 칸이 끝날 때만
    r"마지막 역전의 기회 \[ 유형 별 문제 총정리 \]",
]))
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
        return " ".join(re.findall(STUCK, w))   # 붙여 쓴 덩이 어디에 있든 아는 말만 차례로 줍고 나머지(이름)는 버린다

    def words(part):
        part = re.sub(r"[^\W\d_A-Za-z가-힣]+", "", part)   # 풀어 쓴 자모 · 한자 같은 다른 글자는 뺀다
        return re.sub(r"[A-Za-z]{2,}", lambda m: m.group(0) if m.group(0) == "TEST" else "", re.sub(r"[가-힣]+", one, part))
    v, out, at = unicodedata.normalize("NFC", str(v)), [], 0
    for d in PLACE.finditer(v):
        out += [words(v[at:d.start()]), d.group(0)]
        at = d.end()
    t = "".join(out) + words(v[at:])
    if t == v:
        return v
    return re.sub(r"\s{2,}", " ", re.sub(r"\s+(?=[·,)])", "", t)).strip(" ·,") or None


def known_subjects(v):
    """과목 칸은 과목 이름만 골라 적는다 — 그 밖의 말은 쓰는 낱말이어도 뺀다(「영어 윤슬」의 윤슬, 「영어정규반」의 정규반)"""
    global dropped
    if not v:
        return None
    v = unicodedata.normalize("NFC", str(v))
    if v in SUBJECT_WORDS:
        return v
    dropped += 1
    return " · ".join(dict.fromkeys(re.findall("|".join(sorted(SUBJECT_WORDS, key=len, reverse=True)), v))) or None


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
    base.update(who=known_teachers(base["who"]), school=known_words(base["school"]), grade=known_words(base["grade"]), subjects=known_subjects(base["subjects"]))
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


def count_all(url, key, opener=urllib.request.urlopen):
    """서버가 가진 줄 수 — 다 받았는지 맞춰 본다"""
    q = f"{url}/rest/v1/ops_calendar?select=id&kind=eq.memo&limit=1"
    req = urllib.request.Request(q, headers={"apikey": key, "Authorization": "Bearer " + key, "Prefer": "count=exact"})
    with opener(req, timeout=30) as r:
        m = re.fullmatch(r"[^/]*/(\d+)", r.headers.get("Content-Range") or "")
    if not m:
        sys.exit("서버의 전체 줄 수를 못 읽어 덮지 않음")
    return int(m.group(1))


def read_full(read, count, tries=3):
    """받은 줄 수가 서버의 전체 줄 수와 같을 때만 쓴다. 읽는 사이에 줄이 늘거나 줄 수 있어 세 번까지 다시 읽는다"""
    for _ in range(tries):
        before, rows, after = count(), read(), count()
        if before == len(rows) == after:
            return rows
    sys.exit(f"받은 줄 {len(rows)} · 서버 전체 {after} 가 달라 덮지 않음")


def refuse(rows, path):
    """사본을 덮으면 안 되는 까닭. 없으면 "" """
    if not rows:
        return "받은 줄이 0이라 덮지 않음"
    if not os.path.exists(path):
        return ""   # 처음 만드는 때
    try:
        with open(path, encoding="utf-8") as f:
            old = json.load(f)["rows"]
        if not isinstance(old, list) or not all(isinstance(r, dict) for r in old):
            raise ValueError
        n = len(old)
    except (OSError, ValueError, KeyError, TypeError):
        return "지금 사본을 못 읽어 덮지 않음 — 사본을 먼저 살펴볼 것"
    return f"줄이 절반 아래로 줄어 덮지 않음 {n} → {len(rows)}" if len(rows) < n / 2 else ""


def main():
    cfg = get(CFG)
    url = re.search(r'url:\s*"([^"]+)"', cfg).group(1).rstrip("/")
    key = re.search(r'anonKey:\s*"([^"]+)"', cfg).group(1)
    kst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    # 날짜로 자르지 않는다(TV 가 보는 달 앞뒤 범위를 사본이 모두 덮게) — Codex 12/8 R2
    rows = read_full(lambda: read_all(url, key), lambda: count_all(url, key))
    rows = [s for s in map(slim, rows) if s]
    h = hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    why = refuse(rows, OUT)
    if why:
        sys.exit(why)   # 서버가 덜 준 날 · 지금 사본을 못 읽는 날 덮지 않게
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            if json.load(f).get("hash") == h:
                print("바뀐 것 없음", len(rows))
                return
    out = {"at": kst.strftime("%m/%d %H:%M"), "hash": h, "rows": rows}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("씀", len(rows), out["at"], "뺀 낱말", dropped)


if __name__ == "__main__":
    main()
