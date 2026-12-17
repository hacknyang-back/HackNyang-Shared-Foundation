const { createShell, metrics, verdict, h } = HN;
const shell = createShell(document.getElementById('app'), {
  brand: { family: 'HackNyang', name: '예제 B', mascot: { src: 'brands/sample-b.svg', alt: '예제 표식 (공식 마스코트 아님)' } },
  nav: [{ id: 'tickets', label: '접수', icon: 'ticket', href: 'product-b.html' }, { id: 'reports', label: '보고서', icon: 'chart', href: 'index.html' }, { id: 'prefs', label: '설정', icon: 'settings', href: 'index.html#settings' }],
  main: document.getElementById('page'), routing: 'path', active: 'tickets', storagePrefix: 'sample-b', user: { name: '담당자' },
});
const m = metrics([{ id: 'open', label: '열린 접수', kind: 'value', unit: '건' }, { id: 'late', label: '기한 지남', kind: 'value', unit: '건' }, { id: 'wait', label: '첫 응답', kind: 'value', unit: '분' }]);
m.set('open', { value: 128, foot: '오늘 접수 17건' }); m.set('late', { value: 1, state: 'crit', foot: '가장 오래된 것 26시간' }); m.set('wait', { value: 14, state: 'ok', foot: '최근 7일 중앙값' });
const v = verdict(); v.set([{ label: '기한 지난 접수', state: 'crit', value: '1건' }, { label: '첫 응답 30분 이내', state: 'ok', value: '14분' }, { label: '메일 수집', state: 'unknown' }]);
document.getElementById('numbers').append(m.el); document.getElementById('verdict').append(v.el);
shell.setBadge('tickets', 128);
