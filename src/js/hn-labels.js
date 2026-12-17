// The few words the shared parts say themselves. Korean and English are built in; a product may replace any of them.
const WORDS = {
  menu: ['메뉴', 'Menu'], openMenu: ['메뉴 열기/닫기', 'Open or close the menu'], skip: ['본문으로 건너뛰기', 'Skip to content'], pages: ['{s} 화면', '{s} pages'],
  look: ['화면 모드', 'Appearance'], ember: ['Ember', 'Ember'], emberNote: ['아이콘 레일과 큰 숫자로 한눈에 보기', 'Icon rail and large numbers, state at a glance'], classic: ['클래식', 'Classic'], classicNote: ['이름이 보이는 메뉴로 작업하기', 'Labelled menu for working'],
  brightness: ['밝기', 'Brightness'], light: ['라이트', 'Light'], dark: ['다크', 'Dark'], toDark: ['다크 모드로 전환', 'Switch to dark mode'], toLight: ['라이트 모드로 전환', 'Switch to light mode'],
  close: ['닫기', 'Close'], search: ['검색', 'Search'], logout: ['로그아웃', 'Sign out'], target: ['현재 대상: {n}', 'Current target: {n}'],
  ok: ['정상', 'Normal'], warn: ['주의', 'Caution'], crit: ['위험', 'Critical'], unknown: ['데이터 없음', 'No data'],
  live: ['실시간', 'Live'], cached: ['보관된 값 · {t} 확인', 'Remembered · checked {t}'], stale: ['{t} 이후 갱신 안 됨', 'Not updated since {t}'], failed: ['읽지 못함', 'Could not be read'], loading: ['읽는 중…', 'Loading…'],
  empty: ['표시할 항목이 없습니다', 'Nothing to show'], error: ['화면을 표시하지 못했습니다', 'This could not be shown'], denied: ['권한이 없습니다', 'Permission required'], unsupported: ['이 대상에서는 지원하지 않습니다', 'Not supported for this target'],
  allOk: ['모든 항목이 정상입니다', 'Everything is normal'], need: ['확인할 항목 {n}개', '{n} item(s) need attention'], critical: ['위험 항목 {n}개', '{n} critical item(s)'], unread: ['확인하지 못한 항목 {n}개', '{n} item(s) could not be checked'], noChecks: ['점검 결과 없음', 'No check results'],
  rSuccess: ['완료했고 결과를 확인했습니다', 'Done and confirmed'], rUnverified: ['실행했지만 결과를 확인하지 못했습니다', 'Ran, but the result was not confirmed'], rNoChange: ['이미 같은 상태라 바꾼 것이 없습니다', 'Already in that state, nothing changed'],
  rFailed: ['실패했습니다', 'Failed'], rDenied: ['권한이 없어 실행하지 않았습니다', 'Not run: permission required'], rConfirm: ['확인이 필요해 아직 실행하지 않았습니다', 'Not run yet: confirmation required'], rInvalid: ['입력값을 확인하세요. 실행하지 않았습니다', 'Check the input. Nothing was run'], rUnsupported: ['지원하지 않아 실행하지 않았습니다', 'Not run: not supported'],
  noReason: ['사유가 전달되지 않았습니다', 'No reason was given'], undo: ['되돌리기', 'Undo'],
};
let own = {}, lang = null;
export function setLabels(words, language) { own = { ...own, ...words }; if (language) lang = language; }
export function L(key, vars) {
  const en = !(lang || document.documentElement.lang || 'ko').toLowerCase().startsWith('ko');
  const s = own[key] ?? WORDS[key]?.[en ? 1 : 0] ?? key;
  return vars ? s.replace(/\{(\w+)\}/g, (m, k) => vars[k] ?? m) : s;
}
