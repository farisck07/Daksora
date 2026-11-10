(() => {
  const select = document.getElementById('package-guide');
  if (!select) return;
  const guides = JSON.parse(document.getElementById('package-guides').textContent);
  const language = document.getElementById('guide-language');
  const options = document.getElementById('guide-options');
  const update = () => {
    const guide = guides.find(g => String(g.id) === select.value);
    options.hidden = !guide;
    options.querySelectorAll('input,select').forEach(e => e.disabled = !guide);
    const selected = language.value;
    language.replaceChildren();
    if (guide) {
      guide.languages.forEach(value => language.add(new Option(value, value, false, value === selected)));
      document.getElementById('guide-description').textContent = guide.description;
    }
  };
  select.addEventListener('change', update);
  update();
})();
