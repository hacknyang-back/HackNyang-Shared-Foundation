# 변경 이력

[SemVer](https://semver.org/lang/ko/). 토큰·클래스·`HN.*` 이름을 바꾸거나 없애면 MAJOR, 더하면 MINOR, 값과 버그 수정은 PATCH.

## [1.0.0] — 2026-12-17

첫 버전. HackNyang LAC v1.2.1 과 HADS 1.0.0 에서 추출했다([PROVENANCE.md](PROVENANCE.md)).

### 포함
- Ember·클래식 × 라이트·다크 4모드, 제품 어댑터로 만드는 공통 틀(`HN.createShell`).
- 상태 표현: 최신성, 빈 화면·오류·권한, 변경 결과, 지표, 종합 판정.
- 덜 일하기: 숨은 탭에서 멈추는 타이머, 동시 요청 합치기, 늦은 응답 버리기, 정리 범위, 시작 시점 기록.
- 도구: `build.py`, `vendor.py`, `check_contrast.py`, `audit_page.py`. 예제 3개.

### HADS 1.0.0 과 다른 점
- 게이지 링의 길이를 애니메이션하지 않는다. 그 밖에 HADS 화면은 픽셀까지 같다.
- 동작 줄이기(`prefers-reduced-motion`)에서 전환을 `.01ms` 로 줄이는 대신 아예 끈다. `.01ms` 는 모든 속성을 한 프레임 동안 애니메이션해서, 막 나타난 메뉴가 포커스를 받지 못했다.
- `hn-theme.js` 는 `hn-foundation.js` 에 합쳐졌다. `HNTheme` API, 키 `hn.theme`, 이벤트 `hn:theme` 는 그대로다.

### 아직 아닌 것
- 실제 제품에 적용한 적이 없다. 한계 전체는 [docs/VERIFICATION.md](docs/VERIFICATION.md).
