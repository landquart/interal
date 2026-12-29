(function () {
  const carousel = document.querySelector('[data-instrumentes-carousel]');
  if (!carousel) return;

  const track = carousel.querySelector('[data-carousel-track]');
  const controls = carousel.querySelector('[data-carousel-controls]');
  const previous = carousel.querySelector('[data-carousel-prev]');
  const next = carousel.querySelector('[data-carousel-next]');
  const cards = Array.from(track.querySelectorAll('.instrument-card'));
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  function updateButtons() {
    const end = track.scrollWidth - track.clientWidth;
    controls.hidden = end < 2;
    previous.setAttribute('aria-disabled', String(track.scrollLeft < 2));
    next.setAttribute('aria-disabled', String(track.scrollLeft >= end - 2));
  }

  function updateLabels() {
    const english = document.documentElement.lang === 'en';
    previous.setAttribute('aria-label', english ? 'Previous tool' : 'Предыдущий инструмент');
    next.setAttribute('aria-label', english ? 'Next tool' : 'Следующий инструмент');
  }

  function move(direction) {
    const button = direction < 0 ? previous : next;
    if (button.getAttribute('aria-disabled') === 'true') return;
    const step = cards[1].offsetLeft - cards[0].offsetLeft;
    track.scrollBy({ left: direction * step, behavior: reducedMotion.matches ? 'instant' : 'smooth' });
  }

  previous.addEventListener('click', () => move(-1));
  next.addEventListener('click', () => move(1));
  track.addEventListener('keydown', (event) => {
    if (event.target !== track || !['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    move(event.key === 'ArrowLeft' ? -1 : 1);
  });
  track.addEventListener('scroll', updateButtons, { passive: true });
  window.addEventListener('resize', updateButtons, { passive: true });
  document.addEventListener('interal:languagechange', updateLabels);
  updateLabels();
  updateButtons();
})();
