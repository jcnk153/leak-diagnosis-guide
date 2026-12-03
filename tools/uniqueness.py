#!/usr/bin/env python3
"""지역 페이지 고유 문장 비율(다른 지역 페이지에 없는 문장의 비율) 측정.

사용: python3 tools/build_wp.py && python3 tools/uniqueness.py [--json out.json] [--top N]
기준: wp/pages.json 의 지역 69곳 본문(머리글·바닥글 포함). 지역 이름은 X 로 바꿔 비교하므로
      "지역 이름만 바꾼 같은 문장"은 고유 문장으로 치지 않는다. 25자 이하 문장은 제외.
"""
import collections, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sentences(p):
    t = re.sub(r'<[^>]+>', ' ', p['content'])
    t = html.unescape(re.sub(r'\s+', ' ', t))
    a = p['area'].replace('인천 ', '')
    out = []
    for s in re.split(r'(?<=[.?!])\s', t):
        s = s.strip()
        if len(s) > 25:
            out.append(s.replace(p['area'], 'X').replace(a, 'X'))
    return out


def main():
    pages = [p for p in json.load(open(os.path.join(ROOT, 'wp', 'pages.json'), encoding='utf-8')) if p['kind'] == 'area']
    docs = {p['slug']: (p['area'], sentences(p)) for p in pages}
    cnt = collections.Counter(s for _, v in docs.values() for s in set(v))
    rows = []
    for slug, (area, v) in docs.items():
        uniq = sum(cnt[s] == 1 for s in v)
        rows.append({'slug': slug, 'area': area, 'ratio': round(100 * uniq / max(1, len(v)), 1), 'unique': uniq, 'total': len(v)})
    rows.sort(key=lambda r: (r['ratio'], r['slug']))
    avg = round(sum(r['ratio'] for r in rows) / len(rows), 1)
    top = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 10
    print(f'지역 {len(rows)}곳 평균 고유 문장 비율 {avg}% · 최저 {rows[0]["ratio"]}% · 최고 {rows[-1]["ratio"]}%')
    for r in rows[:top]:
        print(f"  {r['ratio']:5.1f}%  {r['area']} ({r['slug']})  {r['unique']}/{r['total']}")
    if '--json' in sys.argv:
        json.dump({'avg': avg, 'rows': rows}, open(sys.argv[sys.argv.index('--json') + 1], 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
