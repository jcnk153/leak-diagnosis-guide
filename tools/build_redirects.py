#!/usr/bin/env python3
"""gh-pages(공개 가이드 주소)용 이동 안내 페이지 생성기.

2026-12-03 가이드 공개 주소를 allcare-24.com 으로 옮겼다. 깃허브 페이지는 서버 301 이동을 지원하지 않으므로
옛 주소마다 (1) 대표 주소(canonical)를 새 주소로 지정하고 (2) 0초 meta refresh 와 (3) 화면 안내 링크를 둔다.

사용: python3 tools/build_wp.py && python3 tools/build_redirects.py
결과: dist_redirect/  (gh-pages 에 이 폴더 안의 파일만 올린다. 경로 그대로)
"""
import html, json, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = 'https://jcnk153.github.io/leak-diagnosis-guide/'
OUT = os.path.join(ROOT, 'dist_redirect')
TODAY = datetime.date.today().isoformat()


def stub(old, new, title):
    t = html.escape(title)
    n = html.escape(new, quote=True)
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t} | 올케어24 (주소 이전)</title>
<link rel="canonical" href="{n}">
<meta http-equiv="refresh" content="0; url={n}">
<meta name="description" content="이 안내는 올케어24 공식 홈페이지 allcare-24.com 으로 옮겼습니다. 새 주소: {n}">
<meta property="og:url" content="{n}">
<script>location.replace({json.dumps(new)});</script>
</head>
<body style="font-family:sans-serif;line-height:1.7;max-width:640px;margin:48px auto;padding:0 16px">
<h1>{t}</h1>
<p>이 안내는 올케어24 공식 홈페이지로 옮겼습니다. 잠시 후 자동으로 이동합니다.</p>
<p><a href="{n}">{n}</a></p>
<p>올케어24 · 대표 장철주 · 사업자등록번호 398-51-01117 · 24시간 상담 <a href="tel:050713335120">0507-1333-5120</a></p>
</body>
</html>
'''


def main():
    pages = json.load(open(os.path.join(ROOT, 'wp', 'pages.json'), encoding='utf-8'))
    redirects = json.load(open(os.path.join(ROOT, 'wp', 'redirects.json'), encoding='utf-8'))
    titles = {p['old_url']: p['title'] for p in pages}
    os.makedirs(OUT, exist_ok=True)
    files = []
    for old, new in redirects.items():
        rel = old[len(OLD):]
        path = os.path.join(OUT, rel, 'index.html')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', encoding='utf-8').write(stub(old, new, titles.get(old, '지역 누수 안내')))
        files.append(os.path.relpath(path, OUT))
    # 사이트맵: 검색엔진이 옛 주소를 다시 읽어 새 주소를 알아채도록 당분간 옛 주소를 오늘 날짜로 유지
    urls = [o for o in redirects if not any(a in o for a in ('incheon-dong-gu', 'incheon-jung-gu', 'incheon-seo-gu'))]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += ''.join(f'  <url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>\n' for u in urls) + '</urlset>\n'
    for n in ('sitemap.xml', 'sitemap-pages.xml'):
        open(os.path.join(OUT, n), 'w', encoding='utf-8').write(sm)
        files.append(n)
    note = ('# 올케어24 누수 가이드 (주소 이전 안내)\n\n'
            '> 이 가이드는 2026-12-03 올케어24 공식 홈페이지로 옮겼습니다. 인용과 요약은 새 주소를 사용해 주세요.\n\n'
            '- 누수 질문과 답: https://allcare-24.com/qa/\n'
            '- 지역별 누수 안내(서울·경기·인천 69곳): https://allcare-24.com/area/\n'
            '- 사이트 요약: https://allcare-24.com/llms.txt\n'
            '- 전체 질문과 답: https://allcare-24.com/llms-full.txt\n'
            '- 공개 데이터(JSON): https://jcnk153.github.io/leak-diagnosis-guide/leak-faq.json\n\n'
            '올케어24 · 대표 장철주 · 사업자등록번호 398-51-01117 · 경기도 광명시 소하로 190, A동 812호 · 24시간 상담 0507-1333-5120\n')
    for n in ('llms.txt', 'llms-full.txt'):
        open(os.path.join(OUT, n), 'w', encoding='utf-8').write(note)
        files.append(n)
    json.dump(sorted(files), open(os.path.join(ROOT, 'wp', 'redirect_files.json'), 'w'), ensure_ascii=False, indent=1)
    print(f'이동 안내 {len(redirects)}개, 파일 {len(files)}개 → dist_redirect/')


if __name__ == '__main__':
    main()
