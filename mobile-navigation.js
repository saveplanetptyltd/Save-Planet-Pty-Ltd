/* Small-screen navigation only; existing desktop product menu remains intact. */
(() => {
  const header = document.querySelector('.top');
  const nav = document.getElementById('navigation');
  const toggle = document.querySelector('.sp-mobile-nav-toggle');
  if (!header || !nav || !toggle) return;
  const mobile = matchMedia('(max-width: 960px)');
  const products = document.getElementById('products-menu');
  const productTrigger = header.querySelector('.products-trigger');
  document.documentElement.classList.add('sp-mobile-nav-ready');
  function setOpen(open) {
    nav.classList.toggle('sp-menu-open', open);
    toggle.setAttribute('aria-expanded', String(open));
    toggle.querySelector('.sp-menu-label').textContent = open ? 'Close' : 'Menu';
    if (!open && products && !products.hidden && productTrigger) productTrigger.click();
  }
  toggle.addEventListener('click', () => setOpen(!nav.classList.contains('sp-menu-open')));
  document.addEventListener('click', event => {
    if (mobile.matches && nav.classList.contains('sp-menu-open') && !header.contains(event.target)) setOpen(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && mobile.matches && nav.classList.contains('sp-menu-open') && (!products || products.hidden)) {
      setOpen(false);
      toggle.focus();
    }
  });
  const contact = document.querySelector('.quick-contact');
  const contactHome = document.createComment('Save Planet quick contact original position');
  if (contact) contact.before(contactHome);
  const onResize = () => {
    if (contact) {
      if (mobile.matches) header.append(contact);
      else contactHome.after(contact);
    }
    if (!mobile.matches) setOpen(false);
  };
  onResize();
  if (mobile.addEventListener) mobile.addEventListener('change', onResize);
  else if (mobile.addListener) mobile.addListener(onResize);
})();
