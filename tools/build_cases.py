# -*- coding: utf-8 -*-
"""실제 현장 기록 → 공개 페이지 생성기.

- 입력: tools/cases/*.json (TEMPLATE*.json 제외). consent 가 true 인 기록만 공개한다.
- 사진: tools/cases/photos/ 에 넣은 파일(위치정보 제거·1200px 이하로 줄인 것)을 cases/{id}/ 로 복사한다.
- 출력: cases/index.html, cases/{id}/index.html
        해당 지역 페이지(region/{slug}/)에 "최근 현장 기록" 구역 추가
        루트 index.html 에 최근 기록 구역 추가, sitemap.xml·sitemap-pages.xml·llms.txt 에 주소 추가
- 실행 순서: build_regions.py → build_root.py → build_cases.py (매번 처음부터 다시 만들어 결과가 같다)
"""
import glob
import html
import json
import os
import re
import shutil
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_regions as BR  # noqa: E402  (상수·CSS·업체 정보 재사용)

SITE = BR.SITE
E = html.escape
NEED = ("date", "district", "region_slug", "symptom", "cause", "action")  # equipment·result 는 없으면 그 항목을 뺀다(2026-12-16 결정 D)
START, END = "<!-- cases:start -->", "<!-- cases:end -->"


def load_cases():
    out = []
    for p in sorted(glob.glob(os.path.join(BASE, "tools", "cases", "*.json"))):
        name = os.path.basename(p)
        if name.startswith("TEMPLATE"):
            continue
        c = json.load(open(p, encoding="utf-8"))
        if c.get("consent") is not True:
            continue
        miss = [k for k in NEED if not c.get(k)]
        if miss:
            print("건너뜀(빈 항목 %s): %s" % (miss, name))
            continue
        if c["region_slug"] not in BR.BY_SLUG:
            print("건너뜀(지역 slug 없음): %s" % name)
            continue
        c["id"] = os.path.splitext(name)[0]
        c["url"] = SITE + "cases/%s/" % c["id"]
        c["region"] = BR.BY_SLUG[c["region_slug"]]
        c.setdefault("title", "%s %s 누수탐지 현장 기록 (%s)" % (c["region"]["name"], c["symptom"].split(",")[0][:20], c["date"]))
        out.append(c)
    return sorted(out, key=lambda c: c["date"], reverse=True)


def strip_block(src):
    return re.sub(re.escape(START) + r"[\s\S]*?" + re.escape(END) + r"\n?", "", src)


def was(word):
    """받침 있으면 '이었습니다', 없으면 '였습니다'."""
    ch = word.strip()[-1:]
    return "이었습니다" if ch and "가" <= ch <= "힣" and (ord(ch) - 0xAC00) % 28 else "였습니다"


def case_page(c):
    eq = c.get("equipment") or []
    eq = eq if isinstance(eq, list) else [eq]
    photos = []
    for ph in c.get("photos", []):
        src = os.path.join(BASE, "tools", "cases", "photos", ph)
        if os.path.exists(src):
            d = os.path.join(BASE, "cases", c["id"])
            os.makedirs(d, exist_ok=True)
            shutil.copyfile(src, os.path.join(d, os.path.basename(ph)))
            photos.append(os.path.basename(ph))
    confirmed = c.get("cause_confirmed", True)
    cause_label = "확정 원인" if confirmed else "사진으로 확인한 내용"
    rows = [("현장 날짜", c["date"]), ("지역", c["district"]), ("건물", c.get("building", "")), ("증상", c["symptom"]),
            ("사용 장비", ", ".join(eq)), (cause_label, c["cause"]), ("조치", c["action"]), ("수리 후 확인", c.get("result", "")),
            ("소요 시간", c.get("duration", ""))]
    table = "\n".join('<tr><th scope="row">%s</th><td>%s</td></tr>' % (E(k), E(v)) for k, v in rows if v)
    figs = "\n".join('<figure><img src="%s" alt="%s" loading="lazy" width="1200"><figcaption>%s</figcaption></figure>'
                     % (E(p), E("%s %s 현장 사진" % (c["region"]["name"], c["symptom"])), E(c.get("captions", {}).get(p, "")))
                     for p in photos)
    dot = lambda t: t.strip().rstrip(".") + "."
    parts = ["%s %s 누수 현장입니다." % (c["date"], c["district"]), "증상은 %s" % dot(c["symptom"] + was(c["symptom"]))]
    if eq:
        parts.append("사용 장비는 %s" % dot("·".join(eq) + "입니다"))
    if confirmed:
        parts.append("확정 원인은 %s" % dot(c["cause"] + "입니다"))
    else:
        parts.append("원인은 확정하지 않았고, 사진으로 확인한 내용은 %s" % dot(c["cause"] + "입니다"))
    parts.append("조치: %s" % dot(c["action"]))
    if c.get("result"):
        parts.append("결과: %s" % dot(c["result"]))
    summary = " ".join(parts)
    ld = {
        "@context": "https://schema.org",
        "@graph": [BR.ORG_NODE, {
            "@type": "Article", "@id": c["url"] + "#article", "url": c["url"], "headline": c["title"],
            "datePublished": c["date"], "dateModified": c.get("updated", c["date"]), "inLanguage": "ko-KR",
            "author": {"@id": BR.ORG_ID}, "publisher": {"@id": BR.ORG_ID},
            "about": {"@type": "Service", "name": "누수탐지·누수수리", "provider": {"@id": BR.ORG_ID},
                      "areaServed": {"@type": "AdministrativeArea", "name": c["region"]["name"]}},
            "contentLocation": {"@type": "Place", "name": c["district"]},
            "description": summary[:300],
            "image": [c["url"] + p for p in photos] or None,
        }],
    }
    if not photos:
        ld["@graph"][1].pop("image")
    return """<!DOCTYPE html>
<html lang="ko">
<head>
{head}
{ld}
</head>
<body>
<main>
<nav class="toplinks"><a href="{site}">올케어24 누수 자료</a> · <a href="{site}cases/">현장 기록 전체</a> · <a href="{site}region/{slug}/">{rname} 누수 안내</a> · <a href="tel:+8250713335120">상담 0507-1333-5120</a></nav>
<article>
<h1>{title}</h1>
<p class="lead">{summary}</p>
<table><caption>현장 요약</caption><tbody>
{table}
</tbody></table>
{figs}
<p>이 기록은 고객 동의를 받아 공개했으며, 동·호수·단지명 같은 개인정보는 싣지 않았습니다. 비용은 현장마다 달라 기록에 적지 않았고, 정밀 누수탐지 0원·출장비 0원·시공 부위 1년 무상 A/S 기준은 같고, 수리비는 견적에 동의하신 뒤에만 받습니다.</p>
</article>
</main>
<footer><p>올케어24 · 대표 장철주 · 사업자등록번호 398-51-01117 · {hq} · 상담 0507-1333-5120</p></footer>
</body>
</html>
""".format(head=BR.head_common(c["url"], c["title"] + " — 올케어24", summary[:150]),
           ld=BR.jsonld(ld), site=SITE, slug=c["region_slug"], rname=E(c["region"]["name"]),
           title=E(c["title"]), summary=E(summary), table=table, figs=figs, hq=E(BR.HQ))


def list_items(cases, prefix=""):
    return "\n".join('<li><a href="%scases/%s/">%s</a> — %s</li>' % (prefix, c["id"], E(c["title"]), E((c.get("result") or c["action"])[:60]))
                     for c in cases)


def main():
    cases = load_cases()
    # 이전 생성물 정리
    shutil.rmtree(os.path.join(BASE, "cases"), ignore_errors=True)
    if cases:
        os.makedirs(os.path.join(BASE, "cases"), exist_ok=True)
        for c in cases:
            d = os.path.join(BASE, "cases", c["id"])
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(case_page(c))
        idx_url = SITE + "cases/"
        open(os.path.join(BASE, "cases", "index.html"), "w", encoding="utf-8").write("""<!DOCTYPE html>
<html lang="ko"><head>
{head}
</head><body><main>
<nav class="toplinks"><a href="{site}">올케어24 누수 자료</a> · <a href="tel:+8250713335120">상담 0507-1333-5120</a></nav>
<h1>올케어24 누수탐지 현장 기록</h1>
<p>고객 동의를 받은 실제 현장만 날짜순으로 공개합니다. 지역은 시·구 단위까지만 적습니다.</p>
<ul>
{items}
</ul></main></body></html>
""".format(head=BR.head_common(idx_url, "누수탐지 현장 기록 — 올케어24", "올케어24가 고객 동의를 받아 공개한 실제 누수탐지 현장 기록입니다."),
           site=SITE, items=list_items(cases, "../")))
    # 지역 페이지·루트에 구역 넣기
    for slug in BR.BY_SLUG:
        p = os.path.join(BASE, "region", slug, "index.html")
        if not os.path.exists(p):
            continue
        src = strip_block(open(p, encoding="utf-8").read())
        mine = [c for c in cases if c["region_slug"] == slug][:5]
        if mine:
            block = '%s\n  <section aria-labelledby="cases">\n    <h2 id="cases">%s 최근 누수 현장 기록</h2>\n    <ul>\n%s\n    </ul>\n  </section>\n%s\n' % (
                START, E(BR.BY_SLUG[slug]["name"]), list_items(mine, "../../"), END)
            src = src.replace('  <section class="faq" aria-labelledby="faq">', block + '  <section class="faq" aria-labelledby="faq">', 1)
        open(p, "w", encoding="utf-8").write(src)
    p = os.path.join(BASE, "index.html")
    src = strip_block(open(p, encoding="utf-8").read())
    if cases:
        block = '%s\n<h2 id="cases">최근 누수 현장 기록</h2>\n<ul>\n%s\n</ul>\n<p><a href="cases/">현장 기록 전체 보기</a></p>\n%s\n' % (START, list_items(cases[:6]), END)
        src = src.replace("</main>", block + "</main>", 1)
    open(p, "w", encoding="utf-8").write(src)
    # 사이트맵·llms.txt
    urls = ([SITE + "cases/"] if cases else []) + [c["url"] for c in cases]
    for sm in ("sitemap.xml", "sitemap-pages.xml"):
        sp = os.path.join(BASE, sm)
        if not os.path.exists(sp):
            continue
        s = re.sub(r"\s*<url><loc>%scases/[^<]*</loc>.*?</url>" % re.escape(SITE), "", open(sp, encoding="utf-8").read())
        add = "".join("\n  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq><priority>0.7</priority></url>"
                      % (u, (cases[0]["date"] if u.endswith("cases/") else next(c["date"] for c in cases if c["url"] == u))) for u in urls)
        s = re.sub(r"\s*</urlset>\s*$", lambda _: add + "\n</urlset>\n", s, count=1)
        open(sp, "w", encoding="utf-8").write(s)
    lp = os.path.join(BASE, "llms.txt")
    raw = open(lp, encoding="utf-8").read()
    s = re.sub(r"\n+## 실제 현장 기록[\s\S]*?(?=\n## |\Z)", "", raw).rstrip("\n") + "\n"
    if cases:
        s = s.rstrip() + "\n\n## 실제 현장 기록 (고객 동의 공개)\n\n" + "\n".join(
            "- [%s](%s): %s, %s → %s" % (c["title"], c["url"], c["symptom"], c["cause"], c.get("result") or c["action"]) for c in cases) + "\n"
    open(lp, "w", encoding="utf-8").write(s)
    print("현장 기록 %d건 공개" % len(cases))


if __name__ == "__main__":
    main()
