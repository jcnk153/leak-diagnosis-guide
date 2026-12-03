# -*- coding: utf-8 -*-
"""구글·빙 검색 크롤러와 AI 크롤러 기술 점검(백테스트).

실행:
  python3 tools/crawler_audit.py              # 저장소 파일만
  python3 tools/crawler_audit.py --online     # 공개 사이트·사이트 루트·크롤러별 접속까지
  python3 tools/crawler_audit.py --online --json out.json

항목마다 통과/미달을 내고, 미달은 "고칠 것"으로 모은다. 점수는 통과 비율(0~100).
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
ROOT = "https://jcnk153.github.io/"
ONLINE = "--online" in sys.argv
JSON_OUT = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
BOTS = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "Yeti(네이버)": "Mozilla/5.0 (compatible; Yeti/1.1; +https://naver.me/spd)",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; GPTBot/1.2; +https://openai.com/gptbot)",
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
    "Applebot": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.1.1 Safari/605.1.15 (Applebot/0.1)",
}
AI_ROBOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "PerplexityBot", "Google-Extended", "Applebot-Extended", "Bingbot", "Yeti"]

results = []  # (group, name, ok, detail)


def check(group, name, ok, detail=""):
    results.append((group, name, bool(ok), detail))


def fetch(url, ua="Mozilla/5.0 (audit)", timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "ignore"), dict(r.headers)


def read(p):
    return open(os.path.join(BASE, p), encoding="utf-8").read()


def text_of(h):
    h = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def lds(h):
    out = []
    for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', h, re.S):
        try:
            d = json.loads(m)
        except Exception:
            out.append(None)
            continue
        out.extend(d.get("@graph", [d]) if isinstance(d, dict) else d)
    return out


def types(n):
    t = n.get("@type", []) if n else []
    return t if isinstance(t, list) else [t]


# ------------------------------------------------------------------ 페이지 모으기
pages = {}
for p in ["index.html", "region/index.html"] + sorted(glob.glob(os.path.join(BASE, "region", "*", "index.html"))) + \
        sorted(glob.glob(os.path.join(BASE, "cases", "**", "index.html"), recursive=True)):
    rel = os.path.relpath(p, BASE) if os.path.isabs(p) else p
    url = SITE + rel[:-len("index.html")]
    h = read(rel)
    pages[url] = {"rel": rel, "html": h, "noindex": bool(re.search(r'name="robots"[^>]*noindex', h))}
indexable = {u: p for u, p in pages.items() if not p["noindex"]}

# ------------------------------------------------------------------ A. 검색 크롤러(구글·빙·네이버)
G = "A. 검색 크롤러"
sm = read("sitemap.xml")
locs = re.findall(r"<loc>([^<]+)</loc>", sm)
html_locs = [u for u in locs if u.endswith("/")]
check(G, "사이트맵에 색인 대상 페이지가 모두 있음", set(indexable) <= set(locs), sorted(set(indexable) - set(locs))[:10])
check(G, "사이트맵에 noindex·없는 페이지가 없음", all(u in indexable for u in html_locs), [u for u in html_locs if u not in indexable][:10])
check(G, "사이트맵 lastmod 형식", all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", x) for x in re.findall(r"<lastmod>([^<]+)</lastmod>", sm)))
titles, descs = Counter(), Counter()
bad_title, bad_desc, bad_h1, bad_canon, bad_meta, bad_alt, heavy, thin, no_date = [], [], [], [], [], [], [], [], []
for u, p in indexable.items():
    h = p["html"]
    t = (re.search(r"<title>(.*?)</title>", h, re.S) or [None, ""])[1].strip()
    d = (re.search(r'<meta name="description" content="([^"]*)"', h) or [None, ""])[1]
    titles[t] += 1
    descs[d] += 1
    if not 20 <= len(html.unescape(t)) <= 60:
        bad_title.append((p["rel"], len(t)))
    if not 50 <= len(html.unescape(d)) <= 160:
        bad_desc.append((p["rel"], len(d)))
    if h.count("<h1") != 1:
        bad_h1.append(p["rel"])
    c = re.search(r'<link rel="canonical" href="([^"]+)"', h)
    if not c or c.group(1) != u:
        bad_canon.append((p["rel"], c.group(1) if c else None))
    for key in ('lang="ko"', 'name="viewport"', 'property="og:title"', 'property="og:description"', 'property="og:image"', 'property="og:url"'):
        if key not in h:
            bad_meta.append((p["rel"], key))
    for img in re.findall(r"<img\b[^>]*>", h):
        if 'alt="' not in img or 'alt=""' in img:
            bad_alt.append(p["rel"])
    if len(h.encode("utf-8")) > 400_000:
        heavy.append((p["rel"], len(h.encode("utf-8"))))
    if len(text_of(h)) < 1500:
        thin.append((p["rel"], len(text_of(h))))
    if not re.search(r"(최근 업데이트|확인일|업데이트)[:\s]*20\d\d-\d\d-\d\d", text_of(h)):
        no_date.append(p["rel"])
check(G, "제목 20~60자", not bad_title, bad_title[:10])
check(G, "설명 50~160자", not bad_desc, bad_desc[:10])
check(G, "제목 중복 없음", all(v == 1 for v in titles.values()), [k for k, v in titles.items() if v > 1][:5])
check(G, "설명 중복 없음", all(v == 1 for v in descs.values()), [k[:40] for k, v in descs.items() if v > 1][:5])
check(G, "H1 정확히 1개", not bad_h1, bad_h1[:10])
check(G, "canonical 이 자기 주소", not bad_canon, bad_canon[:10])
check(G, "lang·viewport·Open Graph 4종", not bad_meta, bad_meta[:10])
check(G, "이미지 alt", not bad_alt, sorted(set(bad_alt))[:10])
check(G, "페이지 크기 400KB 이하", not heavy, heavy[:5])
check(G, "본문 텍스트 1,500자 이상(JS 없이 읽힘)", not thin, thin[:10])
check(G, "본문에 업데이트·확인 날짜 표시", not no_date, no_date[:10])
# 내부 링크
broken = []
for u, p in indexable.items():
    for href in re.findall(r'href="([^"#?]+)"', p["html"]):
        if href.startswith(("http", "tel:", "mailto:")) and not href.startswith(SITE):
            continue
        full = href if href.startswith("http") else urllib.request.urljoin(u, href)
        if full.startswith(SITE):
            relp = full[len(SITE):]
            target = os.path.join(BASE, relp, "index.html") if relp.endswith("/") or relp == "" else os.path.join(BASE, relp)
            if not os.path.exists(target):
                broken.append((p["rel"], href))
check(G, "깨진 내부 링크 없음", not broken, broken[:10])
root_links = set(urllib.request.urljoin(SITE, h) for h in re.findall(r'href="([^"#]+)"', pages[SITE]["html"]))
orphan = [u for u in indexable if u != SITE and u not in root_links and
          not any(u in set(urllib.request.urljoin(x, h) for h in re.findall(r'href="([^"#]+)"', pages[x]["html"])) for x in (SITE + "region/",) if x in pages)]
check(G, "모든 페이지가 첫 화면에서 2번 클릭 안에 닿음", not orphan, orphan[:10])

# ------------------------------------------------------------------ B. 구조화 데이터(구글 리치 결과 기준)
S = "B. 구조화 데이터"
parse_fail = [p["rel"] for p in indexable.values() if None in lds(p["html"])]
check(S, "JSON-LD 모두 파싱됨", not parse_fail, parse_fail[:5])
org = next((n for n in lds(pages[SITE]["html"]) if n and "LocalBusiness" in types(n)), {}) or {}
for k in ("name", "address", "telephone", "url", "image", "logo", "priceRange", "sameAs", "areaServed"):
    check(S, "LocalBusiness.%s" % k, bool(org.get(k)), "")
no_bc = [p["rel"] for u, p in indexable.items() if "/region/" in u and not any("BreadcrumbList" in types(n) for n in lds(p["html"]) if n)]
check(S, "지역 페이지 BreadcrumbList", not no_bc, no_bc[:5])
faq_bad = []
for p in indexable.values():
    for n in lds(p["html"]):
        if n and "FAQPage" in types(n):
            for q in n.get("mainEntity", []):
                if not q.get("name") or not q.get("acceptedAnswer", {}).get("text"):
                    faq_bad.append(p["rel"])
check(S, "FAQPage 질문·답 모두 채움", not faq_bad, sorted(set(faq_bad))[:5])
wp_date = [p["rel"] for p in indexable.values() if not any(n and "WebPage" in types(n) and n.get("dateModified") for n in lds(p["html"]))]
check(S, "WebPage.dateModified", not wp_date, wp_date[:5])

# ------------------------------------------------------------------ C. AI 크롤러·AI 검색
A = "C. AI 검색"
llms = read("llms.txt")
check(A, "가이드 llms.txt 첫 줄 제목·요약(>) 형식", llms.startswith("# ") and "\n> " in llms[:600])
check(A, "가이드 llms-full.txt (본문 전체 마크다운)", os.path.exists(os.path.join(BASE, "llms-full.txt")))
check(A, "leak-faq.json 이 유효한 JSON", isinstance(json.loads(read("leak-faq.json")), dict))
heads = pages[SITE]["html"].split("</head>")[0]
check(A, "첫 화면 head 에 llms.txt·JSON 데이터 안내 링크", "llms.txt" in heads and "leak-faq.json" in heads)
faq_ids = len(re.findall(r'<h3 id="q\d+-', pages[SITE]["html"]))
check(A, "질문마다 고정 주소(#q번호)", faq_ids >= 40, faq_ids)

if ONLINE:
    for name, url in (("루트 robots.txt", ROOT + "robots.txt"), ("루트 sitemap.xml", ROOT + "sitemap.xml"), ("루트 llms.txt", ROOT + "llms.txt")):
        try:
            st, body, _ = fetch(url + "?v=audit")
            check(G if "llms" not in name else A, name + " 응답 200", st == 200, "")
            if name == "루트 robots.txt":
                dis = re.findall(r"(?im)^disallow:\s*(\S+)", body)
                check(G, "루트 robots.txt 차단 규칙 없음", not dis, dis)
                check(G, "루트 robots.txt 에 Sitemap", "Sitemap:" in body, "")
                missing = [b for b in AI_ROBOTS if not re.search(r"(?im)^user-agent:\s*%s\s*$" % re.escape(b), body)]
                check(A, "루트 robots.txt 에 AI 크롤러 명시 허용", not missing, missing)
        except Exception as e:
            check(G if "llms" not in name else A, name + " 응답 200", False, str(e)[:60])
    for bot, ua in BOTS.items():
        try:
            st, body, hd = fetch(SITE + "region/gangnam/", ua)
            check(A if bot not in ("Googlebot", "Bingbot", "Yeti(네이버)") else G, "%s 접속 200·본문 수신" % bot, st == 200 and "누수" in body, "")
        except Exception as e:
            check(A if bot not in ("Googlebot", "Bingbot", "Yeti(네이버)") else G, "%s 접속 200·본문 수신" % bot, False, str(e)[:60])
    bad_live = []
    for u in locs:
        try:
            st, body, _ = fetch(u + ("&" if "?" in u else "?") + "v=audit")
            if st != 200 or (u.endswith("/") and 'name="robots" content="noindex' in body):
                bad_live.append(u)
        except Exception:
            bad_live.append(u)
    check(G, "사이트맵 공개 주소 모두 200·색인 허용", not bad_live, bad_live[:10])

# ------------------------------------------------------------------ 출력
groups = {}
for g, n, ok, d in results:
    groups.setdefault(g, []).append(ok)
print("== 크롤러·AI 검색 기술 백테스트 (%s) ==" % ("온라인 포함" if ONLINE else "저장소만"))
for g, oks in groups.items():
    print("%-12s %3d점 (%d/%d 통과)" % (g, round(100 * sum(oks) / len(oks)), sum(oks), len(oks)))
tot = sum(ok for _, _, ok, _ in results) / len(results)
print("전체 %d점 (%d/%d)" % (round(100 * tot), sum(ok for _, _, ok, _ in results), len(results)))
print("\n== 미달 항목 ==")
for g, n, ok, d in results:
    if not ok:
        print("- [%s] %s %s" % (g, n, json.dumps(d, ensure_ascii=False)[:300] if d else ""))
if JSON_OUT:
    json.dump([{"group": g, "check": n, "ok": ok, "detail": d} for g, n, ok, d in results],
              open(JSON_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
