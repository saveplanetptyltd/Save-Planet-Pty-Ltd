(() => {
  const banner = document.querySelector('.netcc-highlight');
  if (!banner) return;
  const slides = [...banner.querySelectorAll('.seller-slide')];
  const controls = banner.querySelector('.seller-controls');
  const toggle = controls.querySelector('button');
  const dots = [...controls.querySelectorAll('[data-slide]')];
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let index = 0, timer, paused = motion.matches, reading = false;

  function show(next) {
    index = next;
    slides.forEach((slide, i) => {
      slide.inert = i !== index;
      dots[i].setAttribute('aria-pressed', String(i === index));
    });
  }
  function schedule() {
    clearInterval(timer);
    toggle.textContent = paused ? '▶︎' : 'Ⅱ';
    toggle.setAttribute('aria-label', paused ? 'Play slides' : 'Pause slides');
    if (!paused && !reading && !document.hidden) {
      timer = setInterval(() => show((index + 1) % slides.length), 2000);
    }
  }
  toggle.onclick = () => { paused = !paused; schedule(); };
  dots.forEach((dot, i) => {
    dot.onclick = () => { paused = true; show(i); schedule(); };
  });
  const track = banner.querySelector('.seller-track');
  track.addEventListener('mouseenter', () => { reading = true; schedule(); });
  track.addEventListener('mouseleave', () => { reading = false; schedule(); });
  track.addEventListener('focusin', () => { paused = true; schedule(); });
  document.addEventListener('visibilitychange', schedule);
  motion.addEventListener('change', () => { paused = motion.matches; schedule(); });
  show(0);
  controls.hidden = false;
  schedule();
})();
