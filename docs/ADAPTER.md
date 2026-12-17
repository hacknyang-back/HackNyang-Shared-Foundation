# 제품 어댑터와 API

공통 틀은 메뉴, API, 권한을 모른다. 제품이 아래 객체 하나로 알려 준다. 모든 글자는 텍스트로만 들어가고 HTML 로 해석되지 않는다.

## `HN.createShell(자리, 어댑터)`

| 항목 | 필수 | 내용 |
|---|---|---|
| `brand` | ✓ | `{ name, family?, href?, mascot? }`. `name` 은 공식 제품명. `mascot: { src, alt }` 는 제품이 가진 **공식 이미지**. 없으면 무늬 없는 자리만 보인다 |
| `nav` | ✓ | 구역 `{ id, label, icon, items: [화면…] }` 또는 구역 없는 화면 하나. 섞어도 된다 |
| 화면 | | `{ id, label, href, icon?, permission?, disabled? }`. `disabled: '사유'` 는 보이지만 열리지 않고 사유가 풍선말로 나온다 |
| `can(permission, 화면)` | | `false` 면 메뉴에서 뺀다. **표시용이며 보안 경계가 아니다.** 서버가 매번 검사한다 |
| `routing` | | `'hash'` `'path'` 또는 생략(제품이 `shell.setActive(id)`) |
| `onRoute(화면 또는 null)` | | 주소가 가리키는 메뉴가 바뀔 때. `null` = 메뉴에 없는 주소 |
| `active` | | 처음 화면의 id |
| `main` | | 이미 있는 본문 요소. 서버가 HTML 을 만들거나 React 등이 그리는 경우 |
| `target` | | 지금 읽고 바꾸는 대상 `{ name, note?, state?, icon?, onOpen? }`. 모든 화면 상단에 보인다 |
| `actions` | | 상단 작업 `[{ label, icon?, primary?, run }]` 또는 DOM 요소 |
| `search` | | `{ label, shortcut?, onOpen }`. 검색 창은 제품이 만든다 |
| `user` | | `{ name, onLogout? }` |
| `status` | | 하단 바의 DOM 요소들. 없으면 하단 바도 없다 |
| `storagePrefix` | | 메뉴 접기·마지막 화면의 저장 키 앞부분 (기본 `hn`) |
| `lookPicker: false` | | 화면 모드 버튼을 숨김 |

돌려주는 것: `el` `main` `setActive(id)` `setNav(nav)` `setBadge(id, 수)` `setTarget(t)` `setStatus(…요소)` `setUser(u)` `setImmersive(켜기)` `destroy()`.
권한이 바뀌면 `setNav(nav)` 를 다시 부른다. `destroy()` 는 이벤트를 모두 풀고 `main` 을 원래 자리로 돌려놓는다.

**제품 테스트에 넣을 것**: `HN.validateAdapter(어댑터)` 가 `[]` 인지. 빠진 이름, 겹친 id, 등록 안 된 아이콘, 위험한 주소를 문장으로 알려 준다.

### 아이콘

`HN.registerIcons({ 이름: ['path 데이터', …] })` — 24×24, 선으로 그리는 path 데이터만. 이미 아이콘 라이브러리가 있으면 `icon: () => 요소` 로 넘긴다.
내장: menu search close sun moon look logout check alert info lock clock refresh home list chart server data shield user terminal settings ticket box.

### React·Vue·서버 템플릿

프레임워크가 그릴 요소를 `main:` 으로 넘기고 마운트 때 한 번 `createShell`, 언마운트 때 `destroy()`. 틀은 `main` 의 자식을 건드리지 않는다.
틀을 직접 그리고 싶다면 `.hn-*` 클래스와 [DESIGN.md](DESIGN.md) 의 규격만 따른다. **React·Vue 에서 실제로 시험하지는 않았다.**

## 모드

`<script … data-hn-auto data-hn-prefix="dac">` 또는 `HN.initLook({ … })` 을 `<head>` 에서 한 번.

| 옵션 | `data-` 속성 | |
|---|---|---|
| `prefix` | `data-hn-prefix` | 키 `<prefix>.design`, `<prefix>.theme`. 여러 제품이 같은 주소(origin)에 있으면 반드시 다르게 |
| `themeKey` `designKey` | | 이미 쓰던 키를 이어 쓸 때 |
| `design` | `data-hn-design` | 고른 적 없는 브라우저의 레이아웃 (기본 ember) |
| `designs` | `data-hn-designs` | 이 제품이 제공하는 레이아웃. 한 개면 밝기만 고른다 |

`HN.setDesign` `setTheme` `toggleTheme` `getDesign` `getTheme`. 바뀌면 `window` 에 `hn:design`, `hn:theme` 이벤트. 캔버스 차트는 `hn:theme` 에서 다시 그린다.

## 상태 표현 ([규칙](STABILITY.md))

| | |
|---|---|
| `HN.freshness({ staleAfter, watch, onChange })` | `.ok({ at, now, source })` `.fail(사유)` `.el`. 새 값이 없으면 스스로 "갱신 안 됨" 이 된다 |
| `HN.metrics([{ id, label, kind, unit?, href?, thresholds? }])` | `.set(id, { value, judge?, state?, note?, foot? })`. `kind: 'usage'` = 전체를 아는 비율(%), `'value'` = 건수·속도 |
| `HN.verdict()` | `.set([{ label, state, value?, href? }])` → 한 문장과 점검 목록 |
| `HN.block(종류, { title, detail, action })` | `loading` `empty` `error` `denied` `unsupported` |
| `HN.result({ status, title, reason, observed, undo })` | 변경 결과. `success` 는 `observed`(다시 읽은 값)가 있어야 한다 |
| `HN.usageState` `HN.sustained` `HN.gauge` | HADS 1.0.0 그대로. 75/90 %, CPU 는 최근 15개 표본 평균 |

## 덜 일하기 ([원칙](PERFORMANCE.md))

| | |
|---|---|
| `HN.every(ms, fn)` | 탭이 보일 때만 도는 타이머. 앞 요청이 안 끝났으면 건너뛴다. `멈춤함수` 를 돌려준다 |
| `HN.createShare()` | `share(key, fn)` 동시에 같은 읽기는 요청 하나. 변경 뒤에는 `share.drop(key)` |
| `HN.latest()` | `run(fn)` → `{ current, value }`. 늦게 온 이전 응답은 `current: false` |
| `HN.scope()` | `on` `every` `timeout` `observe` `add` `signal` `destroy()` |
| `HN.outlet(요소)` | `show((box, scope) => …)`. 앞 화면 정리, 늦은 화면 버리기, 오류 표시 |
| `HN.mark('data')` `HN.startupReport()` | 시작 시점 기록 |

## 낱말과 브랜드

`<html lang>` 이 `ko` 면 한국어, 아니면 영어. `HN.setLabels({ empty: '접수된 요청이 없습니다' })` 로 바꾼다(키 목록: `src/js/hn-labels.js`).

브랜드 파일은 `dist/brands/_template.css` 를 복사해 **소유자가 정한 공식 색**만 채운다. `python3 tools/check_contrast.py 제품.brand.css` 가 대비와 상태 색 침범을 검사한다.
