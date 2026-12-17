# HackNyang Shared Foundation

HackNyang 제품들이 같이 쓰는 화면 틀, 상태 표현, 성능·안정성 기준입니다. LAC v1.2.1 에서 검증된 것을 제품과 무관한 형태로 추출했습니다.
프레임워크, 빌드 도구, 외부 네트워크가 필요 없습니다. CSS 한 개와 JS 한 개를 넣으면 됩니다.

**버전 1.0.0.** 패키지 자체는 검증했고, 실제 제품에는 아직 적용하지 않았습니다([검증 기록과 한계](docs/VERIFICATION.md)).

## 먼저 보기

`examples/index.html` 을 브라우저로 엽니다. 서버가 필요 없습니다. 오른쪽 위 "화면 모드"에서 네 가지를 바꿔 볼 수 있습니다.

| | 라이트 | 다크 |
|---|---|---|
| **Ember** — 떠 있는 아이콘 레일, 상단 하위 메뉴, 큰 숫자 | ✓ | ✓ |
| **클래식** — 이름이 보이는 사이드바, 관리 작업 중심 | ✓ | ✓ |

## 제품에 가져오기

```bash
gh release download v1.0.0 -R hacknyang-back/hacknyang-shared-foundation
sha256sum -c hacknyang-shared-foundation-1.0.0.tar.gz.sha256
tar -xzf hacknyang-shared-foundation-1.0.0.tar.gz
python3 hacknyang-shared-foundation-1.0.0/tools/vendor.py /제품/static/hn     # Python 3.10+
```

`vendor.py` 는 `dist/`, `fonts/`, 라이선스를 복사하고 버전과 해시를 `hn-foundation.lock.json` 에 적습니다. 제품의 기존 파일은 덮어쓰지 않습니다.
복사한 파일은 고치지 말고, 바꿀 것은 제품의 CSS 에 씁니다. `vendor.py /제품/static/hn --check` 로 손댄 파일을 찾습니다.

## 제품에서 연결하기

```html
<head>
  <script src="/static/hn/dist/hn-foundation.js" data-hn-auto data-hn-prefix="제품약칭"></script>  <!-- 첫 그리기 전에 저장된 모드 적용 -->
  <link rel="stylesheet" href="/static/hn/dist/hn-fonts.css">
  <link rel="stylesheet" href="/static/hn/dist/hn-foundation.css">
  <link rel="stylesheet" href="/static/제품.brand.css">      <!-- dist/brands/_template.css 를 복사해 공식 색 5개만 -->
  <link rel="stylesheet" href="/static/제품.css">
</head>
<body class="hn"><div id="app"></div><script src="/static/app.js"></script></body>
```

```js
const shell = HN.createShell(document.getElementById('app'), {
  brand: { family: 'HackNyang', name: '제품명', mascot: { src: '/static/mascot.png', alt: '마스코트 이름' } },
  nav: [
    { id: 'overview', label: '개요', icon: 'home', items: [
      { id: 'dashboard', label: '대시보드', icon: 'chart', href: '#/dashboard' },
      { id: 'events', label: '이벤트', icon: 'list', href: '#/events', permission: 'events.read' } ] },
    { id: 'settings', label: '설정', icon: 'settings', href: '#/settings' },
  ],
  can: p => session.permissions.includes(p),      // 메뉴 표시용. 권한 검사는 서버가 한다
  routing: 'hash', storagePrefix: '제품약칭',
  onRoute: item => view.show(pages[item?.id] ?? pages.dashboard),
});
const view = HN.outlet(shell.main);
```

번들러를 쓰는 제품은 `dist/hn-foundation.esm.js` 를 import 합니다. 서버가 HTML 을 만드는 제품은 `main:` 에 기존 본문을 넘깁니다([예제 B](examples/product-b.html)).
터미널처럼 틀이 방해되는 제품은 `dist/hn-tokens.css` 나 `dist/tokens.json` 만 씁니다([예제 C](examples/terminal.html)).

## 문서

| | |
|---|---|
| [docs/ADOPTION.md](docs/ADOPTION.md) | **도입 절차**: 단계 고르기, 제품 유형별 주의점, Orbit 설정 이전, 점검표 |
| [docs/ADAPTER.md](docs/ADAPTER.md) | 제품이 넘기는 것(브랜드·메뉴·권한·지표)과 `HN.*` 전체 목록 |
| [docs/DESIGN.md](docs/DESIGN.md) | 4모드 규격, 반응형, 키보드·접근성 |
| [docs/PERFORMANCE.md](docs/PERFORMANCE.md) | 덜 일하기 원칙과 측정 방법 |
| [docs/STABILITY.md](docs/STABILITY.md) | 정직한 상태 표시와 안전한 변경 |
| [docs/VERIFICATION.md](docs/VERIFICATION.md) | 무엇을 어떻게 확인했고 무엇이 남았나 |
| [PROVENANCE.md](PROVENANCE.md) · [CHANGELOG.md](CHANGELOG.md) | 원본 출처 · 변경 이력 |

## 폴더

```
src/       원본 (css, js 모듈)          tools/     build · vendor · check_contrast · audit_page · release
dist/      제품이 쓰는 파일 (생성물)     tests/     정적 검사, 브라우저 검사, HADS 1.0.0 호환 시험 자료
fonts/     Pretendard, JetBrains Mono   examples/  바로 열리는 예제 3개 (가상의 제품)
```

## 고치고 검증하기

```bash
python3 tools/build.py                        # src/ 를 고친 뒤 dist/ 생성
python3 -m unittest tests.test_static         # Python 만 있으면 됨
pip install -r requirements-dev.txt && playwright install chromium firefox
pytest tests                                  # 정적 + 실제 브라우저
```

라이선스: Apache-2.0. 글꼴은 SIL OFL 1.1 ([NOTICE](NOTICE)).
