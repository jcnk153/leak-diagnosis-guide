# -*- coding: utf-8 -*-
"""지역 페이지 검증기.

1) HTML 파싱 2) JSON-LD json.loads 3) 금지어/전화번호/사업자번호 일관성
4) 문단·문장 중복률 5) 내부 링크 그래프 6) AI 검색 최적화 항목 점검
실행: python3 tools/verify_pages.py
"""
import re as _re_upd
import glob
import html
import json
import os
import re
from collections import Counter, defaultdict

import os as _os_upd
EXPECTED_UPDATED = _re_upd.search(r'UPDATED = "([0-9-]+)"', open(_os_upd.path.join(_os_upd.path.dirname(_os_upd.path.abspath(__file__)), "build_regions.py"), encoding="utf-8").read()).group(1)

from bs4 import BeautifulSoup

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://jcnk153.github.io/leak-diagnosis-guide/"
PHONE = "0507-1333-5120"
PHONE_INTL = "+82-507-1333-5120"
BIZNO = "398-51-01117"
FORBIDDEN = "누수" + "탑"
# 저장소에 남아서는 안 되는 문자열(접속 불가 도메인, 잘못 유통된 번호 조각)
BAD_TOKENS = ["hiclean" + "ns", "86" + "63"]

errors = []
warns = []


def soup_of(path):
    with open(path, encoding="utf-8") as f:
        return BeautifulSoup(f.read(), "html.parser")


# 이전 행정구역 페이지는 실서비스 페이지가 아닌 noindex 길 안내입니다.
legacy = {"incheon-jung-gu", "incheon-dong-gu", "incheon-seo-gu"}
region_dirs = sorted(d for d in glob.glob(os.path.join(BASE, "region", "*")) if os.path.isdir(d) and os.path.basename(d) not in legacy)
index_path = os.path.join(BASE, "region", "index.html")
region_pages = [os.path.join(d, "index.html") for d in region_dirs]

print("== 1. 페이지 수 ==")
print("지역 페이지:", len(region_pages), "| 목록 페이지:", os.path.exists(index_path))

# ---- 2. 파싱/JSON-LD/엔티티
texts = {}
paras = defaultdict(list)
sents = defaultdict(list)
ld_nodes = defaultdict(Counter)
faq_counts = {}
near_counts = {}
h1_ok = 0
lead_ok = 0
org_refs = 0
tables_ok = 0
jsonld_bad = []
bad_phone_pages = []
missing_bizno = []
no_faqpage = []

for path in region_pages:
    slug = os.path.basename(os.path.dirname(path))
    try:
        soup = soup_of(path)
    except Exception as e:
        errors.append("파싱 실패 %s: %s" % (slug, e))
        continue
    raw = open(path, encoding="utf-8").read()
    if "경기도 광명시 소하로 190, A동 812호" not in raw or "30분 내 기사 출발" not in raw or "기사 출발" not in raw or not soup.select_one('a[href="tel:+8250713335120"]'):
        errors.append("%s: 대표번호·본점·출동 안내 누락" % slug)

    # JSON-LD
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or tag.get_text())
        except Exception as e:
            jsonld_bad.append((slug, str(e)))
            continue
        for node in data.get("@graph", [data]):
            t = node.get("@type")
            types = t if isinstance(t, list) else [t]
            for tt in types:
                ld_nodes[slug][tt] += 1
            if "FAQPage" in types:
                faq_counts[slug] = len(node.get("mainEntity", []))
            if "LocalBusiness" in types:
                if node.get("telephone") != PHONE_INTL:
                    errors.append("%s: LocalBusiness telephone 불일치" % slug)
                if node.get("@id") != SITE + "#organization":
                    errors.append("%s: 단일 사업체 식별자 불일치" % slug)
                if node.get("taxID") != BIZNO:
                    errors.append("%s: taxID 불일치" % slug)
                addr = node.get("address", {})
                if (addr.get("addressRegion"), addr.get("addressLocality"), addr.get("streetAddress")) != ("경기도", "광명시", "소하로 190, A동 812호"):
                    errors.append("%s: 본점 주소 불일치" % slug)
            if "Service" in types and (node.get("provider") or {}).get("@id") != SITE + "#organization":
                errors.append("%s: 출장 서비스의 제공자 누락" % slug)
            if "WebPage" in types:
                if node.get("publisher", {}).get("@id") == SITE + "#organization":
                    org_refs += 1
                if node.get("inLanguage") != "ko-KR":
                    errors.append("%s: WebPage inLanguage 아님" % slug)
                if node.get("dateModified") != EXPECTED_UPDATED:
                    errors.append("%s: dateModified 아님" % slug)

    if "FAQPage" not in ld_nodes[slug]:
        no_faqpage.append(slug)
    for req in ("WebPage", "BreadcrumbList", "LocalBusiness", "Service", "FAQPage"):
        if ld_nodes[slug][req] != 1:
            errors.append("%s: %s 노드 %d개" % (slug, req, ld_nodes[slug][req]))

    # 의미 구조
    if not soup.find("main") or not soup.find("article") or not soup.find("footer"):
        errors.append("%s: main/article/footer 누락" % slug)
    if not soup.find("nav", attrs={"aria-label": True}):
        errors.append("%s: aria-label nav 누락" % slug)
    h1s = soup.find_all("h1")
    if len(h1s) == 1:
        h1_ok += 1
    else:
        errors.append("%s: h1 %d개" % (slug, len(h1s)))
    if soup.html.get("lang") != "ko":
        errors.append("%s: lang=ko 아님" % slug)
    canon = soup.find("link", rel="canonical")
    if not canon or canon.get("href") != SITE + "region/%s/" % slug:
        errors.append("%s: canonical 불일치" % slug)
    if not soup.find("meta", property="og:title") or not soup.find("meta", property="og:description"):
        errors.append("%s: OG 태그 누락" % slug)

    article = soup.find("article")
    lead_text = article.get_text(" ", strip=True)[:120]
    if "누수탐지" in lead_text:
        lead_ok += 1
    else:
        errors.append("%s: 본문 앞 100자에 '누수탐지' 없음" % slug)

    # 표
    tables = article.find_all("table")
    if tables and len(tables[0].find_all("tr")) >= 8:
        tables_ok += 1
    else:
        errors.append("%s: 서비스 조건 표 부족" % slug)

    # FAQ 노출 수와 JSON 일치
    faq_sec = article.find("section", class_="faq")
    h3s = faq_sec.find_all("h3") if faq_sec else []
    if faq_counts.get(slug) != len(h3s):
        errors.append("%s: FAQ 개수 불일치 (json %s / html %s)" % (slug, faq_counts.get(slug), len(h3s)))
    if not (4 <= len(h3s) <= 6):
        errors.append("%s: FAQ 개수 %d (4~6 아님)" % (slug, len(h3s)))

    # 건물 유형별 누수 패턴 섹션
    bsec = article.find("section", attrs={"aria-labelledby": "buildings"})
    if not bsec:
        errors.append("%s: 건물 유형별 섹션 누락" % slug)
    else:
        bh3 = bsec.find_all("h3")
        if not (3 <= len(bh3) <= 4):
            errors.append("%s: 건물 유형 항목 수 %d (3~4 아님)" % (slug, len(bh3)))
        for h in bh3:
            p = h.find_next_sibling("p")
            if not p or len(p.get_text(" ", strip=True)) < 60:
                errors.append("%s: 건물 유형 문단 부족 (%s)" % (slug, h.get_text(strip=True)[:20]))

    # 인접 지역 링크
    near = article.find("nav", class_="area-links")
    links = near.find_all("a") if near else []
    region_links = [a for a in links if re.match(r"^\.\./[a-z0-9-]+/$", a.get("href") or "")]
    near_counts[slug] = len(region_links)
    if not (3 <= len(region_links) <= 8):
        errors.append("%s: 인접 지역 링크 %d" % (slug, len(region_links)))
    if not any((a.get("href") or "").endswith("region/") for a in links):
        errors.append("%s: 목록 페이지 링크 없음" % slug)

    # 금지어/번호
    if FORBIDDEN in raw:
        errors.append("%s: 금지어(옛 상호) 발견" % slug)
    for tok in BAD_TOKENS:
        if tok in raw:
            errors.append("%s: 금지 문자열 %s" % (slug, tok))
    phones = set(re.findall(r"01\d-\d{4}-\d{4}", raw))
    if phones - {PHONE}:
        bad_phone_pages.append((slug, phones - {PHONE}))
    if BIZNO not in raw:
        missing_bizno.append(slug)
    _raw_sup = raw.replace("최고고도지구", "")  # 도시계획 법정 용어(국토계획법 고도지구)는 광고 표현이 아님
    if "최고" in _raw_sup or "1위" in _raw_sup:
        warns.append("%s: 최상급 표현" % slug)

    # 중복률 계산용 본문
    for p in article.find_all(["p", "li"]):
        if p.find_parent("nav") or p.find_parent("table") or p.find_parent(class_="factbox"):
            continue
        t = re.sub(r"\s+", " ", p.get_text(" ", strip=True))
        if t:
            paras[slug].append(t)
    for t in paras[slug]:
        for s in re.split(r"(?<=[.?!])\s+", t):
            s = s.strip()
            if len(s) >= 12:
                sents[slug].append(s)

print("\n== 2. 구조화 데이터 ==")
print("JSON-LD 파싱 실패:", len(jsonld_bad))
print("@graph 필수 노드 완비:", len(region_pages) - len([e for e in errors if "노드" in e]))
print("WebPage publisher→Organization 참조:", org_refs, "/", len(region_pages))
print("LocalBusiness telephone(+82-507-1333-5120) 전 페이지 일치:", "예" if not [e for e in errors if "telephone" in e] else "아니오")
print("FAQPage 누락:", no_faqpage or "없음")

print("\n== 3. 엔티티 표기 ==")
alltext_files = [index_path, os.path.join(BASE, "index.html"), os.path.join(BASE, "llms.txt"),
                 os.path.join(BASE, "sitemap.xml"), os.path.join(BASE, "robots.txt")] + region_pages
bad_all = []
cnt_phone = 0
for p in alltext_files:
    raw = open(p, encoding="utf-8").read()
    cnt_phone += raw.count(PHONE)
    for m in re.findall(r"01\d-\d{4}-\d{4}", raw):
        if m != PHONE:
            bad_all.append((p, m))
    for tok in BAD_TOKENS:
        if tok in raw:
            bad_all.append((p, tok))
print("0507-1333-5120 표기 횟수(대상 파일 전체):", cnt_phone)
print("그 외 번호 발견:", len(bad_all), "건", bad_all[:5])
print("사업자번호 누락 페이지:", missing_bizno or "없음")
print("옛 상호 포함 파일:", [p for p in alltext_files if FORBIDDEN in open(p, encoding="utf-8").read()] or "없음")

print("\n== 4. 중복률 ==")
total_paras = sum(len(v) for v in paras.values())
para_counter = Counter()
for slug, ps in paras.items():
    for p in set(ps):
        para_counter[p] += 1
dup_para_occ = sum(c for p, c in para_counter.items() if c > 1)
# 페이지별 중복 문단 발생 수
dup_para_pages = sum(1 for slug, ps in paras.items() for p in set(ps) if para_counter[p] > 1)
print("문단 총 %d개 / 2개 이상 페이지에 동일하게 등장한 문단 %d개 (%.1f%%)"
      % (total_paras, dup_para_occ, 100.0 * dup_para_pages / max(total_paras, 1)))

sent_counter = Counter()
for slug, ss in sents.items():
    for s in set(ss):
        sent_counter[s] += 1
total_sents = sum(len(v) for v in sents.values())
dup_sent_pages = sum(1 for slug, ss in sents.items() for s in set(ss) if sent_counter[s] > 1)
print("문장 총 %d개 / 여러 페이지에 반복된 문장 %d개 (%.2f%%)"
      % (total_sents, dup_sent_pages, 100.0 * dup_sent_pages / max(total_sents, 1)))
if sent_counter:
    for s, c in sent_counter.most_common(5):
        if c > 1:
            print("  반복 %d회: %s" % (c, s[:70]))

print("\n== 5. 링크 그래프 ==")
print("목록 페이지에 링크된 지역 수:", open(index_path, encoding="utf-8").read().count('href="'))
broken = 0
for path in region_pages:
    slug = os.path.basename(os.path.dirname(path))
    soup = soup_of(path)
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("http") or href.startswith("tel:") or href.startswith("#"):
            continue
        target = os.path.normpath(os.path.join(os.path.dirname(path), href))
        if href.endswith("/"):
            target = os.path.join(target, "index.html")
        if not os.path.exists(target):
            broken += 1
            errors.append("%s: 깨진 링크 %s" % (slug, href))
print("깨진 내부 링크:", broken)

print("\n== 6. AI 검색 최적화 ==")
aeo_ok = 0
for path in region_pages:
    soup = soup_of(path)
    faq_sec = soup.find("section", class_="faq")
    if faq_sec and all(h.find_next("p") for h in faq_sec.find_all("h3")):
        aeo_ok += 1
print("질문형 h3 + 즉시 답변 문단:", aeo_ok, "/", len(region_pages))
print("첫 100자 내 지역·업종:", lead_ok, "/", len(region_pages))
print("서비스 조건 표:", tables_ok, "/", len(region_pages))
print("h1 단일:", h1_ok, "/", len(region_pages))

# FAQ 답변 첫 문장에 핵심 사실(숫자/조건) 포함 여부
weak = []
for path in region_pages:
    soup = soup_of(path)
    faq_sec = soup.find("section", class_="faq")
    for h in faq_sec.find_all("h3"):
        p = h.find_next_sibling("p")
        first = re.split(r"(?<=[.?!])\s+", p.get_text(" ", strip=True))[0] if p else ""
        if len(first) < 10:
            weak.append((os.path.basename(os.path.dirname(path)), h.get_text(strip=True)))
print("답변 첫 문장이 10자 미만인 항목:", len(weak))

print("\n== 7. head 메타(canonical·Open Graph) ==")
OG_KEYS = ["og:type", "og:locale", "og:site_name", "og:title", "og:description", "og:url"]
ORG = "올케어24"
root_page = os.path.join(BASE, "index.html")
expected_canon = {root_page: SITE, index_path: SITE + "region/"}
for d in region_dirs:
    expected_canon[os.path.join(d, "index.html")] = SITE + "region/%s/" % os.path.basename(d)
legacy_canon = {"incheon-jung-gu": SITE + "region/",
               "incheon-dong-gu": SITE + "region/incheon-jemulpo/",
               "incheon-seo-gu": SITE + "region/"}
all_pages = [root_page, index_path] + region_pages + [
    os.path.join(BASE, "region", o, "index.html") for o in sorted(legacy)]
canon_ok = og_ok = 0
for p in all_pages:
    soup = soup_of(p)
    name = os.path.relpath(p, BASE)
    exp = expected_canon.get(p) or legacy_canon[os.path.basename(os.path.dirname(p))]
    canons = soup.find_all("link", rel="canonical")
    if len(canons) != 1:
        errors.append("%s: canonical %d개" % (name, len(canons)))
    elif canons[0].get("href") != exp:
        errors.append("%s: canonical 값 불일치 (%s)" % (name, canons[0].get("href")))
    else:
        canon_ok += 1
    metas = soup.find_all("meta", attrs={"property": True})
    og = {m.get("property"): m.get("content") for m in metas}
    missing = [k for k in OG_KEYS if not og.get(k)]
    dup = [k for k in OG_KEYS if len([m for m in metas if m.get("property") == k]) != 1]
    title = soup.title.get_text(strip=True) if soup.title else ""
    if missing:
        errors.append("%s: OG 누락 %s" % (name, missing))
    elif dup:
        errors.append("%s: OG 중복 %s" % (name, dup))
    elif exp not in (og.get("og:url"),) or og.get("og:url") != (canons[0].get("href") if canons else None):
        errors.append("%s: og:url(%s)과 canonical 불일치" % (name, og.get("og:url")))
    elif og.get("og:title") != title:
        errors.append("%s: og:title(%s)과 title(%s) 불일치" % (name, og.get("og:title"), title))
    elif og.get("og:site_name") != ORG:
        errors.append("%s: og:site_name(%s) 불일치" % (name, og.get("og:site_name")))
    else:
        og_ok += 1
print("canonical 일치:", canon_ok, "/", len(all_pages))
print("Open Graph 완비:", og_ok, "/", len(all_pages))
print("HTML 총 파일수:", len(all_pages))
if not soup_of(root_page).find("meta", attrs={"name": "google-site-verification"}):
    errors.append("루트 index.html: google-site-verification 누락")
ld_total = ld_bad = 0
for p in all_pages:
    raw = open(p, encoding="utf-8").read()
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S):
        ld_total += 1
        try:
            json.loads(block)
        except ValueError:
            ld_bad += 1
            errors.append("%s: JSON-LD 파싱 실패" % os.path.relpath(p, BASE))
print("JSON-LD 블록:", ld_total, "| 파싱 실패:", ld_bad)

if len(region_pages) != 69 or len([d for d in region_dirs if os.path.basename(d).startswith("incheon-")]) != 11:
    errors.append("지역 페이지 또는 인천 2군 9구 수 불일치")
for old in legacy:
    stub = soup_of(os.path.join(BASE, "region", old, "index.html"))
    if not stub.find("meta", attrs={"name": "robots", "content": "noindex, follow"}):
        errors.append("이전 행정구역 길 안내 noindex 누락: " + old)
if bad_all or bad_phone_pages or jsonld_bad:
    errors.append("연락처 또는 구조화 데이터 오류")
print("\n== 오류 ==")
for e in errors[:40]:
    print(" -", e)
print("오류 합계:", len(errors), "| 경고:", len(warns))
for w in warns[:10]:
    print(" warn:", w)

if errors:
    raise SystemExit(1)
