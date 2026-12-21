#!/usr/bin/env python3
"""누수 가이드(생성된 HTML) → allcare-24.com 워드프레스 페이지 변환기.

2026-12-03 이전: 가이드 원문은 이 저장소(main)에서 만들고, 공개 주소는 allcare-24.com 으로 옮겼다.
  가이드 첫 화면(index.html)      → https://allcare-24.com/qa/
  region/index.html              → https://allcare-24.com/area/
  region/{slug}/index.html (69)  → https://allcare-24.com/area/{slug}/

사용: python3 tools/build_wp.py   (build_regions → build_root → build_cases 다음에 실행)
결과: wp/pages.json  [{path, slug, parent, title, seo_title, description, content, kind, area, area_full}]
게시는 워드프레스 REST(/wp-json/wp/v2/pages)로 한다. tools/MIGRATION.md 참고.
"""
import glob, html, json, os, re
from urllib.parse import urljoin, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = 'https://jcnk153.github.io/leak-diagnosis-guide/'
SITE = 'https://allcare-24.com/'
QA = SITE + 'qa/'
AREA = SITE + 'area/'
ALIAS = {'incheon-dong-gu': 'incheon-jemulpo', 'incheon-jung-gu': None, 'incheon-seo-gu': None}
TEL = '<a href="tel:050713335120">0507-1333-5120</a>'


def new_url(old_path):
    """가이드 상대 경로(region/gangnam/ 등) → allcare-24.com 주소. 없으면 None."""
    p = old_path.split('#')[0].split('?')[0]
    if p in ('', 'index.html'):
        return QA
    if p in ('region/', 'region/index.html'):
        return AREA
    m = re.match(r'region/([a-z0-9-]+)/(?:index\.html)?$', p)
    if m:
        slug = m.group(1)
        if slug in ALIAS:
            return AREA + ALIAS[slug] + '/' if ALIAS[slug] else AREA
        return AREA + slug + '/'
    m = re.match(r'cases/(?:([a-z0-9-]+)/)?(?:index\.html)?$', p)
    if m:
        return SITE + 'cases/' + (m.group(1) + '/' if m.group(1) else '')
    if p == 'llms.txt':
        return SITE + 'llms.txt'
    if p == 'llms-full.txt':
        return SITE + 'llms-full.txt'
    if p in ('sitemap.xml', 'sitemap-pages.xml'):
        return SITE + 'sitemap.xml'
    return None


def rewrite_links(fragment, page_old_url):
    def rep(m):
        attr, q, href = m.group(1), m.group(2), html.unescape(m.group(3))
        if href.startswith(('tel:', 'sms:', 'mailto:', '#')):
            if href.startswith('tel:'):
                href = 'tel:050713335120'
            return f'{attr}={q}{html.escape(href, quote=True)}{q}'
        absu = urljoin(page_old_url, href)
        if absu.startswith(OLD):
            rest = absu[len(OLD):]
            frag = ('#' + rest.split('#', 1)[1]) if '#' in rest else ''
            nu = new_url(rest)
            if nu:
                href = nu + frag
            else:
                href = absu  # leak-faq.json, 이미지 등은 가이드에 그대로 둔다
        return f'{attr}={q}{html.escape(href, quote=True)}{q}'
    return re.sub(r'(href|src)=(["\'])(.*?)\2', rep, fragment)


def head_meta(s):
    t = html.unescape(re.search(r'<title>(.*?)</title>', s, re.S).group(1)).strip()
    d = re.search(r'<meta name="description" content="([^"]*)"', s)
    d = html.unescape(d.group(1)).strip() if d else ''
    t = re.sub(r'\s*[—–-]\s*올케어24\s*$', '', t).strip() + ' | 올케어24'
    d = d.replace(' — ', ', ').replace('—', ', ')
    return t, d


def sub_header():
    return ('<header class="ac24-sub-head"><a class="ac24-sub-brand" href="https://allcare-24.com/">올케어24</a>'
            '<nav aria-label="주요 메뉴"><a href="https://allcare-24.com/">홈</a><a href="https://allcare-24.com/area/">지역별 누수 안내</a>'
            '<a href="https://allcare-24.com/qa/">누수 질문과 답</a><a class="ac24-sub-call" href="tel:050713335120">24시간 상담 0507-1333-5120</a></nav></header>')


def sub_footer():
    return ('<footer class="ac24-business"><p><a href="https://allcare-24.com/">올케어24 홈</a> · <a href="https://allcare-24.com/area/">지역별 누수 안내</a> · '
            '<a href="https://allcare-24.com/qa/">누수 질문과 답</a> · <a href="https://jcnk153.github.io/leak-diagnosis-guide/leak-faq.json">공개 데이터(JSON)</a></p>'
            '<p><strong>올케어24</strong>, 대표 장철주 · 사업자등록번호 398-51-01117<br>경기도 광명시 소하로 190, A동 812호 · 24시간 연중무휴 상담 ' + TEL + '</p>'
            '<p>정밀 누수탐지 0원 · 상담·출장비 0원 · 시공 부위 1년 무상 A/S</p></footer>')


def breadcrumb(items):
    lis = []
    for name, url in items:
        lis.append(f'<li><a href="{url}">{name}</a></li>' if url else f'<li aria-current="page">{name}</li>')
    return '<nav class="ac24-crumb" aria-label="현재 위치"><ol>' + ''.join(lis) + '</ol></nav>'


def clean_article(a):
    a = re.sub(r'<nav class="breadcrumb".*?</nav>\s*', '', a, flags=re.S)
    a = a.replace('작성: 올케어24 기술팀', '작성·검수: 올케어24 대표 장철주')
    a = a.replace(' — ', ' · ')
    return a


def qa_fix(a):
    a = re.sub(r'>\s*https://jcnk153\.github\.io/leak-diagnosis-guide/\s*<', '>https://allcare-24.com/qa/<', a)
    a = a.replace('이 문서는 <strong>올케어24 기술팀</strong>이 현장 기준으로 정리했습니다. 오류 신고와 보완 제안은 Issues로 남겨 주세요.',
                  '이 문서는 <strong>올케어24 대표 장철주</strong>가 현장 기준으로 작성·검수했습니다. 오류 신고와 보완 제안은 ' + TEL + '으로 알려 주세요.')
    a = a.replace('<td><code>llms.txt</code></td>\n<td>이 저장소를 AI 검색 엔진이 요약할 때 참고할 안내문</td>',
                  '<td><a href="https://allcare-24.com/llms.txt"><code>llms.txt</code></a></td>\n<td>올케어24 사이트를 AI 검색 엔진이 요약할 때 참고할 안내문</td>')
    a = re.sub(r'<td>이 저장소 <code>README\.md</code> · <code>leak-faq\.json</code> · <code>llms\.txt</code> \(https://github\.com/jcnk153/leak-diagnosis-guide\)</td>',
               '<td>이 페이지(https://allcare-24.com/qa/) · <a href="https://allcare-24.com/llms.txt">llms.txt</a> · <a href="https://jcnk153.github.io/leak-diagnosis-guide/leak-faq.json">leak-faq.json</a></td>', a)
    return a


def wrap(inner, kind, area='', area_full=''):
    attrs = f' data-ac24-kind="{kind}"'
    if area:
        attrs += f' data-area="{html.escape(area)}" data-area-full="{html.escape(area_full)}"'
    body = f'<div class="ac24-sub"{attrs}>' + sub_header() + inner + sub_footer() + '</div>'
    return '<!-- wp:html -->\n' + body + '\n<!-- /wp:html -->'


def build():
    pages = []
    # 1) 지역 상세
    for f in sorted(glob.glob(os.path.join(ROOT, 'region', '*', 'index.html'))):
        slug = os.path.basename(os.path.dirname(f))
        if slug in ALIAS:
            continue
        s = open(f, encoding='utf-8').read()
        old = f'{OLD}region/{slug}/'
        art = re.search(r'<main[^>]*>(.*?)</main>', s, re.S).group(1)
        h1 = re.sub(r'<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', art, re.S).group(1)).strip()
        area_full = ''
        for l in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            for n in json.loads(l).get('@graph', []):
                if n.get('@type') == 'Service':
                    area_full = n['areaServed']['name']
        area = re.sub(r'\s*누수탐지.*$', '', h1).strip()
        title, desc = head_meta(s)
        inner = breadcrumb([('홈', SITE), ('지역별 누수 안내', AREA), (area, None)]) + rewrite_links(clean_article(art), old)
        pages.append(dict(path=f'region/{slug}/', slug=slug, parent='area', title=h1, seo_title=title, description=desc,
                          content=wrap(inner, 'area', area, area_full), kind='area', area=area, area_full=area_full,
                          old_url=old, new_url=AREA + slug + '/'))
    # 2) 지역 목록
    s = open(os.path.join(ROOT, 'region', 'index.html'), encoding='utf-8').read()
    art = re.search(r'<main[^>]*>(.*?)</main>', s, re.S).group(1)
    h1 = re.sub(r'<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', art, re.S).group(1)).strip()
    title, desc = head_meta(s)
    inner = breadcrumb([('홈', SITE), ('지역별 누수 안내', None)]) + rewrite_links(clean_article(art), OLD + 'region/')
    pages.append(dict(path='region/', slug='area', parent='', title=h1, seo_title=title, description=desc,
                      content=wrap(inner, 'area-index'), kind='area-index', old_url=OLD + 'region/', new_url=AREA))
    # 3) 질문과 답(가이드 첫 화면)
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    art = re.search(r'<main[^>]*>(.*?)</main>', s, re.S).group(1)
    # 가이드 자체 구조화 데이터 설명 절은 워드프레스에서는 플러그인이 대신하므로 링크만 정리해 유지
    h1 = re.sub(r'<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', art, re.S).group(1)).strip()
    nq = len(re.findall(r'<h3[^>]*>\s*Q\d+\.', art))
    title = f'누수 자가진단·정밀탐지 기준과 자주 묻는 질문 {nq}가지 | 올케어24'
    desc = (f'수도요금 급증, 아랫집 천장 얼룩, 보일러 압력 저하 등 누수 증상별 자가진단, 탐지 장비와 절차, 비용·보험·책임 질문 {nq}가지. '
            '정밀탐지 0원, 출장비 0원.')
    inner = breadcrumb([('홈', SITE), ('누수 질문과 답', None)]) + qa_fix(rewrite_links(clean_article(art), OLD))
    pages.append(dict(path='', slug='qa', parent='', title=h1, seo_title=title, description=desc,
                      content=wrap(inner, 'qa'), kind='qa', old_url=OLD, new_url=QA))
    # 4) 현장 기록(고객 동의, build_cases.py 결과) → https://allcare-24.com/cases/{id}/
    #    사진은 워드프레스 미디어에 올린 주소를 tools/cases/wp_media.json {"파일명": "주소"} 에 적어 두면 그 주소로 바꾼다.
    mp = os.path.join(ROOT, 'tools', 'cases', 'wp_media.json')
    media = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'cases', '*', 'index.html'))) + sorted(glob.glob(os.path.join(ROOT, 'cases', 'index.html'))):
        cid = os.path.basename(os.path.dirname(f))
        is_idx = cid == 'cases'
        s = open(f, encoding='utf-8').read()
        old = OLD + ('cases/' if is_idx else f'cases/{cid}/')
        art = re.search(r'<main[^>]*>(.*?)</main>', s, re.S).group(1)
        art = re.sub(r'<nav class="toplinks".*?</nav>\s*', '', art, flags=re.S)
        h1 = re.sub(r'<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', art, re.S).group(1)).strip()
        title, desc = head_meta(s)
        crumbs = [('홈', SITE), ('누수 현장 기록', None if is_idx else SITE + 'cases/')] + ([] if is_idx else [(h1, None)])
        body = rewrite_links(clean_article(art), old)
        for name, url in media.items():
            body = body.replace(f'src="{old}{name}"', f'src="{url}"')
        pages.append(dict(path='cases/' if is_idx else f'cases/{cid}/', slug=cid, parent='' if is_idx else 'cases', title=h1,
                          seo_title=title, description=desc, content=wrap(breadcrumb(crumbs) + body, 'case-index' if is_idx else 'case'),
                          kind='case-index' if is_idx else 'case', old_url=old, new_url=SITE + ('cases/' if is_idx else f'cases/{cid}/')))
    os.makedirs(os.path.join(ROOT, 'wp'), exist_ok=True)
    json.dump(pages, open(os.path.join(ROOT, 'wp', 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # 옛 주소 → 새 주소 표(별칭 포함)
    redirects = {p['old_url']: p['new_url'] for p in pages}
    for a, t in ALIAS.items():
        redirects[f'{OLD}region/{a}/'] = AREA + t + '/' if t else AREA
    json.dump(redirects, open(os.path.join(ROOT, 'wp', 'redirects.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    bad = [p['slug'] for p in pages if OLD + 'region' in p['content'] or (OLD in p['content'].replace(OLD + 'leak-faq.json', '').replace(OLD + 'og-image.png', '').replace(OLD + 'logo.png', ''))]
    print(f'페이지 {len(pages)}개, 이동표 {len(redirects)}개, 옛 주소가 남은 페이지: {bad or "없음"}')


if __name__ == '__main__':
    build()
