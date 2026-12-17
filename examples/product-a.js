// What a product writes: its adapter (brand, menu, target, actions) and its pages. Everything else comes from the foundation.
const { h, icon, createShell, outlet, metrics, verdict, freshness, block, result, createShare, sustained, usageState, CPU_WINDOW, mark } = HN;

// ── the product's own data source. Here: invented numbers, with a switch that simulates a broken connection
const source = { broken: false, calls: 0, cpu: 34, mem: 58 };
const wander = (v, lo, hi) => Math.min(hi, Math.max(lo, v + (Math.random() - .5) * 8));
async function readSample() {
  source.calls++;
  await new Promise(r => setTimeout(r, 60));
  if (source.broken) throw new Error('연결이 끊겼습니다 (예제에서 만든 오류)');
  source.cpu = wander(source.cpu, 12, 70); source.mem = wander(source.mem, 45, 72);
  return { at: Date.now(), now: Date.now(), cpu: source.cpu, mem: source.mem, disk: 81 };
}
const share = createShare();
const past = Array.from({ length: 40 }, () => ({ cpu: source.cpu = wander(source.cpu, 12, 70), mem: source.mem = wander(source.mem, 45, 72) }));

const nav = [
  { id: 'overview', label: '개요', icon: 'home', items: [{ id: 'dashboard', label: '대시보드', icon: 'chart', href: '#/dashboard' }, { id: 'states', label: '상태 표현', icon: 'info', href: '#/states' }] },
  { id: 'resources', label: '자원', icon: 'server', items: [{ id: 'nodes', label: '노드', icon: 'server', href: '#/nodes' }, { id: 'volumes', label: '저장 공간', icon: 'data', href: '#/volumes' }, { id: 'jobs', label: '작업', icon: 'clock', href: '#/jobs' }] },
  { id: 'access', label: '접근', icon: 'shield', items: [{ id: 'accounts', label: '계정', icon: 'user', href: '#/accounts' }, { id: 'policy', label: '정책', icon: 'lock', href: '#/policy', permission: 'policy.read' }] },
  { id: 'tools', label: '도구', icon: 'terminal', items: [{ id: 'console', label: '콘솔', icon: 'terminal', href: '#/console' }, { id: 'remote', label: '원격 점검', icon: 'refresh', href: '#/remote', disabled: '이 대상에서는 지원하지 않습니다' }] },
  { id: 'settings', label: '설정', icon: 'settings', href: '#/settings' },
];

const pages = {
  dashboard(box, s) {
    const m = metrics([{ id: 'cpu', label: 'CPU', kind: 'usage', href: '#/nodes' }, { id: 'mem', label: '메모리', kind: 'usage', href: '#/nodes' }, { id: 'disk', label: '디스크 /', kind: 'usage', href: '#/volumes' }]);
    const v = verdict(), fresh = freshness({ staleAfter: 6000, watch: m.el }), cpu = past.map(p => p.cpu), mem = past.map(p => p.mem);
    const line = cls => { const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('class', cls); return p; };
    const a = line('a'), b = line('b'), svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'ex-chart'); svg.setAttribute('viewBox', '0 0 100 100'); svg.setAttribute('preserveAspectRatio', 'none'); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', 'CPU와 메모리 최근 값 (예제 데이터)');
    for (const y of [25, 50, 75]) { const l = document.createElementNS('http://www.w3.org/2000/svg', 'line'); l.setAttribute('x1', 0); l.setAttribute('x2', 100); l.setAttribute('y1', y); l.setAttribute('y2', y); svg.append(l); }
    svg.append(a, b);
    const draw = (p, d) => p.setAttribute('d', d.map((y, i) => `${i ? 'L' : 'M'}${((i + 60 - d.length) / 59 * 100).toFixed(1)} ${(100 - y).toFixed(1)}`).join(''));
    const broken = h('button.hn-btn.sm', { type: 'button', 'aria-pressed': String(source.broken), onclick: () => { source.broken = !source.broken; broken.setAttribute('aria-pressed', String(source.broken)); broken.textContent = source.broken ? '연결 복구' : '연결 끊기'; } }, source.broken ? '연결 복구' : '연결 끊기');
    box.append(h('header.hn-hero', h('img.hn-mascot', { src: 'brands/sample-a.svg', alt: '', width: 64, height: 64 }), h('div', h('div.ex-row', fresh.el), h('h1', 'node-01'), h('div.meta', h('span', '예제 데이터'), h('span', '2초 간격'))), h('div.ex-row', broken)),
      h('p.ex-note', '이 화면의 숫자는 모두 지어낸 예제 값입니다. “연결 끊기”를 누르면 6초 뒤 “갱신 안 됨”으로 바뀌는 것을 볼 수 있습니다.'),
      h('div.hn-bento', h('div.s8', m.el), h('div.s4.wide', v.el),
        h('section.hn-panel.hn-slab.s8', h('div.hn-panel-head', h('h3', '실시간 부하'), h('div.meta.ex-legend', h('span', h('i', { style: 'background:var(--hn-chart-1)' }), 'CPU'), h('span', h('i', { style: 'background:var(--hn-chart-2)' }), '메모리'))), h('div.hn-panel-body', svg)),
        h('section.hn-panel.s4.wide', h('div.hn-panel-head', h('h3', '주요 구성 요소')), ...['수집기', '저장소', '알림'].map((n, i) => h('div.hn-row', h('span.hn-dot', { class: i === 2 ? '' : 'ok' }), h('div.grow', h('b', n), h('small', i === 2 ? '사용 안 함' : '동작 중')))))));
    async function read() {
      try {
        const x = await share('sample:node-01', readSample);                 // two widgets asking at once cost one request
        if (s.destroyed) return;
        cpu.push(x.cpu); mem.push(x.mem); if (cpu.length > 60) { cpu.shift(); mem.shift(); }
        const avg = sustained(cpu);
        m.set('cpu', { value: x.cpu, judge: avg, note: `${CPU_WINDOW * 2}초 평균 ${Math.round(avg)}%`, foot: '코어 4개' }); m.set('mem', { value: x.mem, foot: '8 GB 기준' }); m.set('disk', { value: x.disk, foot: '전체 40 GB 중 7.6 GB 남음' });
        v.set([{ label: 'CPU 90% 미만', state: usageState(avg), value: `${Math.round(x.cpu)}%`, href: '#/nodes' }, { label: '메모리 90% 미만', state: usageState(x.mem), value: `${Math.round(x.mem)}%`, href: '#/nodes' }, { label: '디스크 여유 공간', state: usageState(x.disk), value: `${x.disk}%`, href: '#/volumes' }, { label: '관리 작업 권한 없음', state: 'perm' }]);
        draw(a, cpu); draw(b, mem); fresh.ok(x); mark('data');
      } catch (e) { if (!s.destroyed) fresh.fail(e); }
    }
    s.add(fresh.destroy); s.every(2000, read);
    return read().then(() => undefined);
  },
  states(box) {
    const one = (t, ...k) => h('section.hn-panel.s6', h('div.hn-panel-head', h('h3', t)), h('div.hn-panel-body.ex-list', k));
    const f = (fn, o) => { const x = freshness(o); fn(x); x.destroy(); return x.el; };
    const now = Date.now();
    box.append(h('header.hn-page-head', h('div', h('h1.hn-h1', '상태 표현'), h('p.hn-lead', '같은 뜻은 모든 제품에서 같은 모양과 낱말로 보입니다.'))),
      h('div.hn-bento',
        one('데이터 최신성', h('div.ex-row', f(x => x.ok()), f(x => x.ok({ at: now - 3000, source: 'cached' }), { staleAfter: 60000 }), f(x => x.ok({ at: now - 90000 })), f(x => x.fail('응답 없음')), f(() => {}))),
        one('변경 결과', result({ status: 'success', title: '정책 적용', observed: '적용 뒤 다시 읽은 값: enabled', undo: { run() {} } }), result({ status: 'success', title: '정책 적용' }), result({ status: 'failed', title: '정책 적용', reason: '대상이 요청을 거부했습니다 (코드 3)' }), result({ status: 'permission_required', title: '정책 적용', reason: '관리자 권한이 필요합니다' }), result({ status: 'no_change', title: '정책 적용' })),
        one('내용이 없는 이유', block('empty'), block('denied', { detail: '이 목록은 감사 권한이 있어야 볼 수 있습니다.' })),
        one('읽기 실패', block('error', { title: '목록을 읽지 못했습니다', detail: '시간 초과 (5초)', action: { label: '다시 읽기', run() {} } }), block('loading'))));
  },
  console(box) {
    box.append(h('header.hn-page-head', h('div', h('h1.hn-h1', '콘솔'), h('p.hn-lead', '화면 전체를 쓰는 작업. 메뉴와 상단 바가 사라져도 본문은 다시 만들어지지 않습니다.'))),
      h('div.hn-panel', h('div.hn-panel-body', h('textarea.hn-input', { 'data-hn-keys': 'own', 'aria-label': '메모', style: 'width:100%;height:160px;padding:10px' }), h('button.hn-btn', { type: 'button', onclick: () => shell.setImmersive(shell.el.dataset.immersive !== 'true') }, '전체 화면 켜기/끄기'))));
  },
};
const plain = item => box => { box.append(h('header.hn-page-head', h('div', h('h1.hn-h1', item.label), h('p.hn-lead', '제품이 만드는 화면 자리입니다.'))), h('div.hn-panel', h('div.hn-table-wrap', h('table.hn-table', h('thead', h('tr', h('th', '이름'), h('th', '상태'), h('th.num', '값'))), h('tbody', Array.from({ length: 12 }, (_, i) => h('tr', h('td', `${item.label}-${String(i + 1).padStart(2, '0')}`), h('td', h('span.hn-badge.ok', '정상')), h('td.num', (i + 1) * 12)))))), h('div.hn-table-foot', '12개 · 예제 데이터'))); };

const shell = createShell(document.getElementById('app'), {
  brand: { family: 'HackNyang', name: '예제 A', href: '#/dashboard', mascot: { src: 'brands/sample-a.svg', alt: '예제 표식 (공식 마스코트 아님)' } },
  nav, can: p => p !== 'policy.read',                       // a hint for the menu only: the server still decides
  target: { name: 'node-01', note: '로컬', icon: 'server', onOpen: () => alert('제품의 대상 선택 창') },
  user: { name: 'operator', onLogout() {} },
  actions: [{ label: '새 작업', icon: 'box', primary: true, run() {} }],
  search: { label: '검색 또는 이동…', shortcut: 'k', onOpen: () => alert('제품의 검색 창') },
  status: [h('span', '마지막 작업'), h('code', 'sample --check'), h('span.hn-exit', 'exit 0')],
  storagePrefix: 'sample-a', routing: 'hash',
  onRoute(item) { if (!item) { location.replace('#/dashboard'); return; } document.title = `${item.label} · 예제 A`; view.show(pages[item.id] || plain(item)); },
});
const view = outlet(shell.main);
shell.setBadge('jobs', 3);
mark('interactive');
