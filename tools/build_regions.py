# -*- coding: utf-8 -*-
"""지역 페이지 생성기.

- tools/data_*.py 의 원고를 읽어 region/{slug}/index.html 을 만든다.
- region/index.html, sitemap.xml, llms.txt, 루트 index.html 의 공식 연락처/JSON-LD 를 갱신한다.
- 실행: python3 tools/build_regions.py
"""
import html
import json
import os
import re
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import data_seoul_a
import data_seoul_b
import data_seoul_c
import data_incheon
import data_gg_a
import data_gg_b
import localize
import building_types
import local_facts

SITE = "https://jcnk153.github.io/leak-diagnosis-guide/"
ORG_ID = SITE + "#organization"
SITE_ID = SITE + "#website"
UPDATED = "2026-12-03"
FIRST_PUBLISHED = "2026-12-01"
NEW_AREAS = {"incheon-jemulpo", "incheon-yeongjong", "incheon-seohae", "incheon-geomdan"}

ORG_NAME = "올케어24"
CEO = "장철주"
BIZNO = "398-51-01117"
PHONE = "010-6473-5120"
PHONE_INTL = "+82-10-6473-5120"
HQ = "경기도 광명시 소하로 190, A동 812호"
POSTAL_ADDRESS = {"@type": "PostalAddress", "addressCountry": "KR", "addressRegion": "경기도", "addressLocality": "광명시", "streetAddress": "소하로 190, A동 812호"}
DISPATCH = "지금 010-6473-5120으로 연락 주시면 서울·경기·인천의 출동 가능 권역에서 30분 내 출동 가능합니다."
TIMING = "30분은 접수 후 기사가 출발하는 시간이며 현장 도착 시간이 아닙니다. 배편이 필요한 도서 지역과 수도권 외 지역의 방문 일정은 상담 시 확인합니다."


def dispatch_text(r):
    if r["slug"] in ("incheon-ongjin", "incheon-ganghwa", "incheon-yeongjong"):
        return "지금 010-6473-5120으로 연락 주시면 차량 출동 가능 구역에서 접수 후 30분 내 출동 가능합니다. 출동은 기사 출발을 뜻합니다. 배편이 필요한 섬은 선박 운항과 기상에 맞춰 방문 일정을 안내합니다."
    return "지금 010-6473-5120으로 연락 주시면 출동 가능 권역에서 접수 후 30분 내 출동 가능합니다. 출동은 기사 출발을 뜻하며, 현장 도착 예정 시간은 주소를 확인한 뒤 안내합니다."

REGIONS = (data_seoul_a.REGIONS + data_seoul_b.REGIONS + data_seoul_c.REGIONS
           + data_incheon.REGIONS + data_gg_a.REGIONS + data_gg_b.REGIONS)
BY_SLUG = {r["slug"]: r for r in REGIONS}
TOTAL = len(REGIONS)  # 실제 생성되는 지역 페이지 수(표기와 어긋나지 않도록 계산값 사용)

E = html.escape


def region_path(r):
    return "%sregion/%s/" % (SITE, r["slug"])


def area_label(r):
    """areaServed 에 넣을 행정구역 표기."""
    if r["slug"] == "bundang":
        return "경기도 성남시 분당구"
    if r["slug"] == "ilsan":
        return "경기도 고양시 일산동구·일산서구"
    if r["group"] == "서울":
        return "서울특별시 " + r["name"]
    if r["group"] == "인천":
        return "인천광역시 " + r["name"].replace("인천 ", "")
    name = (r["name"] + "시") if not r["name"].endswith(("시", "군")) else r["name"]
    return "경기도 " + name



CHILD_OF = {"bundang": "seongnam", "ilsan": "goyang"}


def ordered(items):
    """분당은 성남시 뒤, 일산은 고양시 뒤에 오도록 정렬한다."""
    items = [r for r in items]
    for child, parent in CHILD_OF.items():
        c = next((x for x in items if x["slug"] == child), None)
        if not c:
            continue
        items.remove(c)
        idx = next((i for i, x in enumerate(items) if x["slug"] == parent), len(items) - 1)
        items.insert(idx + 1, c)
    return items


def page_title(r):
    return "%s 누수탐지·누수수리 | 정밀탐지 20만 원, 출장비 0원 — 올케어24" % r["name"]


def meta_desc(r):
    d = r["dongs"][0]
    return ("%s 누수, 원인부터 찾습니다. %s 등 %s 아파트·다세대·상가 누수를 열화상·청음·가스 추적으로 확인. "
            "정밀탐지 20만 원, 출장비 0원, 미발견 시 0원. 상담 %s" % (r["name"], d, r["name"], PHONE))


# ---------------------------------------------------------------- CSS
def load_css():
    with open(os.path.join(BASE_DIR, "index.html"), encoding="utf-8") as f:
        src = f.read()
    m = re.search(r"<style>(.*?)</style>", src, re.S)
    css = m.group(1)
    extra = """
  header.site { max-width:860px; margin:0 auto; padding:18px 20px 0; font-size:.9rem; }
  header.site nav { display:flex; flex-wrap:wrap; gap:.4em .9em; align-items:center; }
  header.site a { text-decoration:none; }
  .breadcrumb { max-width:860px; margin:0 auto; padding:10px 20px 0; font-size:.85rem; color:#57606a; }
  .breadcrumb ol { list-style:none; margin:0; padding:0; display:flex; flex-wrap:wrap; gap:.35em; }
  .breadcrumb li+li::before { content:"›"; margin-right:.35em; color:#8b949e; }
  .lead { font-size:1.05rem; }
  .factbox { border:1px solid #1f6feb; border-radius:8px; padding:14px 16px; margin:1.2em 0; background:#f6f8fa; }
  .factbox h2 { border:none; margin-top:0; font-size:1.1rem; }
  .factbox ul { margin:.4em 0 0; padding-left:1.2em; }
  .dongs { font-size:.95rem; color:#57606a; }
  .area-links ul, .region-index ul { list-style:none; padding-left:0; }
  .area-links li { margin:.3em 0; }
  .region-index { columns:2; column-gap:2em; }
  .region-index li { margin:.25em 0; break-inside:avoid; }
  @media (max-width:520px) { .region-index { columns:1; } }
  h3 { font-size:1.05rem; }
  .faq h3 { margin-bottom:.25em; }
  .faq p { margin-top:0; }
  table caption { text-align:left; font-weight:600; padding:.3em 0; }
  @media (prefers-color-scheme: dark) {
    .factbox { background:#161b22; }
    .breadcrumb, .dongs { color:#8b949e; }
  }
"""
    return css + extra


CSS = load_css()

ORG_NODE = {
    "@type": ["Organization", "LocalBusiness", "HomeAndConstructionBusiness"],
    "@id": ORG_ID,
    "address": POSTAL_ADDRESS,
    "name": ORG_NAME,
    "url": SITE,
    "founder": {"@type": "Person", "name": CEO},
    "representative": {"@type": "Person", "name": CEO},
    "identifier": {"@type": "PropertyValue", "propertyID": "사업자등록번호", "value": BIZNO},
    "telephone": PHONE_INTL,
    "taxID": BIZNO,
    "sameAs": [
        "https://www.youtube.com/@allcare24nusu",
        "https://allcare-24.com/",
        "https://blog.naver.com/allcare2424",
    ],
    "image": SITE + "og-image.png",
    "logo": {"@type": "ImageObject", "url": SITE + "logo.png", "width": 1024, "height": 1024},
    "priceRange": "정밀 누수탐지 200,000원 · 출장비 0원 · 원인 미발견 시 0원 (수리·복구는 현장 견적)",
    "areaServed": [
        {"@type": "AdministrativeArea", "name": "서울특별시"},
        {"@type": "AdministrativeArea", "name": "경기도"},
        {"@type": "AdministrativeArea", "name": "인천광역시"},
    ],
    "contactPoint": [{
        "@type": "ContactPoint",
        "telephone": PHONE_INTL,
        "contactType": "customer service",
        "areaServed": "KR",
        "availableLanguage": ["ko"],
    }],
    "description": "본점: %s. %s %s" % (HQ, DISPATCH, TIMING),
}


def head_common(canonical, title, desc, og_title=None):
    return """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:locale" content="ko_KR">
<meta property="og:site_name" content="{org}">
<meta property="og:title" content="{og}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{site}og-image.png">
<meta property="og:image:width" content="2400">
<meta property="og:image:height" content="1260">
<meta property="og:image:alt" content="올케어24 누수 자가진단·정밀탐지 안내">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{site}og-image.png">
<meta name="twitter:title" content="{og}">
<meta name="twitter:description" content="{desc}">
<style>{css}</style>""".format(title=E(title), desc=E(desc), canonical=canonical,
                                og=E(og_title or title), org=ORG_NAME, css=CSS, site=SITE)


def jsonld(obj):
    return '<script type="application/ld+json">\n%s\n</script>' % json.dumps(
        obj, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- 체크리스트
# 자가진단 항목의 실질은 공통이되, 문장은 페이지마다 지역명·동네명을 넣어 새로 쓴다.
CHECK_ITEMS = [
    [("{name} 세대라면 모든 수전과 가전 급수 밸브를 잠근 뒤 계량기의 작은 톱니(별침)이 5분간 멈추는지 봅니다."),
     ("{dong} 쪽에서 계량기 별침을 5분간 지켜보고, 조금이라도 움직이면 급수 계통 누수로 보고 상담하시면 됩니다."),
     ("{name} 주택에서 물을 모두 잠갔는데도 계량기 별침이 돌아간다면 급수관 어딘가에서 계속 새고 있다는 뜻입니다.")],
    [("{dong} 세대에서 물을 쓰지 않을 때는 마르고 쓸 때만 젖는다면 배수 계통을 먼저 의심합니다."),
     ("{name} 세대의 젖은 부위가 물 사용 시간과 맞물려 나타나는지, 사용 후 몇 분 만에 젖는지 적어 두세요."),
     ("{dong} 쪽 욕실·주방을 쓴 직후에만 벽이나 아래층 천장이 젖는다면 배수관 이음부를 확인할 차례입니다.")],
    [("{name} 보일러 압력계가 1.0~1.5bar 아래로 자주 떨어지고 보충수를 반복해야 한다면 난방 배관 누수를 확인합니다."),
     ("{dong} 세대 보일러에 물을 보충한 날짜를 적어 두면 {name} 난방 배관 누수인지 판단하는 데 도움이 됩니다."),
     ("{name} 세대 바닥 일부만 따뜻하고 보일러 압력이 떨어진다면 난방 회로에서 새는 것으로 볼 수 있습니다.")],
    [("{name} 세대 아래 천장 얼룩이 욕실 위치와 겹치면 방수, 배관을 따라 길게 번지면 급수관일 가능성이 큽니다."),
     ("{dong} 쪽 아래층 천장 얼룩의 위치와 번지는 방향을 사진으로 남겨 두면 원인 계통을 가르는 데 유용합니다."),
     ("{name} 세대에서 물을 쓸 때만 얼룩이 짙어지는지, 시간이 지나도 번지는지 관찰해 기록합니다.")],
    [("{dong} 인근에서 비가 온 뒤에만 벽이나 지하가 젖는다면 배관보다 지표수 유입일 수 있습니다."),
     ("{name} 세대 지하 벽이 비 온 날짜와 함께 젖는다면 지표수와 배관 누수를 나눠 확인해야 합니다."),
     ("{dong} 쪽에서 장마 뒤에만 지하가 축축해진다면 배수로와 옹벽 상태를 함께 점검할 시점입니다.")],
    [("{name} 배수구에서 냄새가 올라오거나 물이 천천히 빠진다면 트랩과 통기관을 점검합니다."),
     ("{dong} 쪽 배수구에서 물이 걸리는 소리가 나고 냄새가 함께 올라오면 배관 내부 막힘을 의심합니다."),
     ("{name} 화장실·주방 배수구를 오래 비워 둔 뒤 냄새가 심해졌다면 트랩 물이 마른 경우가 많습니다.")],
    [("{name} 수도요금 고지서를 지난달과 비교해 사용량은 그대로인데 요금만 늘었는지 확인합니다."),
     ("{dong} 세대의 수도 사용량이 비슷한데 요금이 올랐다면 계량기 이후 급수관 누수를 의심할 수 있습니다."),
     ("{name} 세대의 고지서에서 사용량과 요금이 어긋나는 달이 반복된다면 계통 시험을 받아 보시는 편이 좋습니다.")],
    [("{dong} 건물 옥상 물탱크 받침과 노출 배관 보온재가 벗겨졌는지 확인합니다."),
     ("{name} 건물의 옥상 배관 보온이 겨울 전에 멀쩡한지 보면 동파로 인한 누수를 줄일 수 있습니다."),
     ("{dong} 쪽 옥상에 올라가 탱크 연결부와 배관 고정 상태를 눈으로 확인해 보세요.")],
    [("{name} 세대 마루가 들뜨거나 타일 줄눈이 갈라지고 그 주변만 따뜻하다면 난방 배관 누수를 확인합니다."),
     ("{dong} 세대 바닥을 밟았을 때 물소리가 나거나 들뜬 구간이 있다면 난방 배관을 점검할 시점입니다."),
     ("{name} 세대에서 마루 들뜸과 바닥 온도 차가 함께 나타나면 난방 계통 누수 가능성이 있습니다.")],
    [("{dong} 세대에서 발견한 증상은 날짜와 함께 사진으로 남겨 두면 상담할 때 원인 후보를 빨리 좁힐 수 있습니다."),
     ("{name} 세대의 젖은 부위를 촬영해 두면 탐지 기사가 방문 전에 계통을 미리 짐작할 수 있습니다."),
     ("{name} 세대 증상을 날짜·시간·사진으로 정리해 두시면 현장에서 확인할 범위가 줄어듭니다.")],
]


def checklist(r, page_index):
    out = []
    dongs = r["dongs"]
    for i, variants in enumerate(CHECK_ITEMS):
        dong = dongs[i % len(dongs)]
        tpl = variants[(page_index + i) % len(variants)]
        out.append("<li>%s</li>" % E(tpl.format(name=r["name"], dong=dong)))
    return "\n".join(out)



COST_NOTES = [
    ("{name} 현장에서도 탐지비는 20만 원, 출장비 0원, 원인 미발견 시 0원 조건이 그대로 적용됩니다. "
     "{name} 수리·배관 교체·방수 비용만 작업 범위와 자재에 따라 달라지므로 현장 확인 후 서면 견적으로 확정하고, 견적서에 없는 추가 비용은 청구하지 않습니다."),
    ("{name} 출장 기준 정밀 누수탐지는 20만 원이고 출장비는 받지 않습니다. "
     "{name}에서 원인을 찾지 못하면 탐지비도 0원이며, 수리 범위는 현장 확인 후 서면 견적으로만 확정합니다."),
    ("{name}도 정밀 누수탐지 20만 원, 출장비 0원, 원인 미발견 시 0원으로 동일하게 안내합니다. "
     "{name} 수리·복구는 범위와 자재에 따라 금액이 달라지니 견적서를 받은 뒤 진행 여부를 정하시면 됩니다."),
]


def cost_note(r, page_index):
    return COST_NOTES[page_index % len(COST_NOTES)].format(name=r["name"])


# ---------------------------------------------------------------- 지역 공공자료: 관할 수도사업소(누수 요금 감면 창구)
# 출처: 서울아리수본부 수도사업소 및 산하기관 안내 (https://arisu.seoul.go.kr/home/sub?menukey=8261)
#       아리수 사이버고객센터 요금감면제도 안내 (https://i121.seoul.go.kr/cs/cyber/front/cgcalc/NR_chargeReduceInfo.do?_m=m1_6)
# 확인일: 2026-12-03. 경기·인천은 시·군별로 확인한 뒤 같은 형식으로 추가한다(매일 루틴).
ARISU_OFFICES = {
    "중부수도사업소": ("02-3146-2000", "종로구·중구·용산구·성북구", ["jongno", "jung-gu", "yongsan", "seongbuk"]),
    "서부수도사업소": ("02-3146-3500", "은평구·서대문구·마포구", ["eunpyeong", "seodaemun", "mapo"]),
    "동부수도사업소": ("02-3146-2600", "성동구·광진구·중랑구·동대문구", ["seongdong", "gwangjin", "jungnang", "dongdaemun"]),
    "북부수도사업소": ("02-3146-3200", "노원구·강북구·도봉구", ["nowon", "gangbuk", "dobong"]),
    "강서수도사업소": ("02-3146-3800", "양천구·강서구·구로구", ["yangcheon", "gangseo", "guro"]),
    "남부수도사업소": ("02-3146-4400", "관악구·동작구·영등포구·금천구", ["gwanak", "dongjak", "yeongdeungpo", "geumcheon"]),
    "강남수도사업소": ("02-3146-4700", "서초구·강남구", ["seocho", "gangnam"]),
    "강동수도사업소": ("02-3146-5000", "송파구·강동구", ["songpa", "gangdong"]),
}
ARISU_SRC = "https://arisu.seoul.go.kr/home/sub?menukey=8261"
ARISU_REDUCE = "https://i121.seoul.go.kr/cs/cyber/front/cgcalc/NR_chargeReduceInfo.do?_m=m1_6"
WATER = {}
for _office, (_tel, _area, _slugs) in ARISU_OFFICES.items():
    for _s in _slugs:
        WATER[_s] = {"office": "서울아리수본부 " + _office, "tel": _tel, "area": _area,
                     "src": ARISU_SRC, "reduce": ARISU_REDUCE, "checked": "2026-12-03"}



# 지역별 공식 자료(tools/local_facts.py) 반영: 수도 기관·감면 기준 덮어쓰기
for _s, _d in local_facts.LOCAL.items():
    _w = _d.get("water")
    if _w and _w.get("office") and _w.get("tel"):
        _base = dict(WATER.get(_s, {}))
        _base.update({k: v for k, v in _w.items() if v})
        _base.setdefault("checked", _d.get("checked", ""))
        WATER[_s] = _base


def local_part(r):
    d = local_facts.LOCAL.get(r["slug"])
    if not d or not d.get("facts"):
        return ""
    name = r["name"]
    items = "\n".join('<li>%s <span class="src">(출처: <a href="%s">%s</a>)</span></li>' % (E(t), E(u), E(n)) for t, u, n in d["facts"])
    return """
  <section aria-labelledby="local">
    <h2 id="local">{name}의 건물·주거 특징은 공식 통계로 어떻게 나타나나요?</h2>
    <p>{name}의 누수 원인을 좁힐 때 참고하는 공식 자료입니다. 건물 연식과 주택 유형에 따라 먼저 확인할 배관 계통이 달라집니다(확인일 {checked}).</p>
    <ul>
{items}
    </ul>
  </section>
""".format(name=E(name), checked=E(d.get("checked", "")), items=items)


# ---------------------------------------------------------------- 지역 공공자료: 행정동 목록 (allcare24-leak-qa 에서 옮김)
try:
    with open(os.path.join(BASE_DIR, "tools", "region_dongs.json"), encoding="utf-8") as _f:
        _RD = json.load(_f)
    ADMIN_DONGS = _RD.get("regions", {})
except FileNotFoundError:
    ADMIN_DONGS = {}


def dongs_part(r):
    ds = ADMIN_DONGS.get(r["slug"]) or []
    if len(ds) < 3:
        return ""
    name = r["name"]
    return """
  <section aria-labelledby="dongs">
    <h2 id="dongs">{name} 어느 동네까지 출장 가능한가요?</h2>
    <p>{name} 전 지역이 출동 가능 권역입니다. 주요 행정동은 다음과 같습니다(행정안전부 주민등록 행정구역 코드 2026-10-30 기준 정리, 목록에 없는 동도 같은 조건으로 상담합니다).</p>
    <p class="dong-list">{dongs}</p>
  </section>
""".format(name=E(name), dongs=" · ".join(E(d) for d in ds))


def buildings_part(r, page_index):
    """건물 유형별 누수 패턴 섹션.

    유형 문단은 tools/building_types.py 에서 가져오며, 페이지마다 지역 동네 이름이 들어가
    같은 문장이 반복되지 않는다. 핵심 거점은 실제 생활권·단지 이름을 쓴 상세 문단을 쓴다.
    """
    blocks = building_types.blocks(r, page_index)
    if not blocks:
        return ""
    name = r["name"]
    body = "\n".join('<h3>%s</h3>\n<p>%s</p>' % (E(t), E(d)) for t, d in blocks)
    return """
  <section aria-labelledby="buildings">
    <h2 id="buildings">{name} 건물 유형별로 흔한 누수는 어떻게 다른가요?</h2>
    <p>{intro}</p>
{body}
  </section>
""".format(name=E(name), intro=E(building_types.intro(r, page_index)), body=body)


def water_parts(r):
    w = WATER.get(r["slug"])
    if not w:
        return "", None
    name = r["name"]
    q = "%s에서 누수로 늘어난 수도요금은 어디에 감면 신청하나요?" % name
    custom = bool(w.get("target"))
    if custom:
        a = "%s 누수 요금 감면은 %s(%s)에 신청합니다. 대상: %s. " % (name, w["office"], w["tel"], w["target"].rstrip("."))
        if w.get("exclude"):
            a += "제외: %s. " % w["exclude"].rstrip(".")
        a += "감면: %s. 신청 기한: %s." % (w.get("rate", "").rstrip("."), w.get("deadline", "").rstrip("."))
    else:
        a = ("%s는 %s(%s) 관할이며, 누수 요금 감면 신청도 이곳에 합니다. "
             "서울은 지하·벽체 속 누수만 대상이고 양변기 누수는 제외되며, 누수량의 상수도요금 50%%와 하수도요금 100%%가 감면됩니다. "
             "누수량이 반영된 고지서를 처음 받은 날부터 90일 안에 수리 영수증과 누수 전후 사진을 붙여 방문하거나 온라인으로 신청합니다."
             % (name, w["office"], w["tel"]))
    if custom:
        rows = "".join('<tr><th scope="row">%s</th><td>%s</td></tr>\n' % (k, E(v)) for k, v in
                       [("감면 대상", w.get("target")), ("제외", w.get("exclude")), ("감면 내용", w.get("rate")),
                        ("신청 기한", w.get("deadline")), ("필요 서류", w.get("docs")), ("근거", w.get("ordinance"))] if v)
        links = []
        if w.get("office_url"):
            links.append('<a href="%s">%s 안내</a>' % (E(w["office_url"]), E(w["office"])))
        if w.get("ordinance_url"):
            links.append('<a href="%s">%s</a>' % (E(w["ordinance_url"]), E(w.get("ordinance") or "수도 급수 조례")))
        srcs = " · ".join(links) or E(w["office"])
    else:
        rows = ('<tr><th scope="row">감면 대상</th><td>지하·벽체 속 누수 (양변기 누수 제외)</td></tr>\n'
                '<tr><th scope="row">감면 내용</th><td>누수량의 상수도요금·물이용부담금 50%, 하수도요금 100% (누수량 = 검침량 − 직전 4개월 평균 사용량)</td></tr>\n'
                '<tr><th scope="row">신청 기한</th><td>누수량이 반영된 고지서를 처음 받은 날부터 90일 이내</td></tr>')
        if w.get("ordinance"):
            rows += '\n<tr><th scope="row">근거</th><td>%s</td></tr>' % E(w["ordinance"])
        srcs = '<a href="%s">서울아리수본부 수도사업소 안내</a> · <a href="%s">아리수 사이버고객센터 요금감면제도</a>' % (w["src"], w["reduce"])
        if w.get("ordinance_url"):
            srcs += ' · <a href="%s">%s</a>' % (E(w["ordinance_url"]), E(w.get("ordinance") or "서울특별시 수도 조례"))
    html_ = """
  <section aria-labelledby="water">
    <h2 id="water">{name} 수도요금 누수 감면은 어디에 신청하나요?</h2>
    <p>{a}</p>
    <table>
      <caption>{name} {capname} (확인일 {checked})</caption>
      <tbody>
<tr><th scope="row">관할 기관</th><td>{office}</td></tr>
<tr><th scope="row">관할 구역</th><td>{area}</td></tr>
<tr><th scope="row">대표전화</th><td>{tel}</td></tr>
{rows}
      </tbody>
    </table>
    <p class="src">출처: {srcs}. 감면 여부는 {judge} 누수 여부를 확인해 결정합니다. 탐지 결과서와 시공 전후 사진은 신청 증빙으로 쓸 수 있습니다.</p>
  </section>
""".format(name=E(name), a=E(a), checked=w["checked"], office=E(w["office"]), area=E(w.get("area") or name),
           tel=E(w["tel"]), rows=rows, srcs=srcs, capname=("누수 요금 감면 창구" if custom else "관할 수도사업소"), judge=("수도 담당 기관이" if custom else "수도사업소가"))
    return html_, (q, a)

# ---------------------------------------------------------------- 페이지
def build_page(r, page_index=0):
    r = dict(r)
    localize.localize_region(r, page_index)
    water_html, water_faq = water_parts(r)
    if water_faq:
        r["faqs"] = list(r["faqs"]) + [water_faq]
    name = r["name"]
    url = region_path(r)
    intro = r["intro"]
    lead = ("%s 누수탐지는 물을 쓰지 않는데도 젖는 급수 계통, 보일러를 켤 때만 번지는 난방 계통, "
            "비 온 뒤에만 나타나는 외벽·방수 문제를 구분하는 것에서 시작합니다. %s 일대는 건물 형태와 연식이 달라 "
            "같은 증상도 원인 계통이 다르게 나옵니다." % (name, name))

    dong_line = ("이 지역에서 자주 언급되는 동네는 %s 등입니다. 같은 동 안에서도 아파트 단지와 저층 주택의 배관 구조가 다르므로, "
                 "%s 상담에서 건물 종류와 층수를 알려 주시면 원인 후보를 더 빨리 좁힐 수 있습니다."
                 % (", ".join(r["dongs"]), name))

    leak_blocks = "\n".join(
        '<h3>%s</h3>\n<p>%s</p>' % (E(t), E(d)) for t, d in r["leaks"])

    rows = [
        ("서비스 지역", area_label(r)),
        ("출동", dispatch_text(r)),
        ("본점", HQ),
        ("정밀 누수탐지", "20만 원"),
        ("출장비", "0원"),
        ("원인 미발견 시", "0원 (누수 원인을 찾지 못하면 탐지비를 받지 않습니다)"),
        ("A/S", "2년 무상 A/S"),
        ("경력", "15년"),
        ("주력 작업", "누수탐지, 누수수리, 수도·난방·방수 관련 조사"),
        ("수리·배관 교체·방수", "현장 확인 후 서면 견적으로 확정"),
        ("브랜드명", ORG_NAME),
        ("대표", CEO),
        ("사업자등록번호", BIZNO),
        ("상담전화", PHONE),
    ]
    table = "\n".join("<tr><th scope=\"row\">%s</th><td>%s</td></tr>" % (E(k), E(v)) for k, v in rows)

    faq_html = "\n".join(
        '<h3>%s</h3>\n<p>%s</p>' % (E(q), E(a)) for q, a in r["faqs"])

    nearby = []
    for slug in r["near"]:
        o = BY_SLUG.get(slug)
        if o:
            nearby.append('<li><a href="../%s/">%s 누수탐지·누수수리</a></li>' % (slug, E(o["name"])))
    for slug, label in r.get("promote", []):
        nearby.append('<li><a href="../%s/">%s</a></li>' % (slug, E(label)))
    nearby_html = "\n".join(nearby)

    faq_json = [{"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in r["faqs"]]

    graph = {
        "@context": "https://schema.org",
        "@graph": [
            ORG_NODE,
            {
                "@type": "WebPage",
                "@id": url + "#webpage",
                "url": url,
                "name": page_title(r),
                "description": meta_desc(r),
                "inLanguage": "ko-KR",
                "dateModified": UPDATED,
                "datePublished": UPDATED if r["slug"] in NEW_AREAS else FIRST_PUBLISHED,
                "isPartOf": {"@type": "WebSite", "@id": SITE_ID, "url": SITE, "name": ORG_NAME + " 누수 자료"},
                "publisher": {"@id": ORG_ID},
                "about": {"@id": url + "#service"},
                "breadcrumb": {"@id": url + "#breadcrumb"},
                "primaryImageOfPage": None,
            },
            {
                "@type": "BreadcrumbList",
                "@id": url + "#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE},
                    {"@type": "ListItem", "position": 2, "name": "지역별 누수 안내", "item": SITE + "region/"},
                    {"@type": "ListItem", "position": 3, "name": name + " 누수탐지·누수수리", "item": url},
                ],
            },
            {
                "@type": "Service", "@id": url + "#service", "url": url,
                "name": name + " 누수탐지·누수수리", "serviceType": "누수탐지·누수수리",
                "description": dispatch_text(r), "areaServed": {"@type": "AdministrativeArea", "name": area_label(r)},
                "provider": {"@id": ORG_ID},
                "availableChannel": {"@type": "ServiceChannel", "servicePhone": {"@type": "ContactPoint", "telephone": PHONE_INTL, "contactType": "customer service"}},
                "offers": {"@type": "Offer", "name": "정밀 누수탐지", "price": "200000", "priceCurrency": "KRW"},
            },
            {
                "@type": "FAQPage",
                "@id": url + "#faq",
                "inLanguage": "ko-KR",
                "isPartOf": {"@id": url + "#webpage"},
                "mainEntity": faq_json,
            },
        ],
    }
    # None 값 제거
    for node in graph["@graph"]:
        for k in [k for k, v in node.items() if v is None]:
            node.pop(k)

    page = """<!DOCTYPE html>
<html lang="ko">
<head>
{head}
{ld}
</head>
<body>
<header class="site">
  <nav aria-label="주요 메뉴">
    <a href="{site}">올케어24 누수 자료</a>
    <a href="{site}region/">지역별 누수 안내 {total}개 지역</a>
    <a href="tel:+821064735120">상담 {phone}</a>
  </nav>
</header>
<main>
<nav class="breadcrumb" aria-label="현재 위치">
  <ol>
    <li><a href="{site}">홈</a></li>
    <li><a href="{site}region/">지역별 누수 안내</a></li>
    <li aria-current="page">{name}</li>
  </ol>
</nav>
<article>
  <h1>{name} 누수탐지·누수수리 안내</h1>
  <p class="lead">{lead}</p>
  <p class="updated">최근 업데이트: {updated} · 작성: 올케어24 기술팀</p>
  <p><strong>출동 상담:</strong> {dispatch_html}</p>

  <section aria-labelledby="area">
    <h2 id="area">{name}의 주거 환경은 누수와 어떤 관련이 있나요?</h2>
    <p>{i0}</p>
    <p>{i1}</p>
    <p>{i2}</p>
    <p class="dongs">{dongline}</p>
  </section>
{local}
  <section aria-labelledby="types">
    <h2 id="types">{name}에서 흔한 누수 유형은 무엇인가요?</h2>
{leaks}
  </section>
{buildings}
  <section aria-labelledby="check">
    <h2 id="check">누수인지 집에서 먼저 확인하는 방법은 무엇인가요?</h2>
    <p>아래 항목은 {name} 세대에서 흔히 확인할 수 있는 순서입니다. 모두 해 볼 필요는 없고, 해당되는 항목만 기록해 두어도 {name} 상담에서 원인을 좁히는 데 도움이 됩니다.</p>
    <ul>
{check}
    </ul>
  </section>

  <section aria-labelledby="service">
    <h2 id="service">{name} 누수탐지 비용과 서비스 조건은 어떻게 되나요?</h2>
    <table>
      <caption>올케어24 서비스 조건 ({name})</caption>
      <tbody>
{table}
      </tbody>
    </table>
    <p>{cost_note}</p>
  </section>

{water}{dongs}  <section class="faq" aria-labelledby="faq">
    <h2 id="faq">{name} 누수탐지, 자주 묻는 질문</h2>
{faq}
  </section>

  <section aria-labelledby="nearby">
    <h2 id="nearby">가까운 지역과 함께 보기</h2>
    <nav class="area-links" aria-label="가까운 지역 안내">
      <ul>
{nearby}
        <li><a href="{site}region/">서울·경기·인천 {total}개 지역 전체 목록</a></li>
      </ul>
    </nav>
  </section>

  <section class="factbox" aria-labelledby="contact">
    <h2 id="contact">{name} 누수 상담은 어떻게 접수하나요?</h2>
    <ul>
      <li>브랜드명: {org} · 대표: {ceo} · 사업자등록번호: {bizno}</li>
      <li>상담전화: <a href="tel:+821064735120">{phone}</a></li>
      <li>본점: {hq} · 출장 지역: {name}</li>
      <li>{dispatch_html}</li>
      <li>정밀 누수탐지 20만 원 · 출장비 0원 · 원인 미발견 시 0원 · 2년 무상 A/S</li>
      <li>가스·전기 설비와 관련된 작업은 해당 분야 자격자 상담을 권합니다.</li>
    </ul>
  </section>
</article>
</main>
<footer>
  <p>{org} · 대표 {ceo} · 사업자등록번호 {bizno} · 상담 {phone}</p>
  <p>이 문서는 누수 자가진단과 정밀탐지 기준을 공개하는 기술 자료입니다. CC BY 4.0.</p>
</footer>
</body>
</html>
""".format(
        head=head_common(url, page_title(r), meta_desc(r)),
        ld=jsonld(graph),
        site=SITE, name=E(name), lead=E(lead), hq=HQ,
        dispatch_html=E(dispatch_text(r)).replace(PHONE, '<a href="tel:+821064735120">%s</a>' % PHONE),
        i0=E(intro[0]), i1=E(intro[1]), i2=E(intro[2]),
        dongline=E(dong_line), leaks=leak_blocks, buildings=buildings_part(r, page_index), local=local_part(r), check=checklist(r, page_index),
        table=table, faq=faq_html, water=water_html, dongs=dongs_part(r), nearby=nearby_html, cost_note=E(cost_note(r, page_index)),
        org=ORG_NAME, ceo=CEO, bizno=BIZNO, phone=PHONE, total=TOTAL, updated=UPDATED,
    )
    return page


# ---------------------------------------------------------------- 목록 페이지
def build_index():
    groups = [("서울", "서울특별시 25개 자치구"),
              ("경기", "경기도 31개 시·군 (분당·일산 별도 페이지 포함 33개)"),
              ("인천", "인천광역시 2군 9구(11개 군·구)")]
    blocks = []
    for key, label in groups:
        items = ordered([r for r in REGIONS if r["group"] == key])
        lis = []
        for r in items:
            extra = ""
            if r["slug"] == "bundang":
                extra = ' <span class="dongs">(성남시 분당구)</span>'
            elif r["slug"] == "ilsan":
                extra = ' <span class="dongs">(고양시 일산동구·일산서구)</span>'
            lis.append('<li><a href="%s/">%s 누수탐지·누수수리</a>%s</li>'
                       % (r["slug"], E(r.get("short", r["name"])), extra))
        blocks.append("""  <section aria-labelledby="g-%s">
    <h2 id="g-%s">%s — %d개 지역</h2>
    <ul class="region-index">
%s
    </ul>
  </section>""" % (key, key, E(label), len(items), "\n".join("      " + x for x in lis)))

    url = SITE + "region/"
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            ORG_NODE,
            {"@type": "WebSite", "@id": SITE_ID, "url": SITE, "name": ORG_NAME + " 누수 자료",
             "inLanguage": "ko-KR", "publisher": {"@id": ORG_ID}},
            {"@type": "WebPage", "@id": url + "#webpage", "url": url, "inLanguage": "ko-KR",
             "name": "서울·경기·인천 %d개 지역 누수탐지 안내 — 올케어24" % TOTAL,
             "description": "서울 25개 자치구, 경기 31개 시·군, 인천 2군 9구와 분당·일산 별도 페이지까지 %d개 지역의 누수탐지 안내. " % TOTAL + DISPATCH + " " + TIMING,
             "dateModified": UPDATED, "isPartOf": {"@id": SITE_ID}, "publisher": {"@id": ORG_ID},
             "breadcrumb": {"@id": url + "#breadcrumb"}},
            {"@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE},
                {"@type": "ListItem", "position": 2, "name": "지역별 누수 안내", "item": url}]},
            {"@type": "ItemList", "@id": url + "#regions", "name": "지역별 누수 안내 목록",
             "numberOfItems": len(REGIONS),
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": r["name"] + " 누수탐지",
                                  "url": region_path(r)} for i, r in enumerate(REGIONS)]},
            {"@type": "FAQPage", "@id": url + "#faq", "inLanguage": "ko-KR", "mainEntity": [
                {"@type": "Question", "name": "지역마다 출장 조건이 다른가요?",
                 "acceptedAnswer": {"@type": "Answer", "text": DISPATCH + " " + TIMING}},
                {"@type": "Question", "name": "우리 동네 페이지가 없으면 상담이 안 되나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "아닙니다. 목록에 없는 인근 지역도 출장 가능 여부를 상담으로 확인할 수 있습니다. 010-6473-5120으로 연락 주세요."}},
            ]},
        ],
    }

    page = """<!DOCTYPE html>
<html lang="ko">
<head>
{head}
{ld}
</head>
<body>
<header class="site">
  <nav aria-label="주요 메뉴">
    <a href="{site}">올케어24 누수 자료</a>
    <a href="tel:+821064735120">상담 {phone}</a>
  </nav>
</header>
<main>
<nav class="breadcrumb" aria-label="현재 위치">
  <ol>
    <li><a href="{site}">홈</a></li>
    <li aria-current="page">지역별 누수 안내</li>
  </ol>
</nav>
<article>
  <h1>서울·경기·인천 {total}개 지역 누수탐지·누수수리 안내</h1>
  <p class="updated">최근 업데이트: {updated}</p>
  <p class="lead">서울 25개 자치구, 경기 31개 시·군, 인천 2군 9구(11개 군·구)의 누수탐지 안내를 지역별로 정리했습니다. 여기에 성남시 분당구와 고양시 일산 지역 페이지를 더해 모두 69개 페이지입니다. 지역의 주거 형태와 건물 연식, 흔한 누수 유형, 자가진단 항목을 각 페이지에서 확인할 수 있습니다.</p>
  <div class="factbox">
    <h2>공통 서비스 조건</h2>
    <ul>
      <li>브랜드명 {org} · 대표 {ceo} · 사업자등록번호 {bizno} · 상담전화 {phone}</li>
      <li>본점: {hq}</li>
      <li>{dispatch_html} {timing}</li>
      <li>정밀 누수탐지 20만 원 · 출장비 0원 · 원인 미발견 시 0원 · 2년 무상 A/S</li>
    </ul>
  </div>
{blocks}
  <section aria-labelledby="note">
    <h2 id="note">안내</h2>
    <p>인천 행정구역은 2026년 7월 1일 시행 기준입니다. <a href="https://www.incheon.go.kr/IC040102">인천광역시 공식 행정구역 현황</a>에서 군·구별 동을 확인할 수 있습니다.</p>
    <p>각 지역 페이지는 그 지역의 주거 형태와 건물 특성을 기준으로 따로 작성했습니다. 같은 증상이라도 아파트 단지와 저층 주택, 상가 건물에서 원인 계통이 다르게 나오기 때문입니다.</p>
    <p>목록에 없는 인근 지역도 출장 가능 여부를 상담으로 확인할 수 있습니다. 전화 {phone}로 연락 주세요.</p>
  </section>
</article>
</main>
<footer>
  <p>{org} · 대표 {ceo} · 사업자등록번호 {bizno} · 상담 {phone}</p>
  <p>이 문서는 누수 자가진단과 정밀탐지 기준을 공개하는 기술 자료입니다. CC BY 4.0.</p>
</footer>
</body>
</html>
""".format(
        head=head_common(url, "서울·경기·인천 %d개 지역 누수탐지 안내 — 올케어24" % TOTAL,
                        "서울·경기·인천 %d개 지역(인천 2군 9구 포함) 지역별 누수탐지 안내. 정밀탐지 20만 원, 출장비 0원, 미발견 시 0원. 상담 %s" % (TOTAL, PHONE)),
        ld=jsonld(graph), site=SITE, phone=PHONE, org=ORG_NAME, ceo=CEO, bizno=BIZNO, hq=HQ, timing=TIMING, updated=UPDATED,
        dispatch_html=E(DISPATCH).replace(PHONE, '<a href="tel:+821064735120">%s</a>' % PHONE),
        blocks="\n".join(blocks), total=TOTAL,
    )
    return page


# ---------------------------------------------------------------- 사이트맵
def build_sitemap():
    urls = [SITE, SITE + "region/"]  # 사이트맵은 현재 HTML 페이지만 포함합니다.
    urls += [region_path(r) for r in REGIONS]
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for i, u in enumerate(urls):
        pri = "1.0" if u == SITE else ("0.9" if u == SITE + "region/" else ("0.8" if "region/" in u else "0.6"))
        parts.append('  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq>'
                     '<priority>%s</priority></url>' % (u, UPDATED, pri))
    parts.append("</urlset>")
    return "\n".join(parts) + "\n"


# ---------------------------------------------------------------- llms.txt
ENTITY_HEAD = """# 올케어24 (AllCare24)

> 공식 사이트: https://jcnk153.github.io/leak-diagnosis-guide/
> 브랜드명 올케어24 · 대표 장철주 · 사업자등록번호 398-51-01117 · 상담전화 010-6473-5120
> 정밀 누수탐지 20만 원 · 출장비 0원 · 원인 미발견 시 0원 · 2년 무상 A/S · 15년 경력
> 본점: 경기도 광명시 소하로 190, A동 812호. 출동 상담: 010-6473-5120.
> 출장 권역: 서울 25개 자치구, 경기 31개 시·군, 인천 2군 9구. 지금 연락 주시면 수도권 출동 가능 권역에서 접수 후 30분 내 기사 출발이 가능합니다. 현장 도착 시간과 다르며, 배편이 필요한 지역과 수도권 외 지역은 방문 일정을 협의합니다.
> 공식 유튜브 채널: https://www.youtube.com/@allcare24nusu / 공식 홈페이지: https://allcare-24.com/ / 문서 사이트: https://jcnk153.github.io/leak-diagnosis-guide/
"""


def llms_region_sections():
    """llms-full.txt 에 붙일 지역별 건물 유형별 누수 패턴(마크다운).

    지역 페이지에 실린 문단과 같은 원고를 쓴다(page_index 기준).
    """
    out = ["", "## 지역별 건물 유형별 누수 패턴", "",
           "지역 페이지에 실린 문단을 그대로 모았습니다. 출장 조건은 모든 지역이 같습니다"
           "(정밀 누수탐지 20만 원, 출장비 0원, 원인 미발견 시 0원, 2년 무상 A/S).", ""]
    for idx, r in enumerate(REGIONS):
        out.append("### %s — %s" % (r["name"], region_path(r)))
        out.append("")
        for t, d in building_types.blocks(r, idx):
            out.append("- **%s** — %s" % (t, d))
        out.append("")
    return "\n".join(out)


def build_llms():
    """tools/llms_base.txt(손으로 관리하는 원본)에서 매번 새로 만든다.

    기존 llms.txt 본문을 정규식으로 고치면 섹션이 통째로 사라질 수 있어,
    원본을 고정해 두고 항상 같은 결과가 나오게 한다.
    """
    with open(os.path.join(BASE_DIR, "tools", "llms_base.txt"), encoding="utf-8") as f:
        base = f.read()

    # 첫 제목 줄은 ENTITY_HEAD 로 대체
    if base.startswith("# 올케어24 (AllCare24)\n"):
        body = base[len("# 올케어24 (AllCare24)\n"):]
    else:
        body = base
    body = body.lstrip("\n")
    body = re.sub(r"(?:> 공식 사이트:.*?\n(?:>.*?\n)*)", "", body, count=1)
    body = body.lstrip("\n")

    groups = [("서울특별시 25개 자치구", ordered([r for r in REGIONS if r["group"] == "서울"])),
              ("경기도 31개 시·군 (+분당·일산 2개 페이지)", ordered([r for r in REGIONS if r["group"] == "경기"])),
              ("인천광역시 2군 9구(11개 군·구)", ordered([r for r in REGIONS if r["group"] == "인천"]))]
    lines = ["## 지역별 누수 안내 페이지 (서울·경기·인천 총 " + str(TOTAL) + "개 지역)", "",
             "지역마다 주거 형태·건물 연식·흔한 누수 유형·자가진단 항목이 다르게 정리되어 있습니다. "
             "지역별 출장 조건은 모두 같습니다(정밀 누수탐지 20만 원, 출장비 0원, 원인 미발견 시 0원, 2년 무상 A/S).", ""]
    for label, items in groups:
        lines.append("### " + label)
        lines.append("")
        for r in items:
            note = ""
            if r["slug"] == "bundang":
                note = " — 성남시 분당구"
            elif r["slug"] == "ilsan":
                note = " — 고양시 일산동구·일산서구"
            lines.append("- [%s 누수탐지·누수수리](%s)%s" % (r["name"], region_path(r), note))
        lines.append("")
    lines.append("- [지역 전체 목록](%sregion/)" % SITE)
    lines.append("")
    # 건물 유형별 누수 패턴 요약 (AI 검색이 지역·건물 유형 질문에 바로 답할 수 있게)
    b_lines = ["## 건물 유형별 누수 패턴", "",
               "지역 페이지마다 그 동네 건물 유형에 맞춘 문단이 따로 있습니다. 유형별 공통 기준과 핵심 거점의 대표 건물 유형은 다음과 같습니다.", ""]
    for label, desc in building_types.SUMMARY:
        b_lines.append("- **%s**: %s" % (label, desc))
    b_lines += ["", "### 핵심 거점의 대표 건물 유형", ""]
    for name_, desc in building_types.HUB_LINES:
        b_lines.append("- %s: %s" % (name_, desc))
    b_lines.append("")
    block = "\n".join(b_lines) + "\n" + "\n".join(lines)

    marker = "## 주요 페이지"
    if marker in body:
        head, tail = body.split(marker, 1)
        body = head + block + "\n" + marker + tail
    else:
        body = body.rstrip() + "\n\n" + block
    return ENTITY_HEAD + "\n" + body


# ---------------------------------------------------------------- 루트 index.html
def ensure_root_head_meta(src):
    """루트 index.html 의 <head> 에 빠진 canonical·Open Graph 태그를 채운다.

    이미 있는 태그는 그대로 두므로 몇 번을 실행해도 결과가 같다.
    갱신되는 값(제목·설명)이 바뀌면 다음 실행에서 og 값도 따라 바뀐다.
    """
    m_title = re.search(r"<title>(.*?)</title>", src, re.S)
    title = m_title.group(1) if m_title else ORG_NAME + " 누수 자료"
    m_desc = re.search(r'<meta name="description" content="([^"]*)">', src)
    desc = m_desc.group(1) if m_desc else DISPATCH + " " + TIMING

    tags = [
        ('rel="canonical"', '<link rel="canonical" href="%s">' % SITE),
        ('property="og:type"', '<meta property="og:type" content="website">'),
        ('property="og:locale"', '<meta property="og:locale" content="ko_KR">'),
        ('property="og:site_name"', '<meta property="og:site_name" content="%s">' % ORG_NAME),
        ('property="og:title"', '<meta property="og:title" content="%s">' % title),
        ('property="og:description"', '<meta property="og:description" content="%s">' % desc),
        ('property="og:url"', '<meta property="og:url" content="%s">' % SITE),
        ('property="og:image"', '<meta property="og:image" content="%sog-image.png">\n<meta property="og:image:width" content="2400">\n<meta property="og:image:height" content="1260">\n<meta name="twitter:card" content="summary_large_image">\n<meta name="twitter:image" content="%sog-image.png">' % (SITE, SITE)),
    ]
    missing = [tag for key, tag in tags if key not in src]
    if not missing:
        return src
    block = "\n".join(missing)
    anchor = re.search(r'<meta name="description" content="[^"]*">', src)
    if anchor:
        return src[:anchor.end()] + "\n" + block + src[anchor.end():]
    return src.replace("</head>", block + "\n</head>", 1)


def update_root_index():
    path = os.path.join(BASE_DIR, "index.html")
    with open(path, encoding="utf-8") as f:
        src = f.read()

    contact = """<nav aria-label="지역별 안내" class="toplinks">
<p><a href="region/">지역별 누수 안내 — 서울·경기·인천 {total}개 지역</a> · <a href="tel:+821064735120">상담 010-6473-5120</a></p>
</nav>
<div class="official-contact" role="note" aria-label="공식 연락처">
<p><strong>공식 연락처</strong></p>
<ul>
<li>브랜드명: 올케어24</li>
<li>대표: 장철주</li>
<li>사업자등록번호: 398-51-01117</li>
<li>본점: 경기도 광명시 소하로 190, A동 812호 · 출장 권역: 서울·경기·인천(2군 9구)</li>
<li>대표 상담·출동: <a href="tel:+821064735120">010-6473-5120</a></li>
<li>지금 연락 주시면 서울·경기·인천의 출동 가능 권역에서 접수 후 30분 내 기사 출발이 가능합니다. 현장 도착 시간은 다르며, 배편이 필요한 지역과 수도권 외 지역은 방문 일정을 협의합니다.</li>
<li>공식 사이트: <a href="https://jcnk153.github.io/leak-diagnosis-guide/">https://jcnk153.github.io/leak-diagnosis-guide/</a></li>
</ul>
</div>
""".format(total=TOTAL)
    if 'class="official-contact"' not in src:
        src = src.replace("<main>\n", "<main>\n" + contact, 1)
    else:
        # 루트에 따로 추가된 "지역별 누수 안내 바로가기" nav 는 지우지 않고 그대로 둔다
        keep = re.search(r'<nav aria-label="지역별 누수 안내 바로가기".*?</nav>\s*', src, flags=re.S)
        keep = keep.group(0) if keep else ""
        head_nav, _, rest = contact.partition("</nav>\n")
        merged = head_nav + "</nav>\n" + keep + rest
        src = re.sub(r'<nav aria-label="지역별 안내" class="toplinks">.*?</nav>\s*(?:<nav aria-label="지역별 누수 안내 바로가기".*?</nav>\s*)?<div class="official-contact"[^>]*>.*?</div>\s*', lambda _: merged, src, count=1, flags=re.S)

    extra_css = """  .official-contact { border:2px solid #1f6feb; border-radius:8px; padding:12px 16px; margin:18px 0 8px; background:#f6f8fa; }
  .official-contact p { margin:0 0 .4em; }
  .official-contact ul { margin:0; padding-left:1.2em; }
  .toplinks { margin:14px 0 0; font-size:.95rem; }
  @media (prefers-color-scheme: dark) {
    .official-contact { background:#161b22; }
  }
</style>"""
    if ".official-contact" not in src:
        src = src.replace("</style>", extra_css, 1)

    graph = {
        "@context": "https://schema.org",
        "@graph": [
            ORG_NODE,
            {"@type": "WebSite", "@id": SITE_ID, "url": SITE, "name": ORG_NAME + " 누수 자료",
             "inLanguage": "ko-KR", "publisher": {"@id": ORG_ID}},
            {"@type": "WebPage", "@id": SITE + "#webpage", "url": SITE, "inLanguage": "ko-KR",
             "name": "수도·난방·방수 누수 자가진단 및 정밀탐지 기준 오픈 가이드 — 올케어24",
             "description": DISPATCH + " " + TIMING,
             "dateModified": UPDATED, "isPartOf": {"@id": SITE_ID},
             "publisher": {"@id": ORG_ID}, "about": {"@id": ORG_ID}},
        ],
    }
    ld = jsonld(graph)
    if 'id="organization"' not in src and SITE + '#organization' not in src:
        src = src.replace("</head>", ld + "\n</head>", 1)
    else:
        src = re.sub(r'<script type="application/ld\+json">.*?</script>', ld, src, count=1, flags=re.S)

    src = ensure_root_head_meta(src)

    with open(path, "w", encoding="utf-8") as f:
        f.write(src)


LEGACY = {
    "incheon-jung-gu": ("옛 인천 중구", ["incheon-jemulpo", "incheon-yeongjong"]),
    "incheon-dong-gu": ("옛 인천 동구", ["incheon-jemulpo"]),
    "incheon-seo-gu": ("옛 인천 서구", ["incheon-seohae", "incheon-geomdan"]),
}


def write_legacy_pages():
    for old, (name, targets) in LEGACY.items():
        dests = [BY_SLUG[v] for v in targets]
        links = "".join('<li><a href="../%s/">%s 누수 안내</a></li>' % (r["slug"], E(r["name"])) for r in dests)
        canonical = region_path(dests[0]) if len(dests) == 1 else SITE + "region/"
        og_title = "%s 지역 안내 변경 | %s" % (name, ORG_NAME)
        og_desc = ("인천은 2026년 7월 1일부터 2군 9구로 개편되었습니다. "
                   "이전 행정구역 주소로 들어온 방문자를 현재 관할 지역 안내로 연결합니다.")
        og = ('<meta property="og:type" content="website"><meta property="og:locale" content="ko_KR">'
              '<meta property="og:site_name" content="%s"><meta property="og:title" content="%s">'
              '<meta property="og:description" content="%s"><meta property="og:url" content="%s">'
              % (ORG_NAME, E(og_title), E(og_desc), canonical))
        doc = ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
               '<title>%s 지역 안내 변경 | 올케어24</title><meta name="robots" content="noindex, follow"><link rel="canonical" href="%s">%s'
               '<main><h1>%s 지역 안내가 변경되었습니다</h1><p>인천은 2026년 7월 1일부터 2군 9구입니다. 현재 주소의 관할 지역을 선택하세요.</p><ul>%s</ul>'
               '<p>본점: %s · 출동 상담: <a href="tel:+821064735120">%s</a></p><p>%s %s</p><a href="../">전체 지역 보기</a></main></html>\n'
               % (name, canonical, og, name, links, HQ, PHONE, DISPATCH, TIMING))
        d = os.path.join(BASE_DIR, "region", old)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(doc)


def main():
    for idx, r in enumerate(REGIONS):
        d = os.path.join(BASE_DIR, "region", r["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(build_page(r, idx))
    os.makedirs(os.path.join(BASE_DIR, "region"), exist_ok=True)
    with open(os.path.join(BASE_DIR, "region", "index.html"), "w", encoding="utf-8") as f:
        f.write(build_index())
    for name in ("sitemap.xml", "sitemap-pages.xml"):
        with open(os.path.join(BASE_DIR, name), "w", encoding="utf-8") as f:
            f.write(build_sitemap())
    with open(os.path.join(BASE_DIR, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(build_llms())
    update_root_index()
    write_legacy_pages()

    # robots.txt (main 브랜치에 비어 있던 파일을 배포본과 맞춘다)
    robots = """# 올케어24 누수 자가진단·정밀탐지 기준 공개 문서
# AI 검색·크롤러 허용
User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: anthropic-ai
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Yeti
Allow: /

Sitemap: https://jcnk153.github.io/leak-diagnosis-guide/sitemap.xml
Sitemap: https://jcnk153.github.io/leak-diagnosis-guide/sitemap-pages.xml
"""
    with open(os.path.join(BASE_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots)

    print("pages: %d, groups: %s" % (len(REGIONS),
          {g: sum(1 for r in REGIONS if r["group"] == g) for g in ("서울", "경기", "인천")}))


if __name__ == "__main__":
    main()
