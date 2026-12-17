// Public names of HackNyang Shared Foundation. tools/build.py reads this list: dist/hn-foundation.js puts them on window.HN.
export { DESIGNS, THEMES, RETIRED, getTheme, getDesign, getDesigns, initLook, setTheme, toggleTheme, setDesign, HNTheme } from './hn-look.js';
export { THRESHOLDS, CPU_WINDOW, usageState, mean, sustained, gauge } from './hn-gauge.js';
export { every, createShare, latest, scope, mark, startupReport } from './hn-runtime.js';
export { L, setLabels } from './hn-labels.js';
export { h, icon, registerIcons, hasIcon } from './hn-dom.js';
export { stateWord, freshness, block, result, RESULT_STATUS, metrics, verdict, outlet } from './hn-status.js';
export { createShell, validateAdapter } from './hn-shell.js';
