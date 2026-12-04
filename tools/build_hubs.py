#!/usr/bin/env python3
"""권역 허브 랜딩(/area/northwest/, /area/gyeonggi-south/) 생성기 → wp/hubs.json
지역 사실·수도 감면 기준은 tools/local_facts.py(공식 출처·확인일 포함)에서 가져온다. 출동 시간은 "접수 후 30분 내 기사 출발 목표"만 쓴다.
"""
import html, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_facts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 'https://allcare-24.com/'
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_southwest.py'), encoding='utf-8').read()
ns = {"__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_southwest.py")}
exec(SRC.split("AREAS = [")[0], ns)
HEAD, FOOT, CSS = ns['HEAD'], ns['FOOT'], ns['CSS']
E = lambda t: html.escape(t, quote=False)

HUBS = [
 dict(slug='northwest', name='서북권(강서·양천·마포)', short='강서·양천·마포', badge='서울 서북권 24시간 출동',
      areas=[('gangseo', '강서구', '서울특별시 강서구', '마곡·발산·화곡·등촌·가양·방화동'),
             ('yangcheon', '양천구', '서울특별시 양천구', '목동·신정동·신월동'),
             ('mapo', '마포구', '서울특별시 마포구', '아현·공덕·합정·망원·상암·성산동')],
      lead='강서·양천·마포는 1980~90년대 대단지(목동 신시가지 등)와 다세대 밀집지, 재개발 신축이 섞여 있어 같은 물자국도 먼저 볼 배관이 다릅니다.'),
 dict(slug='gyeonggi-south', name='경기 남부(안양·군포·의왕·과천)', short='안양·군포·의왕·과천', badge='경기 남부 24시간 출동',
      areas=[('anyang', '안양시', '경기도 안양시', '만안구·동안구(평촌)'),
             ('gunpo', '군포시', '경기도 군포시', '산본·당동·금정·부곡동'),
             ('uiwang', '의왕시', '경기도 의왕시', '내손·포일·오전·고천동'),
             ('gwachon', '과천시', '경기도 과천시', '중앙·별양·부림·과천동')],
      lead='안양·군포·의왕·과천은 1980~90년대 신도시·대단지와 다가구·다세대 주택이 함께 있고, 시마다 수도요금 누수 감면 기준이 달라 지역별로 확인해야 합니다.'),
]


def card(slug, name, full, dongs):
    d = local_facts.LOCAL.get(slug, {})
    facts = ''.join(f'<li>{E(t)} <span class="src">(<a href="{html.escape(u)}">{E(n)}</a>)</span></li>' for t, u, n in d.get('facts', [])[:2])
    w = d.get('water', {})
    water = f'<p><strong>수도요금 감면 창구:</strong> {E(w["office"])} {E(w["tel"])}</p>' if w.get('office') else ''
    return (f'<article id="hub-{slug}"><h3>{full.replace("서울특별시 ", "서울 ").replace("경기도 ", "")} 누수탐지</h3>'
            f'<p class="ac24-sw-dongs">출동 권역: {dongs}</p><ul>{facts}</ul>{water}'
            f'<p><a href="{S}area/{slug}/">{name} 누수탐지 자세히 보기 (감면 기준·자주 묻는 질문 포함)</a></p></article>')


def build(h):
    cards = ''.join(card(*a) for a in h['areas'])
    names = h['short']
    faq = [(f'{names} 출장비와 정밀 누수탐지 비용은 얼마인가요?', '상담·출장비는 0원이고 정밀 누수탐지는 20만 원입니다. 원인을 찾지 못하면 탐지비를 받지 않으며, 수리비는 원인 확인 뒤 견적으로 먼저 안내합니다.'),
           ('얼마나 빨리 와 주나요?', '서울·경기·인천 출동 권역은 접수 후 30분 내 기사 출발을 목표로 합니다. 도착 시간은 앞선 일정과 교통 상황을 확인한 뒤 안내하며, 도착 시간을 보장하는 뜻은 아닙니다.'),
           ('누수로 늘어난 수도요금은 지역마다 다르게 감면되나요?', '네. 감면 대상·비율·기한이 지역 조례마다 다릅니다. 지역 카드의 상세 페이지에서 관할 기관과 기준을 확인하세요.'),
           ('아랫집 천장 피해는 보험으로 처리할 수 있나요?', '가입한 보험에 일상생활배상책임 특약이 있으면 아랫집 피해 복구비가 보상될 수 있습니다. 내 집 수리비는 이 특약 대상이 아니며, 보상 여부는 약관과 보험사 심사에 따릅니다. 소견서·견적서·작업 전·중·후 사진은 무상으로 발급합니다.'),
           ('수리 후 보증은 어떻게 되나요?', '올케어24가 시공한 부위는 시공 완료 후 2년 동안 무상 A/S를 받으실 수 있습니다.')]
    fq = ''.join(f'<h3>{q}</h3><p>{a}</p>' for q, a in faq)
    inner = (CSS + '<nav class="ac24-crumb" aria-label="현재 위치"><ol><li><a href="https://allcare-24.com/">홈</a></li>'
             f'<li><a href="https://allcare-24.com/area/">지역별 누수 안내</a></li><li aria-current="page">{h["name"]}</li></ol></nav>'
             f'<article><div class="ac24-sw-hero"><span class="ac24-sw-badge">{h["badge"]}</span>'
             f'<h1>{names} 누수탐지, <strong>원인 못 찾으면 탐지비 0원</strong></h1>'
             f'<p class="lead">{h["lead"]} 바닥부터 뜯지 않고 열화상·가스 추적·청음·내시경 장비로 누수 지점을 먼저 찾아 필요한 부분만 고칩니다. 접수 후 30분 내 기사 출발을 목표로 합니다.</p>'
             '<ul class="ac24-sw-pills"><li><b>출장비 0원</b>현장 무료 방문</li><li><b>탐지비 20만 원</b>원인 미발견 시 0원</li>'
             '<li><b>2년 무상 A/S</b>시공 완료 후</li><li><b>보험 서류 발급</b>소견서·견적서·사진</li></ul>'
             '<div class="ac24-sw-btns"><a class="call" href="tel:01064735120">24시간 전화 상담 010-6473-5120</a>'
             '<a class="sms" href="sms:01064735120">사진 보내고 무료 상담</a></div></div>'
             '<p class="updated">최근 업데이트: 2026-12-05 · 작성·검수: 올케어24 대표 장철주</p>'
             f'<section aria-labelledby="hub-areas"><h2 id="hub-areas">{names}은 공식 자료로 보면 어떤 곳인가요?</h2>'
             '<p>지역별 주택 통계와 수도요금 감면 창구를 공식 자료로 정리했습니다(확인일과 출처는 각 항목에 표시).</p>'
             f'<div class="ac24-sw-grid">{cards}</div></section>'
             f'<section aria-labelledby="hub-price"><h2 id="hub-price">{names} 누수탐지 비용과 보증은 어떻게 되나요?</h2><table><caption>올케어24 요금·보증({names} 동일)</caption><tbody>'
             '<tr><th scope="row">상담·출장비</th><td>0원 (24시간 접수)</td></tr><tr><th scope="row">정밀 누수탐지</th><td>20만 원 (원인을 못 찾으면 0원)</td></tr>'
             '<tr><th scope="row">배관 수리·방수</th><td>탐지 후 서면 견적</td></tr><tr><th scope="row">사후 관리</th><td>시공 완료 후 2년 무상 A/S</td></tr>'
             '<tr><th scope="row">보험 청구 서류</th><td>누수 원인 소견서, 상세 견적서, 작업 전·중·후 사진 무상 발급</td></tr></tbody></table></section>'
             f'<section class="faq" aria-labelledby="faq"><h2 id="faq">{names} 고객 자주 묻는 질문</h2>{fq}</section>'
             f'<section aria-labelledby="more"><h2 id="more">함께 보면 좋은 안내</h2><ul><li><a href="{S}area/">서울·경기·인천 69개 지역별 누수탐지 안내</a></li>'
             f'<li><a href="{S}area/southwest/">광명·관악·구로·금천 서남권 안내</a></li><li><a href="{S}guide/">누수 가이드</a></li><li><a href="{S}insurance/">누수 보험 청구 안내</a></li></ul></section></article>'
             '<div class="ac24-sw-sticky" role="complementary" aria-label="빠른 상담"><a class="c" href="tel:01064735120">24시 전화 상담</a><a class="s" href="sms:01064735120">사진 보내고 무료 상담</a></div>')
    areas = '|'.join(a[2] for a in h['areas'])
    attrs = f' data-ac24-kind="service" data-crumb="{h["name"]}" data-crumb-parent="지역별 누수 안내|/area/" data-service="{names} 누수탐지" data-areas="{areas}"'
    return dict(slug=h['slug'], title=f'{names} 누수탐지', menu_order=999,
                seo_title=f'{names} 누수탐지 | 출장 0원·못 찾으면 0원 | 올케어24',
                description=f'{names} 아랫집 천장·화장실·보일러 누수탐지. 출장비 0원, 정밀탐지 20만 원(못 찾으면 0원), 2년 무상 A/S, 보험 서류 발급, 지역별 수도요금 감면 창구 안내.',
                content='<!-- wp:html -->\n<div class="ac24-sub"' + attrs + '>' + HEAD + inner + FOOT + '</div>\n<!-- /wp:html -->')


if __name__ == '__main__':
    out = [build(h) for h in HUBS]
    json.dump(out, open(os.path.join(ROOT, 'wp', 'hubs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for p in out: print(p['slug'], len(p['seo_title']), len(p['description']))
