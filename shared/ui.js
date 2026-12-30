(function () {
  const loader = document.currentScript;
  if (!loader) return;

  loader.dataset.interalUiLoader = 'true';
  const sharedRoot = new URL('./', loader.src);
  const INITIAL_LOADER_DELAY_MS = 1000;

  function loadSource(name) {
    const url = new URL(name, sharedRoot);
    const request = new XMLHttpRequest();
    request.open('GET', url.href, false);
    request.send(null);
    if (request.status < 200 || request.status >= 300) {
      throw new Error(`Could not load ${name}: ${request.status}`);
    }
    return { source: request.responseText, url };
  }

  function ensureCriticalLoaderStyles() {
    if (!document.head || document.getElementById('interal-critical-loader-style')) return;
    const style = document.createElement('style');
    style.id = 'interal-critical-loader-style';
    style.textContent = `
      .interal-page-loader {
        background: transparent !important;
        background-color: transparent !important;
        opacity: 0 !important;
        visibility: hidden !important;
        pointer-events: none !important;
      }
      .interal-page-loader.is-visible:not(.is-leaving) {
        opacity: 1 !important;
        visibility: visible !important;
      }
      .interal-page-loader.is-leaving {
        opacity: 0 !important;
        visibility: hidden !important;
      }
      .interal-page-loader,
      .interal-expressive-loader,
      .interal-expressive-loader svg {
        background: transparent !important;
        background-color: transparent !important;
      }
    `;
    document.head.appendChild(style);
  }

  let expressiveLoaderSource = '';
  try {
    expressiveLoaderSource = loadSource('../elements/material3_expressive_loader.svg?v=interal-loader-20260809-2').source;
  } catch (error) {
    console.warn('Could not load the expressive loading indicator.', error);
  }

  function createExpressiveLoader(options = {}) {
    const visual = document.createElement('span');
    visual.className = ['interal-expressive-loader', options.className || ''].filter(Boolean).join(' ');
    if (!expressiveLoaderSource) return visual;

    visual.innerHTML = expressiveLoaderSource.trim();
    const svg = visual.querySelector('svg');
    if (svg) {
      svg.removeAttribute?.('role');
      svg.removeAttribute?.('aria-label');
      svg.setAttribute?.('aria-hidden', 'true');
      svg.setAttribute?.('focusable', 'false');
      svg.style.setProperty('background', 'transparent', 'important');
      svg.style.setProperty('background-color', 'transparent', 'important');
      if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
        svg.querySelectorAll?.('animate, animateTransform').forEach((node) => node.remove());
      }
    }
    return visual;
  }

  window.InteralExpressiveLoader = Object.assign(window.InteralExpressiveLoader || {}, {
    create: createExpressiveLoader
  });

  function mountInitialPageLoader() {
    if (!expressiveLoaderSource || !document.body) return null;

    ensureCriticalLoaderStyles();

    try {
      document.body.classList.toggle('dark-theme', localStorage.getItem('interal.theme') === 'dark');
    } catch (_) {}

    const pageLoader = document.createElement('div');
    pageLoader.className = 'interal-page-loader';
    pageLoader.style.setProperty('background', 'transparent', 'important');
    pageLoader.style.setProperty('background-color', 'transparent', 'important');
    pageLoader.setAttribute('role', 'status');
    pageLoader.setAttribute('aria-live', 'polite');
    let language = 'ru';
    try {
      language = localStorage.getItem('interal.lang') === 'en' ? 'en' : 'ru';
    } catch (_) {}
    pageLoader.setAttribute('aria-label', language === 'en' ? 'Loading' : 'Загрузка');
    pageLoader.append(createExpressiveLoader());
    document.body.append(pageLoader);

    const elapsedSinceNavigation = typeof performance?.now === 'function' ? performance.now() : 0;
    const revealDelay = Math.max(0, INITIAL_LOADER_DELAY_MS - elapsedSinceNavigation);
    const revealLoader = () => {
      if (!pageLoader.isConnected || pageLoader.classList.contains('is-leaving')) return;
      pageLoader.classList.add('is-visible');
    };
    const revealTimer = window.setTimeout(() => {
      if (!pageLoader.isConnected || pageLoader.classList.contains('is-leaving')) return;
      if (typeof requestAnimationFrame === 'function') {
        requestAnimationFrame(() => requestAnimationFrame(revealLoader));
      } else {
        revealLoader();
      }
    }, revealDelay);

    const removeLoader = () => {
      window.clearTimeout(revealTimer);
      if (!pageLoader.isConnected || pageLoader.classList.contains('is-leaving')) return;
      pageLoader.classList.remove('is-visible');
      pageLoader.classList.add('is-leaving');
      const remove = () => pageLoader.remove();
      pageLoader.addEventListener('transitionend', remove, { once: true });
      window.setTimeout(remove, 160);
    };

    const finishWhenReady = () => {
      let finished = false;
      const finish = () => {
        if (finished) return;
        finished = true;
        window.clearTimeout(fallbackTimer);
        removeLoader();
      };
      const fallbackTimer = window.setTimeout(finish, 100);
      if (typeof requestAnimationFrame === 'function') requestAnimationFrame(finish);
      else finish();
    };
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', finishWhenReady, { once: true });
    } else {
      finishWhenReady();
    }

    return pageLoader;
  }

  function initHomepageCardMotion() {
    if (!document.body?.classList.contains('homepage')) return;

    const grid = document.querySelector('.home-about-cards');
    if (!grid) return;
    const cards = Array.from(grid.querySelectorAll('.home-about-card'));
    const mobile = window.matchMedia('(max-width: 860px)');
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const clampProgress = (value) => Math.min(1, Math.max(0, value));

    let frame = null;

    function updateMotion() {
      frame = null;
      const stack = grid.classList.contains('home-card-stack');
      const columns = grid.classList.contains('home-card-columns');
      if (!stack && !columns) return;

      const viewport = window.innerHeight;
      const { top, bottom } = grid.getBoundingClientRect();
      if (top > viewport + 64 || bottom < -64) return;

      if (stack) {
        const positions = cards.map((card) => ({
          top: card.getBoundingClientRect().top,
          height: card.offsetHeight
        }));
        cards.slice(0, -1).forEach((card, index) => {
          const { top: cardTop, height } = positions[index];
          const overlap = cardTop + height - positions[index + 1].top;
          const progress = clampProgress(overlap / (height * .82));
          card.style.setProperty('--card-stack-scale', (1 - progress * .06).toFixed(3));
          card.style.setProperty('--card-stack-tilt', `${(-progress * 6).toFixed(2)}deg`);
        });
        return;
      }

      const cardTops = cards.map((card) => top + card.offsetTop);
      cards.forEach((card, index) => {
        const progress = clampProgress((viewport - cardTops[index]) / (viewport * .46));
        const distance = index % 2 === 0 ? 48 : -28;
        card.style.setProperty('--card-scroll-offset', `${((1 - progress) ** 2 * distance).toFixed(2)}px`);
      });
    }

    function scheduleMotion() {
      if (frame === null) frame = requestAnimationFrame(updateMotion);
    }

    function updateMode() {
      const enabled = !reducedMotion.matches;
      const viewport = window.visualViewport?.height || window.innerHeight;
      const stackFits = cards.every((card) => card.offsetHeight + 160 <= viewport);
      grid.classList.toggle('home-card-stack', enabled && mobile.matches && stackFits);
      grid.classList.toggle('home-card-columns', enabled && !mobile.matches);
      scheduleMotion();
    }

    window.addEventListener('scroll', scheduleMotion, { passive: true });
    window.addEventListener('resize', updateMode, { passive: true });
    window.visualViewport?.addEventListener('resize', updateMode, { passive: true });
    mobile.addEventListener('change', updateMode);
    reducedMotion.addEventListener('change', updateMode);
    if ('ResizeObserver' in window) {
      const observer = new ResizeObserver(updateMode);
      cards.forEach((card) => observer.observe(card));
    }
    updateMode();
  }

  mountInitialPageLoader();

  if (!document.querySelector('link[data-interal-liquid-glass-css]')) {
    const liquidGlassStylesheet = document.createElement('link');
    liquidGlassStylesheet.rel = 'stylesheet';
    liquidGlassStylesheet.dataset.interalLiquidGlassCss = 'true';
    liquidGlassStylesheet.href = new URL('liquid-glass.css?v=home-contrast-20261229-1', sharedRoot).href;
    document.head.appendChild(liquidGlassStylesheet);
  }

  if (!document.querySelector('link[data-interal-modal-motion-css]')) {
    const modalMotionStylesheet = document.createElement('link');
    modalMotionStylesheet.rel = 'stylesheet';
    modalMotionStylesheet.dataset.interalModalMotionCss = 'true';
    modalMotionStylesheet.href = new URL('modal-motion.css?v=modal-motion-20260820-2', sharedRoot).href;
    document.head.appendChild(modalMotionStylesheet);
  }

  if (document.body?.classList.contains('homepage') && !document.querySelector('link[data-interal-home-scroll-reveal-css]')) {
    const homeRevealStylesheet = document.createElement('link');
    homeRevealStylesheet.rel = 'stylesheet';
    homeRevealStylesheet.dataset.interalHomeScrollRevealCss = 'true';
    homeRevealStylesheet.href = new URL('home-scroll-reveal.css?v=card-motion-20261230-1', sharedRoot).href;
    document.head.appendChild(homeRevealStylesheet);
  }

  const modalMotion = loadSource('modal-motion.js?v=modal-motion-20260820-2');
  (0, eval)(`${modalMotion.source}\n//# sourceURL=${modalMotion.url.href}`);

  const core = loadSource('ui-core.js?v=menu-contrast-20261230-1');
  const coreSource = core.source.replace(
    'const currentScript = document.currentScript;',
    'const currentScript = document.querySelector(\'script[data-interal-ui-loader="true"]\');'
  );
  (0, eval)(`${coreSource}\n//# sourceURL=${core.url.href}`);

  const liquidGlass = loadSource('liquid-glass.js?v=ayu-material-20260804-1');
  (0, eval)(`${liquidGlass.source}\n//# sourceURL=${liquidGlass.url.href}`);

  const authorAutosave = loadSource('json-author-autosave.js?v=json-author-autosave-20260725-1');
  (0, eval)(`${authorAutosave.source}\n//# sourceURL=${authorAutosave.url.href}`);

  if (/\/registre\/?$/.test(window.location.pathname)) {
    const registryFields = loadSource('registry-altervordes-fields.js?v=navigation-localization-20261229-2');
    (0, eval)(`${registryFields.source}\n//# sourceURL=${registryFields.url.href}`);
  }

  if (!document.querySelector('link[data-interal-instrumentes-css]')) {
    const stylesheet = document.createElement('link');
    stylesheet.rel = 'stylesheet';
    stylesheet.dataset.interalInstrumentesCss = 'true';
    stylesheet.href = new URL('instrumentes.css?v=brown-press-20261229-1', sharedRoot).href;
    document.head.appendChild(stylesheet);
  }

  const siteRoot = new URL('../', loader.src);
  window.InteralInstrumentes = {
    joinUrl(path) {
      return new URL(path.replace(/^\//, ''), siteRoot).pathname;
    },
    getLang() {
      return localStorage.getItem('interal.lang') === 'en' ? 'en' : 'ru';
    }
  };

  {
    const file = loadSource('instrumentes-page.js?v=layout-foundations-20261229-1');
    (0, eval)(`${file.source}\n//# sourceURL=${file.url.href}`);
  }

  if (document.body?.classList.contains('instrumentes-page')) {
    document.body.classList.remove('instrumentes-pending');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initHomepageCardMotion, { once: true });
  } else {
    initHomepageCardMotion();
  }
})();
