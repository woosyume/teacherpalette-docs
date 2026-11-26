const menuToggle = document.querySelector('[data-institution-menu]');
const menu = document.getElementById('institution-nav');
const desktop = matchMedia('(min-width: 1001px)');

function setMenuOpen(open) {
  menu.classList.toggle('open', open);
  menuToggle.setAttribute('aria-expanded', String(open));
}

menuToggle.addEventListener('click', () => setMenuOpen(!menu.classList.contains('open')));
document.addEventListener('click', event => {
  if (!menu.contains(event.target) && !menuToggle.contains(event.target)) setMenuOpen(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.classList.contains('open')) {
    setMenuOpen(false);
    menuToggle.focus();
  }
});
desktop.addEventListener('change', () => setMenuOpen(false));
menuToggle.hidden = false;
document.body.classList.add('institution-menu-ready');
document.querySelector('[data-resource-theme]').hidden = false;

const form = document.querySelector('.institution-form');
const inquiry = form.elements.namedItem('inquiry');

document.querySelectorAll('[data-inquiry]').forEach(link => {
  link.addEventListener('click', () => { inquiry.value = link.dataset.inquiry; });
});

form.addEventListener('submit', async event => {
  event.preventDefault();

  for (const field of form.querySelectorAll('[required]')) {
    if (!field.value.trim()) {
      field.value = '';
      field.reportValidity();
      return;
    }
  }

  const entries = new FormData(form);
  if (form.dataset.endpoint) {
    const button = form.querySelector('button[type="submit"]');
    const status = form.querySelector('.institution-form-status');
    button.disabled = true;
    status.textContent = form.dataset.sending;
    try {
      const response = await fetch(form.dataset.endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(Object.fromEntries(entries)),
      });
      const result = await response.json();
      if (!response.ok || result.success !== true) throw new Error('Send failed');
      form.reset();
      status.textContent = form.dataset.sent;
    } catch {
      status.textContent = form.dataset.sendError;
    } finally {
      button.disabled = false;
    }
    return;
  }
  const lines = [];
  for (const [name, rawValue] of entries) {
    const value = rawValue.trim();
    if (!value) continue;

    const field = form.elements.namedItem(name);
    const label = field.labels[0].firstChild.textContent.trim();
    const text = field.tagName === 'SELECT' ? field.selectedOptions[0].textContent : value;
    lines.push(name === 'message' ? `\r\n${label}:\r\n${text}` : `${label}: ${text}`);
  }

  const body = lines.join('\r\n').replace(/\r?\n/g, '\r\n');
  const email = document.getElementById('institution-email');
  const subject = encodeURIComponent(form.dataset.subject);
  location.href = `${email.href}?subject=${subject}&body=${encodeURIComponent(body)}`;
});
form.hidden = false;

const videoLink = document.querySelector('[data-video-src]');
videoLink.addEventListener('click', event => {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();

  const player = document.createElement('iframe');
  player.className = 'hero-video';
  player.title = videoLink.dataset.videoTitle;
  player.src = videoLink.dataset.videoSrc;
  player.referrerPolicy = 'strict-origin-when-cross-origin';
  player.allow = 'autoplay; encrypted-media; picture-in-picture';
  player.allowFullscreen = true;
  videoLink.replaceWith(player);
  player.focus({ preventScroll: true });
});
