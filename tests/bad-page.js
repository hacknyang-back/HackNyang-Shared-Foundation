document.getElementById('wide').style.width = '1600px';
setInterval(() => fetch('../VERSION'), 500);
addEventListener('hashchange', () => { const d = document.createElement('div'); for (let i = 0; i < 20; i++) d.append(document.createElement('p')); document.getElementById('page').replaceChildren(d); window.addEventListener('hn:theme', () => d.remove()); });
