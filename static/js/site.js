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

  document.querySelector('[data-back-to-top]')?.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  });
})();
