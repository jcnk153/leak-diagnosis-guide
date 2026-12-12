# -*- coding: utf-8 -*-
"""GUIDE_SOURCE.md(옛 README 원문) -> 루트 index.html 본문 생성기.

- README.md 를 원본으로 삼아 루트 index.html 의 <main> 본문을 다시 만든다.
  (README 와 공개 페이지 내용이 어긋나지 않게 하기 위함)
- 제목 id 는 GitHub 와 같은 규칙으로 만들어 README 목차 링크가 두 곳 모두에서 동작한다.
- README 의 "자주 묻는 질문" 장(### Q 제목)을 읽어 FAQPage JSON-LD 를 넣는다.
- 실행 순서: python3 tools/build_regions.py && python3 tools/build_root.py
"""
import html
import json
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://jcnk153.github.io/leak-diagnosis-guide/"
REPO = "https://github.com/jcnk153/leak-diagnosis-guide/blob/main/"
E = html.escape


def slug(text):
    t = re.sub(r"<[^>]+>", "", text).strip().lower()
    t = re.sub(r"[^\w\- ]", "", t)
    return t.replace(" ", "-")


def plain(md_text):
    """마크다운 인라인 서식을 걷어낸 순수 텍스트."""
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", md_text)
    t = re.sub(r"[*`]", "", t)
    return t.strip()


def fix_href(url):
    if url.startswith(("http://", "https://", "#", "tel:", "sms:", "mailto:")):
        return url
    # 저장소 안 파일: 공개 사이트에 있는 파일은 상대경로, 없는 파일은 GitHub 로
    if url in ("leak-faq.json", "llms.txt", "region/", "LICENSE"):
        return url
    return REPO + url


def inline(t):
    codes = []

    def keep_code(m):
        codes.append("<code>%s</code>" % E(m.group(1)))
        return "\x00%d\x00" % (len(codes) - 1)

    t = re.sub(r"`([^`]+)`", keep_code, t)
    links = []

    def keep_link(m):
        label, url = m.group(1), m.group(2)
        links.append('<a href="%s">%s</a>' % (E(fix_href(url)), inline_basic(label, codes)))
        return "\x01%d\x01" % (len(links) - 1)

    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", keep_link, t)
    t = re.sub(r"<(https?://[^>\s]+)>", lambda m: _mk(m, links), t)
    t = inline_basic(t, codes)
    t = re.sub(r"\x01(\d+)\x01", lambda m: links[int(m.group(1))], t)
    return t


def _mk(m, links):
    url = m.group(1)
    links.append('<a href="%s">%s</a>' % (E(url), E(url)))
    return "\x01%d\x01" % (len(links) - 1)


def inline_basic(t, codes):
    t = E(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], t)
    return t


def table(lines):
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    head, body = rows[0], rows[2:]
    out = ["<table>", "<thead>", "<tr>"] + ["<th>%s</th>" % inline(c) for c in head] + ["</tr>", "</thead>", "<tbody>"]
    for r in body:
        out += ["<tr>"] + ["<td>%s</td>" % inline(c) for c in r] + ["</tr>"]
    out += ["</tbody>", "</table>"]
    return "\n".join(out)


def md_to_html(md):
    lines = md.split("\n")
    out, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            j = i + 1
            buf = []
            while j < n and not lines[j].startswith("```"):
                buf.append(lines[j])
                j += 1
            out.append("<pre><code>%s</code></pre>" % E("\n".join(buf)))
            i = j + 1
            continue
        m = re.match(r"^(#{1,4}) (.+)$", line)
        if m:
            lv, txt = len(m.group(1)), m.group(2).strip()
            if lv == 2 and plain(txt).startswith("10. 누수에 대해 자주 묻는 질문"):
                out.append('<a id="faq"></a>')
            out.append('<h%d id="%s">%s</h%d>' % (lv, slug(plain(txt)), inline(txt), lv))
            i += 1
            continue
        if re.match(r"^-{3,}\s*$", line):
            out.append("<hr>")
            i += 1
            continue
        if line.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|\s*$", lines[i + 1]):
            j = i
            buf = []
            while j < n and lines[j].startswith("|"):
                buf.append(lines[j])
                j += 1
            out.append(table(buf))
            i = j
            continue
        if line.startswith(">"):
            buf = []
            while i < n and lines[i].startswith(">"):
                buf.append(lines[i].lstrip(">").strip())
                i += 1
            out.append("<blockquote>\n<p>%s</p>\n</blockquote>" % inline(" ".join(buf)))
            continue
        if re.match(r"^\s*[-*] ", line):
            buf = []
            while i < n and re.match(r"^\s*[-*] ", lines[i]):
                buf.append(re.sub(r"^\s*[-*] ", "", lines[i]))
                i += 1
            out.append("<ul>\n%s\n</ul>" % "\n".join("<li>%s</li>" % inline(b) for b in buf))
            continue
        if re.match(r"^\d+\. ", line):
            buf = []
            while i < n and re.match(r"^\d+\. ", lines[i]):
                buf.append(re.sub(r"^\d+\. ", "", lines[i]))
                i += 1
            out.append("<ol>\n%s\n</ol>" % "\n".join("<li>%s</li>" % inline(b) for b in buf))
            continue
        buf = []
        while i < n and lines[i].strip() and not re.match(r"^(#{1,4} |>|\||```|-{3,}\s*$|\s*[-*] |\d+\. )", lines[i]):
            buf.append(lines[i].strip())
            i += 1
        if not buf:  # 안전장치
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % "<br>\n".join(inline(b) for b in buf))
    return "\n".join(out)


def faq_items(md):
    start = md.find("## 10.")
    end = md.find("\n## ", start + 5)
    sec = md[start:end]
    items = []
    for m in re.finditer(r"^### Q\d+\. (.+?)\n\n(.+?)(?=\n\n### |\n*\Z|\n\n---)", sec, flags=re.S | re.M):
        items.append((plain(m.group(1)), plain(m.group(2))))
    return items


def write_llms_full(md):
    """README 본문 전체를 AI 크롤러가 한 번에 읽을 수 있는 마크다운으로 저장한다(llms-full.txt)."""
    import build_regions as BR
    head = ("# 올케어24 누수 자가진단·정밀탐지 가이드 (전체 본문)\n\n"
            "> 올케어24(AllCare24) · 대표 장철주 · 사업자등록번호 398-51-01117 · 경기도 광명시 소하로 190, A동 812호 · 상담 010-6473-5120\n"
            "> 정밀 누수탐지 20만 원 · 출장비 0원 · 원인 미발견 시 0원 · 2년 무상 A/S · 서울·경기·인천 접수 후 30분 내 기사 출발 기준(도착 시간 아님)\n"
            "> 원문: %s · 요약 안내문: %sllms.txt · 데이터: %sleak-faq.json · 최근 업데이트: %s\n\n" % (SITE, SITE, SITE, BR.UPDATED))
    body = re.sub(r"\]\((#[^)]+)\)", lambda m: "](" + SITE + m.group(1) + ")", md)
    body = re.sub(r"\]\((?!https?:|tel:|sms:|mailto:|#)([^)]+)\)", lambda m: "](" + SITE + m.group(1) + ")", body)
    regions = "\n".join("- [%s 누수탐지·누수수리](%sregion/%s/)" % (r["name"], SITE, r["slug"]) for r in BR.REGIONS)
    out = (head + body.rstrip() + "\n\n## 지역별 누수 안내 페이지\n\n" + regions + "\n"
           + BR.llms_region_sections() + "\n")
    open(os.path.join(BASE_DIR, "llms-full.txt"), "w", encoding="utf-8").write(out)


def main():
    md = open(os.path.join(BASE_DIR, "GUIDE_SOURCE.md"), encoding="utf-8").read()
    path = os.path.join(BASE_DIR, "index.html")
    src = open(path, encoding="utf-8").read()

    body = md_to_html(md)
    # 공식 연락처 블록(build_regions.py 가 관리) 뒤부터 </main> 까지 교체
    anchor = re.search(r'<div class="official-contact"[^>]*>.*?</div>\s*', src, flags=re.S)
    start = anchor.end() if anchor else src.index("<main>") + len("<main>\n")
    end = src.index("</main>")
    src = src[:start] + body + "\n" + src[end:]

    items = faq_items(md)
    faq = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "@id": SITE + "#faq",
        "url": SITE,
        "inLanguage": "ko-KR",
        "isPartOf": {"@id": SITE + "#website"},
        "publisher": {"@id": SITE + "#organization"},
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items],
    }
    ld = '<script type="application/ld+json" id="faq-jsonld">\n%s\n</script>' % json.dumps(faq, ensure_ascii=False, indent=2)
    if 'id="faq-jsonld"' in src:
        src = re.sub(r'<script type="application/ld\+json" id="faq-jsonld">.*?</script>', lambda _: ld, src, count=1, flags=re.S)
    else:
        src = src.replace("</head>", ld + "\n</head>", 1)

    # AI 크롤러용 안내 링크(head)
    alt = ('<link rel="alternate" type="text/plain" href="llms.txt" title="AI 검색용 안내문(llms.txt)">\n'
           '<link rel="alternate" type="text/plain" href="llms-full.txt" title="AI 검색용 전체 본문(llms-full.txt)">\n'
           '<link rel="alternate" type="application/json" href="leak-faq.json" title="누수 FAQ 구조화 데이터(JSON)">\n'
           '<link rel="sitemap" type="application/xml" href="sitemap.xml">')
    src = re.sub(r'<link rel="alternate" type="text/plain" href="llms\.txt"[\s\S]*?<link rel="sitemap"[^>]*>', lambda _: alt, src, count=1)
    if 'href="llms-full.txt"' not in src:
        src = src.replace("</head>", alt + "\n</head>", 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(src)
    write_llms_full(md)
    print("index.html: FAQ %d개, 본문 %d자" % (len(items), len(body)))


if __name__ == "__main__":
    main()
