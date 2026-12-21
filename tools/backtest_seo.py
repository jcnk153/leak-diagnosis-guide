# -*- coding: utf-8 -*-
"""상위 노출 10가지 기준 백테스트.

실행:
  python3 tools/backtest_seo.py            # 저장소 파일만 검사
  python3 tools/backtest_seo.py --online   # 공개 사이트·외부 채널·중복 사이트까지 검사
  python3 tools/backtest_seo.py --json out.json  # 결과를 JSON 으로도 저장

각 항목은 0~100점으로 계산하고, 기준 미달 항목은 "고칠 것" 목록으로 출력한다.
순위 자체를 측정하는 도구가 아니라, 순위에 영향을 주는 조건을 매번 같은 방식으로 재는 도구다.
"""
import glob
import html
import json
import os
import re
import sys
import urllib.request
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://jcnk153.github.io/leak-diagnosis-guide/"
ONLINE = "--online" in sys.argv
JSON_OUT = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None

NAP = {
    "상호": "올케어24",
    "대표": "장철주",
    "사업자등록번호": "398-51-01117",
    "주소": "경기도 광명시 소하로 190, A동 812호",
    "전화": "0507-1333-5120",
}
OFFICIAL = re.compile(r"https?://[^\s)\"'<>]*(?:\.go\.kr|law\.go\.kr|fss\.or\.kr|easylaw|arisu|kwater\.or\.kr|klac\.or\.kr)[^\s)\"'<>]*")
LEGAL_KW = ("보험", "배상", "보상", "책임", "감면", "세입자", "집주인", "임대", "하자보수", "담보책임", "내용증명", "소송")
FIRST_MIN, FIRST_MAX = 40, 80

report = {}
todo = []


def read(p):
    with open(os.path.join(BASE, p), encoding="utf-8") as f:
        return f.read()


def text_of(h):
    h = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", h)
    h = re.sub(r"<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(h)).strip()


def strip_md(t):
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", t)
    return re.sub(r"[*`>]", "", t).strip()


def sentences(t):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if s.strip()]


def first_sentence(t):
    s = sentences(strip_md(t))
    return s[0] if s else ""


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (backtest)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "ignore")


def score(name, value, detail):
    report[name] = {"score": round(value), "detail": detail}


# ------------------------------------------------------------------ 자료 읽기
md = read("GUIDE_SOURCE.md")
faq_md = re.findall(r"^### Q(\d+)\. (.+?)\n\n(.+?)(?=\n\n### |\n\n---|\Z)", md[md.find("## 10."):], re.S | re.M)
short_answers = re.findall(r"^> \*\*짧은 답\*\*: (.+)$", md, re.M)
faq_json = json.loads(read("leak-faq.json"))["faq"]
region_files = sorted(glob.glob(os.path.join(BASE, "region", "*", "index.html")))
regions = {}
for p in region_files:
    slug = p.split(os.sep)[-2]
    h = open(p, encoding="utf-8").read()
    if "noindex" in h:
        continue
    art = re.search(r"<article>([\s\S]*?)</article>", h)
    regions[slug] = {"html": h, "text": text_of(art.group(1) if art else h)}

# ------------------------------------------------------------------ 1. 검색 등록 준비
sm = read("sitemap.xml")
locs = re.findall(r"<loc>([^<]+)</loc>", sm)
lastmods = set(re.findall(r"<lastmod>([^<]+)</lastmod>", sm))
key_files = glob.glob(os.path.join(BASE, "*.txt"))
has_key = any(re.fullmatch(r"[0-9a-f]{32}\.txt", os.path.basename(k)) for k in key_files)
robots = read("robots.txt")
checks = {
    "sitemap URL 수": len(locs),
    "지역 페이지가 사이트맵에 모두 있음": all(SITE + "region/%s/" % s in locs for s in regions),
    "IndexNow 키 파일": has_key,
    "robots.txt 에 Sitemap": "Sitemap:" in robots,
    "모든 페이지 canonical": all('rel="canonical"' in r["html"] for r in regions.values()),
}
ok = sum(1 for k, v in checks.items() if v and k != "sitemap URL 수")
if ONLINE:
    bad = []
    for u in locs:
        try:
            st, _ = fetch(u)
            if st != 200:
                bad.append(u)
        except Exception:
            bad.append(u)
    checks["공개 URL 응답 오류"] = bad
    ok += 1 if not bad else 0
    score("1. 검색 등록 준비", 100 * ok / 5, checks)
else:
    score("1. 검색 등록 준비", 100 * ok / 4, checks)

# ------------------------------------------------------------------ 2. 실제 검색 질문 / 중복 질문
qs = [strip_md(q) for _, q, _ in faq_md]


def grams(s, n=2):
    s = re.sub(r"[\s?.,·()]", "", s)
    return {s[i:i + n] for i in range(len(s) - n + 1)}


near_dup = []
for i in range(len(qs)):
    for j in range(i + 1, len(qs)):
        a, b = grams(qs[i]), grams(qs[j])
        if a and b and len(a & b) / len(a | b) >= 0.6:
            near_dup.append((qs[i], qs[j]))
q_form = sum(1 for q in qs if q.endswith("?"))
# 실제 검색어(tools/query_set.txt) 중 이 사이트의 한 단원(장·질문·지역 페이지)이 핵심어를 모두 담고 있는 비율
ALIAS = {"아랫집": ["아랫집", "아래집", "아래층"], "아래집": ["아랫집", "아래집", "아래층"], "윗집": ["윗집", "위층", "위집"],
         "수도세": ["수도세", "수도요금"], "수도요금": ["수도요금", "수도세"], "찾는법": ["찾는", "확인"], "찾는": ["찾는", "확인"],
         "확인법": ["확인"], "처리": ["처리", "청구", "접수"], "보험처리": ["보험"], "감면방법": ["감면"], "도배범위": ["도배"], "하자보수기간": ["하자"], "누수책임": ["책임"], "누수로인한": ["누수"], "공사후": ["공사"], "동파방지": ["동파"], "방지": ["방지", "막", "예방"], "제거비용": ["제거"], "누수공사": ["공사"], "코킹": ["코킹", "실리콘"], "전세집": ["전세", "세입자"], "보상": ["보상", "배상"]}
GENERIC = {"누수", "누수탐지", "방법", "어떻게", "하는법", "업체"}
units = [sec for sec in re.split(r"\n(?=#{2,3} )", md)] + [r["text"] for r in regions.values()]
units = [strip_md(u) for u in units]
qset = [l.strip() for l in read("tools/query_set.txt").splitlines() if l.strip() and not l.startswith("#")] \
    if os.path.exists(os.path.join(BASE, "tools", "query_set.txt")) else []


def covered(q):
    toks = [t for t in re.split(r"\s+", q.replace("누수탐지", "누수 탐지")) if t and t not in GENERIC]
    if not toks:
        return True
    for u in units:
        if all(any(a in u for a in ALIAS.get(t, [t, t[:-1] if len(t) >= 3 else t])) for t in toks):
            return True
    return False


unc = [q for q in qset if not covered(q)]
cov = 1 - len(unc) / max(len(qset), 1)
score("2. 질문형 FAQ", 50 * (q_form / max(len(qs), 1)) + 50 * cov - 10 * len(near_dup),
      {"FAQ 수": len(qs), "질문형 제목 비율": "%d/%d" % (q_form, len(qs)), "뜻이 겹치는 질문": near_dup,
       "실제 검색어 적중": "%d/%d" % (len(qset) - len(unc), len(qset)), "답이 없는 검색어": unc})
if unc:
    todo.append("답이 없는 실제 검색어 %d개 (질문형 FAQ 후보)" % len(unc))
if near_dup:
    todo.append("뜻이 겹치는 질문 정리: %s" % near_dup)

# ------------------------------------------------------------------ 3. 첫 문장 결론 40~80자
items = [("README Q%s" % n, a) for n, _, a in faq_md] + [("짧은 답 %d" % (i + 1), a) for i, a in enumerate(short_answers)]
region_faq = []
for slug, r in regions.items():
    for m in re.finditer(r'"@type": "Question",\s*"name": "([^"]+)",\s*"acceptedAnswer": \{\s*"@type": "Answer",\s*"text": "([^"]+)"', r["html"]):
        region_faq.append(("%s: %s" % (slug, m.group(1)), m.group(2)))
out_root = [(k, len(first_sentence(a)), first_sentence(a)) for k, a in items
            if not FIRST_MIN <= len(first_sentence(a)) <= FIRST_MAX]
out_reg = [(k, len(first_sentence(a))) for k, a in region_faq if not FIRST_MIN <= len(first_sentence(a)) <= FIRST_MAX]
r_root = 1 - len(out_root) / max(len(items), 1)
r_reg = 1 - len(out_reg) / max(len(region_faq), 1)
score("3. 첫 문장 결론(40~80자)", 100 * (0.6 * r_root + 0.4 * r_reg),
      {"루트 답변 기준 충족": "%d/%d" % (len(items) - len(out_root), len(items)),
       "지역 FAQ 기준 충족": "%d/%d" % (len(region_faq) - len(out_reg), len(region_faq)),
       "루트 기준 밖": out_root[:40]})
if out_root:
    todo.append("루트 답변 첫 문장 길이 조정 %d건" % len(out_root))

# ------------------------------------------------------------------ 4. 실제 현장 기록
cases_dir = os.path.join(BASE, "tools", "cases")
cases = []
if os.path.isdir(cases_dir):
    for p in glob.glob(os.path.join(cases_dir, "*.json")):
        if os.path.basename(p).startswith("TEMPLATE"):
            continue
        try:
            c = json.load(open(p, encoding="utf-8"))
            # build_cases.py NEED 와 같게: 장비·수리 후 확인은 시트에 없으면 빼고 공개한다(2026-12-16 결정 D)
            need = ("date", "district", "region_slug", "symptom", "cause", "action", "consent")
            if all(c.get(k) for k in need) and c.get("consent") is True:
                cases.append(os.path.basename(p))
        except Exception:
            pass
score("4. 실제 현장 기록", min(100, len(cases) * 10), {"공개 가능한 현장 기록 수(목표 10건)": len(cases)})
if not cases:
    todo.append("고객 동의를 받은 실제 현장 기록이 0건 (사용자 자료 필요)")

# ------------------------------------------------------------------ 5. 업체 정보 일치(저장소 안)
public = ["GUIDE_SOURCE.md", "index.html", "llms.txt", "leak-faq.json", "region/index.html"] + \
    [os.path.relpath(p, BASE) for p in region_files]
nap_bad = []
for p in public:
    t = read(p)
    for ph in set(re.findall(r"01[016789]-\d{3,4}-\d{4}", t)):
        if ph != NAP["전화"]:
            nap_bad.append((p, "다른 전화번호 " + ph))
    for bz in set(re.findall(r"\b\d{3}-\d{2}-\d{5}\b", t)):
        if bz != NAP["사업자등록번호"]:
            nap_bad.append((p, "다른 사업자번호 " + bz))
    for m in re.finditer(r"소하로 190[^\n<\"]{0,30}", t):
        if not re.match(r"소하로 190, A동 812호(?![(（])", m.group(0)):
            nap_bad.append((p, "주소 표기 다름: " + m.group(0)))
    if any(x in t for x in ("하이클린누수", "누수탑", "강은교", "311-76-00429", "010-8663-5120", "광명G타워")):
        nap_bad.append((p, "옛 상호/다른 업체 표기"))
ext = {}
if ONLINE:
    targets = {
        "allcare-24.com": "https://allcare-24.com/",
        "네이버 블로그(allcare2424)": "https://blog.naver.com/PostList.naver?blogId=allcare2424",
        "유튜브(@allcare24nusu)": "https://www.youtube.com/@allcare24nusu/about",
    }
    for name, url in targets.items():
        try:
            _, body = fetch(url)
            t = text_of(body) + " " + body
            ext[name] = {
                "전화 일치": NAP["전화"] in t or NAP["전화"].replace("-", "") in t,
                "사업자번호 표기": NAP["사업자등록번호"] in t,
                "주소 정확히 일치": NAP["주소"] in t,
                "가이드로 링크": "jcnk153.github.io/leak-diagnosis-guide" in body,
                "옛 정보": [x for x in ("010-8663-5120", "311-76-00429", "금낭화로", "하이클린누수") if x in t],
            }
        except Exception as e:
            ext[name] = {"오류": str(e)[:80]}
inner = 100 if not nap_bad else max(0, 100 - 10 * len(nap_bad))
if ext:
    ext_ok = [v.get("전화 일치") and v.get("사업자번호 표기") and v.get("주소 정확히 일치") and not v.get("옛 정보")
              for v in ext.values() if "오류" not in v]
    outer = 100 * sum(ext_ok) / max(len(ext_ok), 1)
    score("5. 업체 정보 일치", 0.5 * inner + 0.5 * outer, {"저장소 안 불일치": nap_bad, "외부 채널": ext})
else:
    score("5. 업체 정보 일치", inner, {"저장소 안 불일치": nap_bad, "외부 채널": "--online 에서 검사"})
for p, why in nap_bad:
    todo.append("업체 정보 수정: %s (%s)" % (p, why))

# ------------------------------------------------------------------ 6. 공식 출처 링크
need_src = [(n, q, a) for n, q, a in faq_md if any(k in q + a for k in LEGAL_KW)]
no_src = [(n, strip_md(q)) for n, q, a in need_src if not OFFICIAL.search(a)]
score("6. 공식 출처 링크", 100 * (1 - len(no_src) / max(len(need_src), 1)),
      {"법률·보험·요금 관련 답": len(need_src), "공식 출처 없음": no_src})
if no_src:
    todo.append("공식 출처 없는 법률·보험·요금 답 %d건" % len(no_src))

# ------------------------------------------------------------------ 7. 바깥에서 오는 링크
if ONLINE and ext:
    linked = [k for k, v in ext.items() if v.get("가이드로 링크")]
    score("7. 외부 채널에서 오는 링크", 100 * len(linked) / max(len(ext), 1), {"가이드로 링크한 채널": linked, "검사 채널": list(ext)})
else:
    score("7. 외부 채널에서 오는 링크", 0, "--online 에서 검사")

# ------------------------------------------------------------------ 8. 중복 사이트(allcare24-leak-qa)
my_sents = set()
for t in [text_of(read("index.html"))] + [r["text"] for r in regions.values()]:
    my_sents |= {s for s in sentences(t) if len(s) >= 25}
if ONLINE:
    try:
        _, osm = fetch("https://jcnk153.github.io/allcare24-leak-qa/sitemap.xml")
        olocs = re.findall(r"<loc>([^<]+)</loc>", osm)
        shared, total = 0, 0
        for u in olocs:
            try:
                _, b = fetch(u)
            except Exception:
                continue
            ss = {s for s in sentences(text_of(b)) if len(s) >= 25}
            total += len(ss)
            shared += len(ss & my_sents)
        ratio = shared / max(total, 1)
        score("8. 중복 사이트", 100 * (1 - min(1, ratio * 3)),
              {"allcare24-leak-qa 페이지 수": len(olocs), "이 가이드와 같은 문장 비율": "%.1f%%" % (100 * ratio)})
        if ratio > 0.05:
            todo.append("allcare24-leak-qa 와 같은 문장 %.1f%% (정리 방식 결정 필요)" % (100 * ratio))
    except Exception as e:
        score("8. 중복 사이트", 0, "검사 실패: %s" % e)
else:
    score("8. 중복 사이트", 0, "--online 에서 검사")

# ------------------------------------------------------------------ 9. 지역 페이지 차별화
sent_count = Counter()
page_sents = {}
for slug, r in regions.items():
    ss = set(s for s in sentences(re.sub(r"(서울|경기|인천)?\s?\S+(구|시|군)", "", r["text"])) if len(s) >= 20)
    page_sents[slug] = ss
    sent_count.update(ss)
uniq = {slug: sum(1 for s in ss if sent_count[s] == 1) / max(len(ss), 1) for slug, ss in page_sents.items()}
avg_uniq = sum(uniq.values()) / max(len(uniq), 1)
low = sorted(uniq.items(), key=lambda x: x[1])[:10]
local_data = sum(1 for r in regions.values() if 'id="water"' in r["html"])
score("9. 지역 페이지 차별화", 100 * (0.7 * avg_uniq + 0.3 * local_data / max(len(regions), 1)),
      {"지역 페이지": len(regions), "페이지 고유 문장 비율(평균)": "%.1f%%" % (100 * avg_uniq),
       "고유 비율 낮은 페이지": [(s, "%.0f%%" % (100 * v)) for s, v in low],
       "지역 공공자료(관할 수도사업소) 들어간 페이지": local_data})

# ------------------------------------------------------------------ 10. 성과 측정 준비
perf = os.path.exists(os.path.join(BASE, "tools", "performance_log.md"))
score("10. 성과 측정", 100 if perf else 0, {"tools/performance_log.md 기록": perf})

# ------------------------------------------------------------------ 출력
total = sum(v["score"] for v in report.values()) / len(report)
print("== 상위 노출 10가지 백테스트 (%s) ==" % ("온라인 포함" if ONLINE else "저장소만"))
for k, v in report.items():
    print("%-22s %3d점" % (k, max(0, v["score"])))
print("평균 %.1f점" % total)
print("\n== 세부 ==")
for k, v in report.items():
    print("-", k, json.dumps(v["detail"], ensure_ascii=False)[:1500])
print("\n== 고칠 것 ==")
for t in todo:
    print("-", t)
if JSON_OUT:
    json.dump({"items": report, "average": total, "todo": todo}, open(JSON_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
