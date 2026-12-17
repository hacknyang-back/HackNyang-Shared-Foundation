# 원본과 변경 기록

원본: `hacknyang-back/linux-administration-center` 태그 `v1.2.1`, 커밋 `bd74b87a3262ea5b0ea2167a0774903e92a0fad999b958d71fc088c01f691568` (Apache-2.0).
그 태그를 풀어 둔 폴더를 **읽기만** 했다. LAC 저장소·릴리스·서비스는 바꾸지 않았다.

| 이 저장소 | 원본(LAC v1.2.1) | 상태 |
|---|---|---|
| `src/css/hn-tokens.css`, `hn-components.css`, `hn-fonts.css`, `brands/_template.css`, `src/js/hn-gauge.js` | `packages/hacknyang-design-system/` (HADS 1.0.0) | **바이트까지 동일** (테스트로 확인) |
| `src/css/hn-gauge.css` | 같은 패키지 | `transition` 한 줄만 변경: 링 길이를 애니메이션하지 않음 (LAC PERFORMANCE.md P6) |
| `src/css/hn-tokens-modes.css` | `lac/static/css/designs.css` 1절 | Ember 값은 그대로, 이름을 `--hn-*` 로. 반투명 색이던 판정 카드의 칩은 같은 결과의 불투명 색으로. Orbit 제외 |
| `src/css/hn-ember.css` | `designs.css` 2·4·6·7·10절 | `.hn-*` 이름으로 옮기고 색 리터럴을 토큰으로 바꿈. LAC 화면 전용 규칙(서비스·토폴로지·Fleet·로그인) 제외 |
| `src/js/hn-look.js` | `js/theme.js` + HADS `hn-theme.js` | 키 이름을 제품이 정함, Orbit 이전 규칙, OS 밝기와 다른 탭 따라가기, 저장소가 막힌 브라우저 |
| `src/js/hn-shell.js` | `js/shell.js` | 새로 씀. 메뉴·아이콘·대상을 어댑터로 받음, 디자인을 바꿔도 DOM 을 다시 만들지 않음 |
| `src/js/hn-runtime.js` | `js/visible.js` 의 `every()` | 겹친 요청 건너뛰기를 더함. `createShare` `latest` `scope` 는 LAC 의 해당 동작(순번 검사, `destroy()`)을 일반화한 새 코드 |
| `src/js/hn-status.js` | `pages/dashboard.js`, `dashboard-views.js`, `app.js` 의 `route()` | 판정·최신성·페이지 교체 규칙을 일반화한 새 코드 |
| `tools/check_contrast.py` | `scripts/check_designs.py` | 4모드와 제품 브랜드 파일용으로 바꿈 |
| `tools/build.py` | `scripts/build_design_package.py` 의 생성·`--check` 방식 | 새로 씀 |
| `tests/fixtures/hads-1.0.0/` | HADS 1.0.0 | 호환 시험용 원본. 저장소와 릴리스 압축 파일에는 들어 있고, `dist/` 와 `vendor.py` 가 제품에 복사하는 파일에는 없음 |
| `fonts/` | `lac/static/vendor/fonts/` | 동일 (SIL OFL 1.1) |

## 가져오지 않은 것

- 마스코트 이미지(Prompt)와 LAC 브랜드 파일, Orbit, LAC 의 메뉴·화면·API·root 헬퍼·캐시·인증·DB.
- **LAC `js/ui.js` 의 아이콘.** LAC 문서는 자체 제작으로 적고 있지만 일부 path(`activity`, `package` 등)가 공개 아이콘 세트 Feather(MIT)·Lucide(ISC)와 같은 모양으로 보인다.
  출처를 확인할 수 없어 쓰지 않았고, 이 패키지의 아이콘(`src/js/hn-dom.js`)은 새로 그렸다.
  단, 시험 자료 `tests/fixtures/hads-1.0.0/examples/` 의 HADS 예제 HTML 은 원본 그대로이므로 그 안의 기호도 원본 그대로다. LAC 쪽 표기는 LAC 에서 따로 확인할 일이다.
- 예제의 제품 이름·색·표식·숫자는 모두 지어낸 것이다. LAC 이외 제품의 공식 색과 마스코트는 받지 않았고 추정하지 않았다.
