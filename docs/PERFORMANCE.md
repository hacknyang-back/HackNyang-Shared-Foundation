# 덜 일하기 — 공통 성능 원칙

LAC v1.1.0 → v1.2.1 에서 **측정으로 확인된** 것만 원칙으로 옮겼다. 아래 "LAC 근거" 의 수치는 LAC 의 환경에서 잰 LAC 의 값이며, 다른 제품에서 같은 효과를 약속하지 않는다.

| 원칙 | LAC 근거 | 이 패키지 |
|---|---|---|
| **쓰지 않는 것은 요청하지 않는다.** 첫 화면 경로의 응답부터 확인 | 매 화면이 받던 111 KB 중 쓰는 것은 353 B | 원칙만 |
| **같은 질문은 한 번에 하나** | 같은 시점의 중복 실행과 순차 요청이 토폴로지 화면을 758 ms 로 만듦 → 독립 요청을 동시에 보내 377 ms | `createShare()` |
| **숨은 탭은 멈춘다.** 돌아오면 즉시 한 번 읽는다 | 대시보드·프로세스·로그가 숨어서도 요청 → 0건 | `every()` |
| **느린 서버에 겹쳐 묻지 않는다** | (이 패키지에서 더한 것) | `every()` |
| **떠난 화면은 아무것도 남기지 않는다** | 설정 화면의 리스너 하나가 방문마다 노드 193개를 붙잡음 | `scope()`, `outlet()` |
| **자주 바뀌는 값은 애니메이션하지 않는다** | 2초마다 바뀌는 링의 0.35초 전환이 유휴 CPU 4.7 % 중 대부분 → 1.3 % | 게이지 CSS |
| **바뀐 곳만 그린다** | 화면 틀은 그대로 두고 값만 갱신 | 하위 메뉴는 구역이 바뀔 때만, 레이아웃 전환은 속성 하나만 |
| **정적 파일은 압축하고 미리 알린다** | 글꼴을 뺀 전송량 531 → 159 KB | 원칙만. 아래 "정적 파일" |
| **기억한 값은 근거가 같을 때만, 기억했다고 밝힌다** | 파일의 해시가 그대로일 때만 재사용, 출처에 `[cached …]` | 구현 없음. 표시는 `freshness` 의 `source: 'cached'` |

## 공통화하지 않은 것

systemd 유닛 읽기, root 헬퍼 확인 생략, `apt` 결과 기억은 LAC 만의 병목이었다. **자기 제품에서 먼저 재고**, 그 제품의 병목만 고친다.
캐시도 공통 코드로 제공하지 않는다. 무엇이 바뀌면 버려야 하는지는 제품만 안다. 만들 때는 LAC 의 네 가지를 지킨다: 무효화 근거, 최대 수명, 실패는 기억하지 않기, **변경 작업의 검증은 캐시를 쓰지 않기**.

## 쓰는 법

```js
const share = HN.createShare();
function dashboard(box, scope) {                 // HN.outlet(shell.main).show(dashboard)
  const fresh = HN.freshness({ staleAfter: 10000 });
  scope.add(fresh.destroy);
  const read = () => share(`metrics:${target.id}`, () => getJSON(`…`, { signal: scope.signal }))
    .then(x => { if (!scope.destroyed) { draw(x); fresh.ok({ at: x.at, now: x.now }); } }, e => { if (!scope.destroyed) fresh.fail(e); });
  scope.every(2000, read);
  return read();
}
```

- `share` 의 key 에는 답을 바꾸는 모든 것(대상, 사용자, 조건)을 넣는다. **읽기에만** 쓴다. 변경 요청은 합치지 않고, 끝나면 `share.drop(key)`.
- 대상(서버·계정)을 바꾸는 제품은 `HN.latest()` 로 이전 대상의 늦은 응답을 버린다.
- 공유하는 요청에 한 화면의 `signal` 을 주면 그 화면이 떠날 때 다른 화면의 요청도 끊긴다. 둘이 함께 쓰는 읽기에는 `signal` 을 주지 않는다.

## 정적 파일

- `hn-foundation.css` 와 `.js` 는 gzip 또는 brotli 로 보낸다. 세션 비밀을 담은 응답은 압축하지 않는다(BREACH).
- 파일 이름이나 주소에 버전을 넣고 길게 캐시한다.
- **글꼴이 가장 비싸다.** Pretendard 는 2.06 MB 이고, 예제 A 는 글꼴이 있을 때 실제 값 표시까지 638 ms, 없을 때 342 ms 였다(이 개발 VM, GPU 없는 headless Chromium, 6회 중앙값).
  한글 글꼴을 이미 제공하는 제품이나 좁은 회선에서는 `hn-fonts.css` 를 빼도 된다. 시스템 글꼴로 보인다. 서브셋은 OFL 의 예약 글꼴명 때문에 이름을 바꿔야 해서 하지 않았다.

## 재는 법

```bash
python3 tools/audit_page.py http://127.0.0.1:포트/ --prefix 제품약칭 --routes '#/dashboard,#/events' --state login.state.json
```

누르지 않고 열고 읽기만 한다. 4모드 × 4개 폭의 넘침, 스크립트 오류, 이름 없는 버튼, 숨은 탭의 요청, 10바퀴 뒤 남은 노드·리스너, 시작 시점(5회 중앙값)을 알려 준다.

- 실제 값이 보인 순간 `HN.mark('data')`, 주요 작업이 가능해진 순간 `HN.mark('interactive')`.
- 같은 기계에서 이전 코드와 번갈아 5회 이상, 중앙값과 범위로 적는다. 다른 기계의 숫자와 비교하지 않는다.
- 나빠진 값도 적는다. 효과가 확인되지 않은 최적화는 넣지 않는다.

## 이 패키지의 크기 예산 (테스트가 지킴)

| | 원본 | gzip -9 |
|---|---|---|
| `hn-foundation.css` | ≤ 60 KB | ≤ 11.5 KB |
| `hn-foundation.js` | ≤ 44 KB | ≤ 15.5 KB |
| `hn-tokens.css` (토큰만) | ≤ 8.5 KB | ≤ 2.7 KB |
