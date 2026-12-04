#!/usr/bin/env python3
"""서남권(광명·관악·구로·금천) 허브 랜딩 /area/southwest/ 원문 생성기 → wp/southwest.json

사용자 제공 카피(2026-12-05)를 바탕으로 하되 사실 확인 원칙을 지킨다.
- 출동 시간: "접수 후 30분 내 기사 출발 목표"만 쓴다(도착 시간·분 단위 보장 표현 금지).
- 거점: 사업자등록증 주소(광명 소하로 190, A동 812호)만 쓴다. 관악구 출동센터는 증빙 전까지 쓰지 않는다.
- 보험: 일상생활배상책임보험은 남에게 준 피해 배상. 내 집 수리비 보상처럼 쓰지 않는다.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 'https://allcare-24.com/'
HEAD = ('<header class="ac24-sub-head"><a class="ac24-sub-brand" href="https://allcare-24.com/">올케어24</a>'
        '<nav aria-label="주요 메뉴"><a href="https://allcare-24.com/">홈</a></nav></header>')
FOOT = ('<footer class="ac24-business"><p><a href="https://allcare-24.com/">올케어24 홈</a></p>'
        '<p><strong>올케어24</strong>, 대표 장철주 · 사업자등록번호 398-51-01117<br>경기도 광명시 소하로 190, A동 812호 · 24시간 연중무휴 상담 '
        '<a href="tel:01064735120">010-6473-5120</a></p>'
        '<p>정밀 누수탐지 20만 원 · 상담·출장비 0원 · 원인 미발견 시 0원 · 시공 후 2년 무상 A/S</p></footer>')
CSS = '''<style>
.ac24-sw-hero{background:linear-gradient(135deg,#0b1f3a,#163b6b);color:#fff;border-radius:16px;padding:clamp(26px,5vw,48px);margin:6px 0 30px}
.ac24-sw-hero h1{color:#fff!important;margin:10px 0 14px}.ac24-sw-hero h1 strong{color:#ffd166}
.ac24-sw-hero .lead{color:#e2e8f0}.ac24-sw-badge{display:inline-block;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.3);padding:5px 12px;border-radius:999px;font-size:14px;font-weight:600}
.ac24-sw-pills{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:18px 0 22px;padding:0;list-style:none}
.ac24-sw-pills li{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);border-radius:10px;padding:12px;text-align:center;font-size:14px;color:#f1f5f9}
.ac24-sw-pills b{display:block;color:#ffd166;font-size:18px}
.ac24-sw-btns{display:flex;flex-wrap:wrap;gap:10px}.ac24-sw-btns a{padding:14px 22px;border-radius:8px;font-weight:800;text-decoration:none}
.ac24-sw-btns .call{background:#e63946;color:#fff!important}.ac24-sw-btns .sms{background:#fff;color:#0f294a!important}
.ac24-sw-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}
.ac24-sw-grid article{border:1px solid #e2e8f0;border-radius:12px;padding:22px;background:#fff}
.ac24-sw-grid h3{margin:0 0 6px}.ac24-sw-dongs{color:#1d63dc;font-weight:600;font-size:15px}
.ac24-sw-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;padding:0;list-style:none}
.ac24-sw-steps li{border:1px solid #e2e8f0;border-radius:10px;padding:18px;background:#f8fafc}
.ac24-sw-sticky{position:fixed;left:0;right:0;bottom:0;z-index:100;background:#fff;border-top:1px solid #e2e8f0;box-shadow:0 -4px 16px rgba(0,0,0,.08);padding:10px 16px;display:grid;grid-template-columns:1fr 1fr;gap:10px}
.ac24-sw-sticky a{text-align:center;padding:13px 8px;border-radius:8px;font-weight:800;color:#fff!important;text-decoration:none}
.ac24-sw-sticky .c{background:#e63946}.ac24-sw-sticky .s{background:#0f294a}
body:has(.ac24-sw-sticky){padding-bottom:76px}
</style>'''

AREAS = [
    ('gwangmyeong', '광명시', '경기도 광명시', '소하동 · 철산동 · 하안동 · 일직동 · 광명동 · 옥길동',
     '올케어24 사업장이 있는 지역입니다. 철산·하안동처럼 1980~90년대에 조성된 아파트 단지는 매립 온수·난방 배관 노후를, 광명역세권·소하동 신축 단지는 난방 분배기와 욕실 방수·이음부 문제를 먼저 나눠 봅니다.',
     ['구축 아파트 매립 온수·난방 배관 누수 위치 추적', '신축 아파트·오피스텔 욕실 방수층과 실리콘 마감 점검', '관리사무소 제출용 누수 원인 소견서·보험 서류 발급']),
    ('gwanak', '관악구', '서울특별시 관악구', '봉천동 · 신림동 · 남현동 (낙성대·서울대입구·신림역 일대)',
     '다가구·다세대 빌라와 원룸이 많아 위아래 세대 배관이 함께 지나가는 경우가 많습니다. 물 사용 시간과 젖는 시간을 세대별로 맞춰 보고, 원인이 된 세대와 배관 계통을 확인한 뒤 고칩니다.',
     ['빌라·원룸 아랫집 천장 물샘 원인 세대 확인', '노후 급수관 연결부·계량기 주변 누수 점검', '임대인·세입자 협의를 돕는 단계별 현장 사진 제공']),
    ('guro', '구로구', '서울특별시 구로구', '구로동 · 개봉동 · 고척동 · 신도림동 · 오류동 · 항동',
     '개봉·고척·오류동 공동주택의 보일러·난방 배관 누수와 구로디지털단지 일대 오피스텔·사무실 천장 배관 누수를 함께 다룹니다. 장비로 위치를 좁혀 바닥과 천장을 여는 범위를 최소화합니다.',
     ['공동주택 보일러 압력 저하·물 보충 반복 원인 점검', '오피스텔·상가 천장 속 급수·배수 배관 누수 탐지', '가스 추적·청음 장비로 위치를 교차 확인해 최소 개구']),
    ('geumcheon', '금천구', '서울특별시 금천구', '가산동 · 독산동 · 시흥동 (가산디지털단지·금천구청 일대)',
     '광명 소하동 사업장과 안양천을 사이에 둔 가까운 지역입니다. 독산·시흥동 다세대 주택과 상가 복합 건물, 가산디지털단지 오피스텔·사무실 누수를 주택부터 상가까지 함께 봅니다.',
     ['다세대 주택·상가 복합 건물 배관 누수 점검', '오피스텔·사무실 급배수 누수 차단과 수리', '수도요금 누수 감면 신청 안내와 보험 서류 발급']),
]
FAQ = [
    ('광명·관악·구로·금천 출장비와 정밀 누수탐지 비용은 얼마인가요?',
     '상담·출장비는 0원이고 정밀 누수탐지는 20만 원입니다. 원인을 찾지 못하면 탐지비를 받지 않으며, 수리비는 범위와 자재를 확인한 뒤 견적으로 먼저 안내합니다.'),
    ('얼마나 빨리 와 주나요?',
     '광명·관악·구로·금천을 포함한 서울·경기·인천 출동 권역은 접수 후 30분 내 기사 출발을 목표로 합니다. 도착 시간은 앞선 일정과 교통 상황을 확인한 뒤 안내하며, 도착 시간을 보장하는 뜻은 아닙니다.'),
    ('다른 업체가 원인을 못 찾았는데 다시 탐지할 수 있나요?',
     '네. 배관별 압력 확인, 가스 추적, 청음, 열화상 확인을 순서대로 적용해 위치를 좁힙니다. 정밀 탐지 후에도 원인을 찾지 못하면 탐지비는 0원입니다.'),
    ('아랫집 천장 피해는 보험으로 처리할 수 있나요?',
     '가입한 보험에 일상생활배상책임 특약이 있으면 아랫집 피해 복구비가 보상될 수 있습니다. 내 집 수리비는 이 특약 대상이 아니며, 보상 여부는 약관과 보험사 심사에 따릅니다. 청구에 필요한 누수 원인 소견서, 상세 견적서, 작업 전·중·후 사진은 무상으로 발급합니다.'),
    ('전화 전에 어떤 사진을 보내면 상담이 빠른가요?',
     '천장이나 벽의 물자국, 보일러 아래 배관(분배기) 전체, 욕실 바닥 줄눈 상태를 찍어 010-6473-5120으로 문자로 보내 주세요. 예상 원인과 점검 범위를 먼저 안내해 드립니다.'),
    ('수리 후 보증은 어떻게 되나요?',
     '올케어24가 수리·시공한 부위는 시공 완료 후 2년 동안 무상 A/S를 받으실 수 있습니다. 적용 부위와 조건은 공사 전에 견적서로 안내합니다.'),
]


def build():
    cards = ''
    for slug, name, full, dongs, desc, items in AREAS:
        li = ''.join(f'<li>{x}</li>' for x in items)
        cards += (f'<article id="sw-{slug}"><h3>{full.replace("서울특별시 ", "서울 ")} 누수탐지</h3>'
                  f'<p class="ac24-sw-dongs">출동 권역: {dongs}</p><p>{desc}</p><ul>{li}</ul>'
                  f'<p><a href="{S}area/{slug}/">{name} 누수탐지 자세히 보기 (관할 수도사업소·감면 기준 포함)</a></p></article>')
    faq = ''.join(f'<h3>{q}</h3><p>{a}</p>' for q, a in FAQ)
    inner = (CSS + '<nav class="ac24-crumb" aria-label="현재 위치"><ol><li><a href="https://allcare-24.com/">홈</a></li>'
             '<li><a href="https://allcare-24.com/area/">지역별 누수 안내</a></li><li aria-current="page">서남권(광명·관악·구로·금천)</li></ol></nav>'
             '<article><div class="ac24-sw-hero"><span class="ac24-sw-badge">광명 소하동 사업장 · 서울 서남권 24시간 출동</span>'
             '<h1>광명·관악·구로·금천 누수탐지, <strong>원인 못 찾으면 탐지비 0원</strong></h1>'
             '<p class="lead">아랫집 천장 물샘, 화장실 바닥 누수, 보일러 압력 저하까지 바닥부터 뜯지 않고 열화상·가스 추적·청음·내시경 장비로 누수 지점을 먼저 찾아 필요한 부분만 고칩니다. 접수 후 30분 내 기사 출발을 목표로 합니다.</p>'
             '<ul class="ac24-sw-pills"><li><b>출장비 0원</b>4개 지역 무료 방문</li><li><b>탐지비 20만 원</b>원인 미발견 시 0원</li>'
             '<li><b>2년 무상 A/S</b>시공 완료 후</li><li><b>보험 서류 발급</b>소견서·견적서·사진</li></ul>'
             '<div class="ac24-sw-btns"><a class="call" href="tel:01064735120">24시간 전화 상담 010-6473-5120</a>'
             '<a class="sms" href="sms:01064735120">천장·분배기 사진 보내고 무료 상담</a></div></div>'
             '<p class="updated">최근 업데이트: 2026-12-05 · 작성·검수: 올케어24 대표 장철주</p>'
             '<section aria-labelledby="sw-areas"><h2 id="sw-areas">광명·관악·구로·금천은 지역별로 무엇을 먼저 보나요?</h2>'
             '<p>올케어24 사업장(경기도 광명시 소하로 190, A동 812호)에서 가까운 서울 서남권 4개 지역의 건물 형태에 맞춰 먼저 확인할 배관 계통을 정리했습니다.</p>'
             f'<div class="ac24-sw-grid">{cards}</div></section>'
             '<section aria-labelledby="sw-price"><h2 id="sw-price">서남권 누수탐지 비용과 보증은 어떻게 되나요?</h2><table><caption>올케어24 요금·보증 (광명·관악·구로·금천 동일)</caption><tbody>'
             '<tr><th scope="row">상담·출장비</th><td>0원 (24시간 접수)</td></tr>'
             '<tr><th scope="row">정밀 누수탐지</th><td>20만 원 (원인을 못 찾으면 0원)</td></tr>'
             '<tr><th scope="row">배관 수리·방수</th><td>탐지 후 누수 부위와 방법을 직접 보여 드리고 서면 견적 안내</td></tr>'
             '<tr><th scope="row">사후 관리</th><td>시공 완료 후 2년 무상 A/S</td></tr>'
             '<tr><th scope="row">보험 청구 서류</th><td>누수 원인 소견서, 상세 견적서, 작업 전·중·후 사진 무상 발급</td></tr>'
             '</tbody></table></section>'
             '<section aria-labelledby="sw-steps"><h2 id="sw-steps">바닥 철거를 줄이는 4단계는 무엇인가요?</h2><ol class="ac24-sw-steps">'
             '<li><strong>1. 배관 압력 확인</strong><br>직수·온수·난방 배관별로 압력을 확인해 어느 계통에서 새는지 먼저 가립니다.</li>'
             '<li><strong>2. 장비 교차 탐지</strong><br>청음, 가스 추적, 열화상, 내시경 장비로 누수 지점을 좁힙니다.</li>'
             '<li><strong>3. 최소 개구 수리</strong><br>확인된 지점만 열어 배관·부속을 교체하고 다시 압력을 확인합니다.</li>'
             '<li><strong>4. 복구와 서류</strong><br>마감 복구 후 A/S 안내와 보험 청구 서류를 전달합니다.</li></ol></section>'
             f'<section class="faq" aria-labelledby="faq"><h2 id="faq">광명·관악·구로·금천 고객 자주 묻는 질문</h2>{faq}</section>'
             '<section aria-labelledby="more"><h2 id="more">함께 보면 좋은 안내</h2><ul>'
             f'<li><a href="{S}area/">서울·경기·인천 69개 지역별 누수탐지 안내</a></li><li><a href="{S}services/ceiling/">천장·아랫집 누수</a></li>'
             f'<li><a href="{S}insurance/">누수 보험 청구 안내</a></li><li><a href="{S}cases/">시공 사례</a></li></ul></section></article>'
             '<div class="ac24-sw-sticky" role="complementary" aria-label="빠른 상담"><a class="c" href="tel:01064735120">24시 전화 상담</a><a class="s" href="sms:01064735120">사진 보내고 무료 상담</a></div>')
    attrs = (' data-ac24-kind="service" data-crumb="서남권(광명·관악·구로·금천)" data-crumb-parent="지역별 누수 안내|/area/"'
             ' data-service="광명·관악·구로·금천 누수탐지" data-areas="경기도 광명시|서울특별시 관악구|서울특별시 구로구|서울특별시 금천구"')
    content = '<!-- wp:html -->\n<div class="ac24-sub"' + attrs + '>' + HEAD + inner + FOOT + '</div>\n<!-- /wp:html -->'
    page = dict(slug='southwest', parent='area', title='광명·관악·구로·금천 누수탐지',
                seo_title='광명·관악·구로·금천 누수탐지 | 출장 0원·못 찾으면 0원 | 올케어24',
                description='광명·관악·구로·금천 아랫집 천장·화장실·보일러 누수탐지. 출장비 0원, 정밀탐지 20만 원(못 찾으면 0원), 2년 무상 A/S, 보험 서류 발급. 접수 후 30분 내 출발 목표.',
                content=content)
    json.dump(page, open(os.path.join(ROOT, 'wp', 'southwest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(page['seo_title']), len(page['description']), len(content))


if __name__ == '__main__':
    build()
