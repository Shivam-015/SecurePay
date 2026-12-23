(() => {
  const root = document.documentElement;
  if (document.fonts && document.fonts.load) {
    document.fonts.load('1em "Material Symbols Outlined"', 'menu').then((faces) => {
      if (faces.length) root.classList.add('icons');
    }).catch(() => {});
  }

  const navToggle = document.querySelector('[data-nav-toggle]');
  const siteNav = document.getElementById('site-nav');
  if (navToggle && siteNav) {
    const glyph = navToggle.querySelector('.icon');
    const setNav = (open) => {
      siteNav.classList.toggle('is-open', open);
      navToggle.setAttribute('aria-expanded', String(open));
      navToggle.setAttribute('aria-label', open ? 'Close navigation menu' : 'Open navigation menu');
      if (glyph) glyph.textContent = open ? 'close' : 'menu';
    };
    navToggle.addEventListener('click', () => setNav(!siteNav.classList.contains('is-open')));
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && siteNav.classList.contains('is-open')) {
        setNav(false);
        navToggle.focus();
      }
    });
  }

  const notifyUrl = document.body.dataset.notifyUrl;
  const stack = document.querySelector('.toast-stack');
  if (notifyUrl && stack) {
    const key = `securepay-notified-${document.body.dataset.user}`;
    const showToast = (item) => {
      const toast = document.createElement('div');
      toast.className = 'toast';
      const link = document.createElement('a');
      link.href = item.url;
      const title = document.createElement('b');
      title.textContent = item.title;
      const text = document.createElement('span');
      text.textContent = item.message;
      link.append(title, text);
      const close = document.createElement('button');
      close.type = 'button';
      close.setAttribute('aria-label', 'Dismiss notification');
      close.textContent = '×';
      close.addEventListener('click', () => toast.remove());
      toast.append(link, close);
      stack.append(toast);
      while (stack.children.length > 3) stack.firstElementChild.remove();
      setTimeout(() => toast.remove(), 10000);
    };
    const check = async () => {
      if (document.hidden) return;
      try {
        const after = localStorage.getItem(key) || 0;
        const response = await fetch(`${notifyUrl}?after=${after}`, { headers: { Accept: 'application/json' }, redirect: 'error' });
        if (!response.ok) return;
        const data = await response.json();
        localStorage.setItem(key, data.latest);
        data.items.forEach(showToast);
      } catch {
        /* offline or signed out: try again on the next round */
      }
    };
    check();
    setInterval(check, 10000);
    document.addEventListener('visibilitychange', check);
  }

  document.querySelector('[data-back-to-top]')?.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  });
})();
