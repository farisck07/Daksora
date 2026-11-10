(() => {
  const theme = window.daksoraTheme;
  const button = document.querySelector('[data-theme-toggle]');
  const status = document.querySelector('[data-theme-status]');
  const label = () => {
    if (!button) return;
    const dark = document.documentElement.dataset.theme === 'dark';
    button.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
    button.title = button.getAttribute('aria-label');
  };
  label(); document.addEventListener('daksora:theme', label);
  button?.addEventListener('click', async () => {
    const previous = theme.preference;
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    theme.apply(next); button.disabled = true;
    try {
      if (document.documentElement.dataset.authenticated === 'true') {
        const token = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
        const response = await fetch(button.dataset.themeUrl, {method: 'POST', credentials: 'same-origin', headers: {'X-Requested-With':'XMLHttpRequest','X-CSRFToken':token,'Content-Type':'application/x-www-form-urlencoded'}, body: new URLSearchParams({theme:next})});
        if (!response.ok || (await response.json()).theme !== next) throw Error('Could not save appearance. Please try again.');
      }
      theme.apply(next, true);
      document.querySelectorAll('input[name=theme]').forEach(input => input.checked = input.value === next);
      if (status) status.textContent = `${next === 'dark' ? 'Dark' : 'Light'} appearance saved.`;
    } catch (error) {
      theme.apply(previous);
      if (status) status.textContent = error.message;
    } finally { button.disabled = false; }
  });
  document.querySelectorAll('input[name=theme]').forEach(input => input.addEventListener('change', () => theme.apply(input.value)));
  document.querySelector('[data-avatar-input]')?.addEventListener('change', event => {
    const file = event.target.files[0], preview = document.querySelector('[data-avatar-preview]');
    if (!file || !preview || !['image/jpeg','image/png','image/webp'].includes(file.type)) return;
    if (file.size > 2 * 1024 * 1024) { event.target.setCustomValidity('Choose a photo smaller than 2 MB.'); event.target.reportValidity(); return; }
    event.target.setCustomValidity('');
    const img = document.createElement('img'); img.alt = 'New profile photo';
    const url = URL.createObjectURL(file); img.onload = () => URL.revokeObjectURL(url); img.src = url;
    preview.replaceChildren(img);
  });
})();
