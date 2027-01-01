# nomore

서울 연희동의 2인 스테이 노모어 홈페이지입니다. https://nomore.archilable.com

- 국문 `/`, 영문 `/en/`, 일문 `/ja/`, 없는 주소 `/404.html`
- Cloudflare Pages가 `main`의 `dist/` 폴더를 그대로 올립니다. 빌드 명령은 없습니다. `dist/`도 함께 커밋해 주세요.
- 2027년 1월 1일에 디자인을 새로 바꿨습니다. 그 전 사이트는 `before-2027-01-01` 브랜치에 있습니다.

## 고치기

```bash
python3 build.py            # dist/ 를 새로 만듭니다 (Python 표준 라이브러리만 씀)
python3 build.py --preview  # 세 언어를 한 장에 담은 시안 preview/
```

| 고칠 것 | 파일 |
|---|---|
| 화면 글 (세 언어), 하루의 일곱 장면 | `data/text.py` |
| 요금, 비품, 안내, 연락처, 가게 링크 | `data/site.json` |
| 평면도와 누르는 점 | `data/plans.py` |
| 검색 정보 | `data/text.py`(제목·설명), `data/seo/`, `src/static/llms.txt`, `src/static/sitemap.xml` |
| 모양, 움직임 | `src/styles.css`, `src/app.js` |
| 사진 | `src/images/` (WebP, 품질 78 안팎), 크기는 `data/sizes.json` |

`dist/`는 직접 고치지 않습니다. 다시 만들면 지워집니다.

사진과 글꼴 주소 뒤에는 내용에 따라 바뀌는 값이 붙으므로, 같은 이름으로 바꿔 넣어도 새 것이 보입니다.

글에 새 글자가 들어가면 글꼴을 다시 만들어야 합니다. `pyftsubset`(fonttools, brotli)과 Pretendard, Pretendard JP 원본 글꼴이 필요합니다.

```bash
python3 build.py --preview && python3 build.py
PRETENDARD=<woff2 폴더> PRETENDARD_JP=<otf 폴더> bash tools/fonts.sh
python3 build.py
```

## 디자인 규칙

- 무채색에 노랑 하나. 노랑은 첫 화면에서 불빛을 가리키는 선에만 씁니다.
- 첫 화면은 같은 자리에서 찍은 낮과 밤이 천천히 오갑니다. 움직임 줄이기를 켠 기기에서는 멈춥니다.
- 얼굴이 보이는 사진, 큰 제목, 사진 위 동그란 화살표는 쓰지 않습니다. 작은 사진을 늘리지 않습니다.
- 예약은 스테이폴리오로만 연결합니다. 전화와 메일 링크는 휴대폰에서만 겁니다.
