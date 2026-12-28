# nomore — 공식 정적 사이트 (`nomore.archilable.com`)

서울 연희동 2인 스테이 **nomore**의 공식 홈페이지입니다. 대표님(아키레이블 베니 님)이 승인한 파인디자인 시안(Pickle 미니앱)을 **호스팅 비종속적 정적 사이트(`dist/`)** 로 옮긴 결과물입니다.

- 도메인(예정): `https://nomore.archilable.com`
- 라우트: `/` (ko) · `/en/` (en) · `/ja/` (ja) · `/404.html`
- 스택: **Python 3.12 표준 라이브러리만으로 동작하는 자체 정적 생성기** (`build.py`). Node/npm 불필요.
- 디자인: 승인 시안의 매트 스톤 그레이 모노톤(`#E6E7E4` / `#CFD1CE` / `#C8CAC7` / `#222422` / 다크 `#191A19`), 소문자 `nomore` Bodoni Moda 워드마크, `nothing is more`, 풀블리드 히어로, 01 STORY / 02 SPACES / 03 LIGHT & HOURS / 04 VOICES / 05 INFORMATION, 예약 밴드, 푸터, 모바일 플로팅 예약 바, 다크 모드.

> **시안 대비 확정 변경 2가지 (2026-12-28 대표님 피드백)**
> 1. **Bodoni Moda 광학 크기 고정**: 승인 시안은 로컬 폰트의 기본 `opsz=11`(굵은 세리프)로 렌더됐으나, 웹폰트의 `opsz` 축이 살아 있으면 큰 글씨에서 `opsz=96`(얇은 Didone)으로 바뀌었습니다. 이를 고정했습니다 — `BodoniModa-latin.woff2` 자체를 `opsz=11`로 인스턴스화했고, CSS에도 `html{font-optical-sizing:none}`을 넣었습니다. 히어로 워드마크·섹션 제목·푸터 워드마크·OG 이미지·아이콘 모두 동일.
> 2. **한글 명조 교체**: Hahmlet → **Noto Serif KR (본명조)**. `--serif`(본문), `--display`의 한글 폴백, 메뉴 라벨(`.mm-nav .mm-label`) 등 Hahmlet을 쓰던 모든 자리를 교체했습니다. 본문 400은 Regular, 제목 500은 **진짜 Medium(500)** 서브셋을 넣어 합성 굵기(faux bold) 없이 렌더됩니다. Pretendard(`--sans`)는 그대로입니다.

## 폴더 구조

```text
work/nomore-site/
├── build.py                     # 정적 빌드 (python3 build.py → dist/)
├── README.md
├── IMAGE-SOURCES.md             # 26장 이미지 출처 매핑 (기존 리서치에서 복사)
├── data/
│   ├── site.json                # ★ 문구·가격·정책·번역·링크·사이트 설정 단일 소스
│   └── font-chars.json          # 글꼴별 실제 사용 글자 기록 (collect_font_chars.py 생성)
├── src/
│   ├── styles.css               # 사이트 CSS + @font-face (unicode-range 분할)
│   ├── app.js                   # 바닐라 JS 인터랙션 (탭·라이트박스·메뉴·아코디언·스크롤 스파이)
│   ├── fonts/                   # 자체 호스팅 WOFF2 10종 + OFL.txt + NOTICES.md
│   ├── images/                  # 원본 이미지 26장 + og/ (OG 이미지 3장, 1200×630)
│   └── static/                  # favicon.ico·favicon.svg·apple-touch-icon.png·icons/·_headers·_redirects·CNAME
├── tools/
│   ├── import_site_data.py      # 최초 1회: mini-app site-data.js → data/site.json
│   ├── build_fonts.py           # 폰트 서브셋 재생성 (fontTools + brotli 필요)
│   └── build_assets.py          # OG 이미지·아이콘 재생성 (Pillow + fontTools 필요)
├── scripts/
│   ├── collect_font_chars.py    # 렌더되는 글자 분류 → data/font-chars.json (Playwright)
│   └── qa.py                    # 로컬 검증 + 스크린샷 + qa-report.json
├── preview/                     # QA 스크린샷 69장 (390×844 / 1440×900, ko/en/ja, 다크, 404)
├── qa-report.json               # 최종 검증 기록 (모든 체크 결과·용량·폰트 로드 내역)
└── dist/                        # ★ 배포 산출물 (통째로 생성됨; 직접 수정하지 말 것)
```

## 빌드

```bash
# 저장소 어디서든 실행 가능
python3 work/nomore-site/build.py
# 또는
cd work/nomore-site && python3 build.py
```

- `dist/`를 지우고 **통째로 다시 생성**합니다: `index.html`, `en/index.html`, `ja/index.html`, `404.html`, `assets/site.css`, `assets/app.js`, `images/`, `fonts/`, `icons/`, `favicon.*`, `apple-touch-icon.png`, `site.webmanifest`, `robots.txt`, `sitemap.xml`, `llms.txt`, `_headers`, `_redirects`, `CNAME`, `.nojekyll`.
- `build.py`는 **외부 패키지 없이** 표준 라이브러리만 사용합니다. `src/`와 `data/site.json`만 있으면 어디서든 동일하게 빌드됩니다.
- `build.py`가 `src/fonts/`, `src/images/og/`, `src/static/` 파일 누락을 확인해 친절한 오류를 냅니다.

## 문구·가격·정책·사진 수정 방법

### 1) 문구·가격·정책·공통 정보
`data/site.json` 한 파일만 고치면 세 언어 페이지가 함께 바뀝니다.

- 공통: `brand`, `links`(스테이폴리오 KR/EN/JP, 인스타그램, 이메일, 전화, 블로그), `rooms[2]`(이름·스펙·요금·편의시설·사진·평면도·alt/설명의 `{ko,en,ja}`), `hours[4]`, `walk[4]`, `rating`, `reviews[3]`, `info[7]`, `site`(도메인·라우트·OG·주소·preloadFonts), `notFound`.
- 언어별 UI 문구: `i18n.ko` / `i18n.en` / `i18n.ja` 아래 `meta`, `ui`, `nav`, `hero`, `story`, `spaces`, `hours`, `voices`, `info`, `footer`, `lightbox`, `menu`.
- `site.json` 수정 후 `python3 build.py`만 실행하면 됩니다.
- **새 글자(새 한글/가나/한자/기호)를 추가했다면** 폰트 서브셋을 갱신하세요:
  ```bash
  python3 build.py
  python3 scripts/collect_font_chars.py   # Playwright 필요 (data/font-chars.json 갱신)
  python3 tools/build_fonts.py            # fontTools+brotli 필요, 폰트 재생성
  python3 build.py
  ```
  (갱신하지 않아도 시스템 폰트로 폴백되지만, 새 글자가 자체 호스팅 폰트 밖에서 렌더됩니다.)

### 2) 사진
- 원본 26장은 `src/images/`에 있습니다(출처: `IMAGE-SOURCES.md`). `dist/images/`로 그대로 복사됩니다.
- 교체할 때는 같은 파일명으로 바꾸거나 `data/site.json`의 `src` 경로를 새 파일명으로 바꾼 뒤 `python3 build.py`.
- `_headers`에서 `/images/*`를 1년 `immutable` 캐시로 두었습니다. 같은 파일명으로 사진을 갈아끼우면 기존 방문자에게 옛 이미지가 보일 수 있으니 **파일명을 바꾸는 것을 권장**합니다(또는 배포 후 Cloudflare 캐시 퍼지).
- OG 이미지·파비콘은 아래처럼 재생성합니다:
  ```bash
  python3 tools/build_assets.py   # Pillow + fontTools 필요 (src/images/og/*.jpg, src/static/*)
  python3 build.py
  ```

### 3) 연락처 링크
- `links.email` = `nomore.wander@gmail.com` (스테이폴리오 공식 목록·기존 시안 데이터에서 확인된 주소) → 사이트 전체 `mailto:nomore.wander@gmail.com`.
- `links.phoneHref` = `tel:+821029360677`, 표시는 `010-2936-0677`. (해외 발신 편의를 위해 국제 표기 유지; 국내 표기 `tel:01029360677`도 같은 번호)
- `links.instagram` = `https://www.instagram.com/nomore_wander/` (기존 승인 시안 그대로).

## 로컬 미리보기

```bash
python3 -m http.server -d work/nomore-site/dist 8000
# http://localhost:8000/       (ko)
# http://localhost:8000/en/    (en)
# http://localhost:8000/ja/    (ja)
# http://localhost:8000/404.html
```

## 배포 (남은 수동 단계)

### 1순위: Cloudflare Pages (무료, 상업 이용 가능, 프레임워크 없음)
1. `work/nomore-site/` 내용을 새 GitHub 저장소 `archilable/nomore`에 올립니다. (`dist/`가 이미 커밋되어 있어야 "빌드 명령 없음" 모드로 바로 배포됩니다. 저장소 루트에 `dist/`가 오도록 `work/nomore-site` 내용을 루트로 복사.)
2. Cloudflare 대시보드 → Workers & Pages → Create → Pages → Connect to Git → `archilable/nomore`.
3. 설정:
   - Framework preset: **None**
   - Build command: **(비움)**
   - Build output directory: **`dist`**
4. Deploy 후 Custom domains → `nomore.archilable.com` 추가 → Cloudflare가 안내하는 CNAME(`nomore.archilable.com` → `<project>.pages.dev`)을 `archilable.com` DNS에 등록.
5. `dist/_headers`(보안 헤더 + 캐시), `dist/_redirects`(`/kr`→`/`, `/ko`→`/`, `/jp`→`/ja/`), `dist/404.html`은 Cloudflare Pages가 자동 인식합니다. `dist/CNAME`은 무시됩니다.
6. 배포 후 확인:
   - `https://nomore.archilable.com/`, `/en/`, `/ja/`, `/robots.txt`, `/sitemap.xml`, `/llms.txt`
   - 응답 헤더(`x-content-type-options`, `cache-control`), `font/woff2` `200`
   - Google Search Console · Naver 서치어드바이저에 `sitemap.xml` 제출
   - (선택) Cloudflare Web Analytics(쿠키리스) 연결, Open Graph 디버거로 카드 확인

> `_headers`의 `/images/*`·`/fonts/*` 캐시는 Cloudflare Pages/Netlify 공용 형식입니다. GitHub Pages는 `_headers`·`_redirects`를 해석하지 않습니다.
> PowerShell/Cloudflare Pages 빌드 환경에서 `build.py`를 돌리지 않고 **커밋된 `dist/`를 그대로 배포**하는 방식이 가장 단순하고 안전합니다.

### 대안: GitHub Pages
- GitHub Actions(`actions/upload-pages-artifact`에 `path: dist`) 또는 `gh-pages` 브랜치에 `dist/` 내용을 올리는 방식.
- 저장소 루트의 `dist/CNAME` 파일에 `nomore.archilable.com`이 들어 있어 커스텀 도메인 연결에 쓸 수 있습니다.
- Actions 빌드를 쓴다면 `python3 build.py` 단계만 추가하면 됩니다 (Python 3.12).

## 검증

```bash
python3 work/nomore-site/scripts/qa.py
# 로컬 http.server + Playwright(Chromium)으로 전체 점검
# 결과: work/nomore-site/qa-report.json, work/nomore-site/preview/*.jpg
```

- 이 워크스페이스에서는 Chromium 공유 라이브러리(`/workspace/work-tmp/debs/...`)와 로컬 폰트를 `qa.py`가 자동으로 환경에 넣습니다. 다른 환경에서는 `pip install playwright && playwright install chromium` 후 실행하세요.
- `qa.py`가 확인하는 항목:
  - 390×844 · 1440×900에서 ko/en/ja 전 화면 스크린샷 + 다크 모드 + 404
  - 320 / 768 / 1024 / 1920px 가로 오버플로 0
  - 콘솔 에러 0, 실패 요청 0, 깨진 이미지 0 (숨겨진 객실 탭의 이미지까지 로드 확인)
  - HTML 소스 grep(JS 없이도 3개 언어 본문 존재, `prompt:`·`data-i18n`·`site-data.js` 잔존 없음)
  - JS 비활성 컨텍스트에서 두 객실·7개 안내 모두 읽힘, 탭 숨김, 본문 노출 확인
  - 탭(클릭·키보드), 라이트박스(첫 사진·다음·이전·평면도 마지막 슬라이드·ESC·객실 2), 모바일 메뉴(열기·ESC·링크 이동), 모바일 아코디언(첫 항목 열림·둘째 클릭), PC 스크롤 시 헤더 솔리드·스크롤 스파이, PC 앵커 클릭, 언어 전환(`/`↔`/en/`↔`/ja/`, `#해시` 유지)
  - 폰트 WOFF2 전부 200·`font/woff2`, 언어별 실제 로드 파일 세트 일치(Bodoni Moda / Noto Serif KR 400·500 / Noto Serif JP / Pretendard 400·500), `font-optical-sizing: none`
  - SEO/GEO: `<html lang>`, title, description, canonical, hreflang(ko/en/ja/x-default), OG/Twitter, JSON-LD `LodgingBusiness`(상세 번지·좌표 없음), `robots.txt`, `sitemap.xml`, `llms.txt`, `site.webmanifest`, OG 1200×630, `_headers`, `_redirects`, `CNAME`, 404
  - 첫 로딩(HTML+CSS+JS+폰트) 및 이미지 용량, 외부 도메인 요청 0

### 최근 검증 결과 요약 (2026-12-28, `qa-report.json`)
- `all_ok: true`, 이슈 없음. 스크린샷 69장.
- 가로 오버플로: 320 / 768 / 1024 / 1920px × 3개 언어 모두 0.
- 콘솔/요청 에러 0, 깨진 이미지 0.
- 폰트: WOFF2 10종 합계 **260,064 bytes (254.0 KiB)** (라이선스 고지 포함 `dist/fonts/` 266,290 bytes). 전부 200.
- 첫 로딩 `HTML+CSS+JS+폰트`(디코딩 바이트, 로컬 무압축 기준):
  - ko **261.7 KB** (폰트 170.3 KB)
  - en **155.7 KB** (폰트 65.4 KB)
  - ja **248.5 KB** (폰트 155.2 KB)
- 초기 뷰포트 부근에서 함께 로드되는 이미지 약 1.14 MB(히어로·스토리·1층 갤러리 등, Chromium lazy-load 여유 범위) / `dist/images/` 전체 3.91 MB (원본 26장 3.55 MB + OG 3장 0.36 MB).
- `dist/` 전체 **4.38 MB** (`4,377,112` bytes).

## 남은 수동 단계 (대표님/메인 에이전트)

- [ ] `dist/` 검토 후 `archilable/nomore` 저장소 생성·푸시 (이 작업에서는 git init/커밋까지만, 원격 없음)
- [ ] Cloudflare Pages 프로젝트 생성(위 설정) + `nomore.archilable.com` CNAME 연결
- [ ] 배포 후 `robots.txt`/`sitemap.xml`/`llms.txt` 접근 및 헤더 확인, Search Console·네이버 서치어드바이저 사이트맵 제출
- [ ] (선택) Cloudflare Web Analytics, OG 디버거 확인
- [ ] 이메일/전화 링크 최종 확인: `nomore.wander@gmail.com`, `tel:+821029360677` (원 브리프에는 점 없는 `nomorewander@gmail.com`, `tel:010-2936-0677`로 적혀 있었으나 스테이폴리오 공식 데이터·기존 시안 기준으로 검증된 주소·국제 표기를 사용했습니다.)
- [ ] (선택) `_headers`에 CSP 추가 여부 검토 — 현재는 인라인 부트 스크립트 2개(`js` 클래스, 모바일 아코디언 초기 접기)가 있어 CSP는 hash/nonce 없이 넣지 않았습니다.

## rev3 변경 (2026-12-28)

대표님 요청 3건을 ko/en/ja 3개 언어에 동일 반영했습니다.

1. **디자인 크레딧** — STORY 본문(`p2` 끝)에 "스테이폴리오 시절 이상묵과 장용해가 함께 디자인했습니다." 문장 추가, 푸터 맨 아래(`footer.design`)에 `디자인 | 이상묵, 장용해(스테이폴리오 시절)`. `curated with ARCHILABLE`은 그대로 유지.
2. **요금** — 스테이폴리오 한국어 요금 기준(2026-12-28 확인: nomore 220,000원~ / nomore wander 270,000원~)에 맞춰 객실 스펙·`priceRange`·`llms.txt` 갱신. 할인가(프로모션)는 적지 않았습니다.
3. **사진 2장 교체** — `hour-morning.jpg` → `hour-morning-window.jpg` (nomore_044, 사람 없음), `wander-09-bath.jpg` → `wander-09-vanity.jpg` (r1244_81613_8, 사람·거울 반사 없음). 기존 파일은 삭제.

> **폰트 파일명 변경(`-v2`)**: 이번 문구로 새 글리프가 들어간 서브셋 4종(`NotoSerifKR-Regular-korean-v2`, `NotoSerifJP-Regular-v2`, `Pretendard-Regular-korean-v2`, `Pretendard-Medium-korean-v2`)은 `/fonts/*` 1년 immutable 캐시 때문에 파일명을 바꿔 재생성했습니다. `tools/build_fonts.py`와 `scripts/qa.py`의 기대 목록도 함께 갱신되어 있습니다. `scripts/qa_rev3.py`는 rev3 3건 전용 검증 스크립트(스크린샷 `preview-rev3/`)입니다.

## 참고

- 라이선스: 폰트는 모두 SIL OFL 1.1 (`dist/fonts/OFL.txt`, `dist/fonts/NOTICES.md`). 사진 출처·권리는 `IMAGE-SOURCES.md` 참고(스테이폴리오 공식 이미지 및 묵사마 블로그 원본).
- 승인 시안과의 비교 스크린샷은 `work/nomore-web-preview/`에, 새 빌드 스크린샷은 `preview/`에 있습니다. 나란히 비교한 `preview/compare-m-ko-01-hero.jpg`, `preview/compare-m-ko-02-story.jpg`, `preview/compare-m-ko-05-hours.jpg`도 있습니다. Bodoni Moda 두께(opsz 11)는 시안과 일치하며, 한글은 Noto Serif KR로 바뀌어 줄바꿈·행 높이가 시안(Hahmlet)과 조금 다를 수 있습니다.
