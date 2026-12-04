// Runs in the page's main world at document_start. The build prepends Dark Reader and defines SLOPSTRAP_CSS and SKIN_CSS.
(function () {
  'use strict';
  // Glow and orb intensity: 1 subtle up to 4 overdrive
  const LEVEL = 3;

  function boot() {
    // Dark Reader rewrites every Neptun rule (hover, focus, dialogs included) into a dark base.
    DarkReader.setFetchMethod(window.fetch);
    DarkReader.enable({ brightness: 100, contrast: 100, sepia: 0, darkSchemeBackgroundColor: '#0b1120', darkSchemeTextColor: '#e2e8f0' });

    // The darkreader class makes Dark Reader leave these sheets alone, so Slopstrap's colours stay intact.
    function addStyle(css) {
      const el = document.createElement('style');
      el.className = 'darkreader neptun-slop';
      el.textContent = css;
      (document.head || document.documentElement).appendChild(el);
      return el;
    }
    const styles = [addStyle(SLOPSTRAP_CSS), addStyle(SKIN_CSS)];

    function shell() {
      const fonts = document.createElement('link');
      fonts.rel = 'stylesheet';
      fonts.href = 'https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@1&family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap';
      document.head.appendChild(fonts);
      document.documentElement.setAttribute('data-slop-level', String(LEVEL));
      document.body.classList.add('slop-body', 'slop-grid-bg');
      if (!document.querySelector('.slop-orb-layer')) {
        const orbs = document.createElement('div');
        orbs.className = 'slop-orb-layer';
        orbs.setAttribute('aria-hidden', 'true');
        for (const c of ['purple', 'cyan', 'pink', 'emerald']) {
          const orb = document.createElement('div');
          orb.className = `slop-orb slop-orb-${c}`;
          orbs.appendChild(orb);
        }
        document.body.prepend(orbs);
      }
    }

    function start() {
      // Keep these sheets after Dark Reader's generated ones so they win the cascade.
      styles.forEach((el) => document.head.appendChild(el));
      shell();
    }
    if (document.body) start();
    else document.addEventListener('DOMContentLoaded', start);
  }

  // At document_start the root element may not exist yet.
  if (document.documentElement) boot();
  else {
    const mo = new MutationObserver(() => {
      if (!document.documentElement) return;
      mo.disconnect();
      boot();
    });
    mo.observe(document, { childList: true });
  }
})();
