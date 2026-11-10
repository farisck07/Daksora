/* Apply before the first paint. An account preference takes priority. */
(() => {
  const root = document.documentElement;
  const system = matchMedia('(prefers-color-scheme: dark)');
  let saved;
  try { saved = localStorage.getItem('daksora.theme'); } catch (_) {}
  let preference = root.dataset.authenticated === 'true' ? root.dataset.themePreference : (saved || 'system');
  const apply = (value, persist = false) => {
    preference = ['light', 'dark', 'system'].includes(value) ? value : 'system';
    const dark = preference === 'dark' || (preference === 'system' && system.matches);
    root.dataset.theme = dark ? 'dark' : 'light';
    root.dataset.themePreference = preference;
    root.style.colorScheme = dark ? 'dark' : 'light';
    document.body?.classList.toggle('dark-theme', dark);
    if (persist) try { localStorage.setItem('daksora.theme', preference); } catch (_) {}
    document.dispatchEvent(new CustomEvent('daksora:theme', {detail: preference}));
  };
  window.daksoraTheme = {apply, get preference() {return preference;}};
  apply(preference);
  system.addEventListener('change', () => apply(preference));
  document.addEventListener('DOMContentLoaded', () => apply(preference));
})();
