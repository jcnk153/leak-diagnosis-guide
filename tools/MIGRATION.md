# 공개 주소 이전 (2026-12-03)

가이드의 공개 주소를 올케어24 공식 홈페이지로 옮겼다. 이 저장소(main)는 이제 **원문 생성기**이고, 공개 페이지는 allcare-24.com 에 있다.

| 옛 주소 (깃허브 페이지) | 새 주소 (워드프레스) |
|---|---|
| https://jcnk153.github.io/leak-diagnosis-guide/ | https://allcare-24.com/qa/ |
| .../region/ | https://allcare-24.com/area/ |
| .../region/{slug}/ (69곳) | https://allcare-24.com/area/{slug}/ |
| .../region/incheon-dong-gu/ | https://allcare-24.com/area/incheon-jemulpo/ |
| .../region/incheon-jung-gu/, incheon-seo-gu/ | https://allcare-24.com/area/ |

## 작업 순서 (매일 루틴 포함)
1. 원문 생성: `python3 tools/build_regions.py && python3 tools/build_root.py && python3 tools/build_cases.py`
2. 워드프레스용 변환: `python3 tools/build_wp.py` → `wp/pages.json`
3. 게시: allcare-24.com 관리자 화면(로그인 상태)에서 `wpApiSettings.nonce` 로 REST 호출.
   - 부모 페이지: slug `area`(ID 86), `qa`(ID 87). 지역은 parent=86, slug={slug}.
   - 바뀐 페이지만 `POST /wp-json/wp/v2/pages/{id}` 에 `content`, `title`, `meta.jetpack_seo_html_title`, `meta.advanced_seo_description` 갱신. 템플릿은 `template-blank`.
   - 구조화 데이터(WebPage·BreadcrumbList·Service·FAQPage), 제목·설명·OG, 사이트맵(`/sitemap-ac24.xml`), llms.txt 는 플러그인 `allcare24-schema` 가 본문에서 자동으로 만든다. 본문의 `<div class="ac24-sub" data-ac24-kind=...>` 표시와 "자주 묻는 질문" h2 아래 h3/p 구조를 지켜야 한다.
4. 깃허브 페이지(gh-pages)는 이동 안내만 둔다: `python3 tools/build_redirects.py` → `dist_redirect/` 안의 파일만 gh-pages 에 올린다. 원문 HTML(index.html, region/*)을 gh-pages 에 다시 올리지 않는다.
5. 색인: IndexNow 는 host `allcare-24.com`, key `ac24f3b9c27e4d1a8e6b5c0d9f2a7e13`, keyLocation `https://allcare-24.com/ac24f3b9c27e4d1a8e6b5c0d9f2a7e13.txt`. 서치 콘솔 속성은 `https://allcare-24.com/`.

## 유지 기한
- 옛 주소 이동 안내와 옛 주소 사이트맵은 최소 2027-06-03까지 유지한다(검색엔진이 새 주소로 옮겨 가는 기간).
- `leak-faq.json`, `logo.png`, `og-image.png`, IndexNow 키 파일은 gh-pages 에 그대로 둔다.
