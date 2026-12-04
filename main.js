(() => {
  'use strict';
  // Keep previously shared homepage section links useful after the page split.
  if (document.body.classList.contains('cinematic-home')) {
    const oldSections = {
      '#apps': 'apps.html', '#app-preview': 'apps.html#apps',
      '#creative-world': 'apps.html',
      '#studio-intro': 'about.html', '#approach': 'about.html#approach'
    };
    (window.ODN_APPS || []).forEach(app => { oldSections[`#app-${app.id}`] = app.page; });
    const followOldLink = () => {
      const destination = oldSections[location.hash];
      if (destination) location.replace(destination);
    };
    followOldLink();
    addEventListener('hashchange', followOldLink);
  }
  if (document.body.classList.contains('apps-page') && location.hash === '#app-preview') {
    location.replace('#apps');
  }
  const menu = document.querySelector('.menu-btn');
  const navigation = document.querySelector('.nav-links');
  const closeMenu = () => {
    navigation?.classList.remove('open');
    menu?.setAttribute('aria-expanded', 'false');
    menu?.setAttribute('aria-label', 'Open navigation');
  };
  menu?.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    navigation.classList.toggle('open', open);
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
  });
  navigation?.addEventListener('click', event => { if (event.target.closest('a')) closeMenu(); });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && menu?.getAttribute('aria-expanded') === 'true') { closeMenu(); menu.focus(); }
  });
  document.addEventListener('click', event => { if (!event.target.closest('.site-header')) closeMenu(); });
  window.matchMedia('(min-width: 1001px)').addEventListener('change', event => { if (event.matches) closeMenu(); });
  document.querySelectorAll('#year').forEach(el => { el.textContent = new Date().getFullYear(); });

  let toastTimer;
  function notify(message) {
    const toast = document.querySelector('#toast');
    if (!toast) return;
    clearTimeout(toastTimer);
    toast.textContent = message;
    toast.classList.add('visible');
    toastTimer = setTimeout(() => toast.classList.remove('visible'), 3500);
  }
  document.querySelector('#copyEmail')?.addEventListener('click', async event => {
    const email = event.currentTarget.dataset.email;
    try {
      await navigator.clipboard.writeText(email);
      notify('Email address copied.');
    } catch {
      const input = document.createElement('textarea');
      input.value = email;
      input.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
      document.body.append(input);
      input.select();
      let copied = false;
      try { copied = document.execCommand('copy'); } catch { /* Manual copy remains available. */ }
      input.remove();
      document.querySelector('#copyEmail').focus();
      notify(copied ? 'Email address copied.' : 'Please select and copy the email address above.');
    }
  });

  document.querySelector('#policy-select')?.addEventListener('change', event => {
    const allowed = ['privacy-policies.html', ...window.ODN_APPS.map(app => app.policy)];
    // On the live site pages have clean URLs (/privacy-policies), and a .html address would
    // only redirect there; a local preview serves the .html files directly.
    const target = event.target.value;
    if (allowed.includes(target)) window.location.href = location.pathname.endsWith('.html') ? target : target.replace(/\.html$/, '');
  });
  const sections = document.querySelectorAll('.content h2[id], #approach');
  if ('IntersectionObserver' in window && sections.length) {
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) document.querySelectorAll('.document-nav nav a').forEach(link => {
          const active = link.hash === `#${entry.target.id}`;
          link.classList.toggle('current', active);
          if (active) link.setAttribute('aria-current', 'location');
          else link.removeAttribute('aria-current');
        });
      });
    }, {rootMargin: '-100px 0px -65% 0px'});
    sections.forEach(section => observer.observe(section));
  }

  const form = document.querySelector('#contact-form');
  function emailContent() {
    return {
      subject: `${document.querySelector('#contact-app').value} — ${document.querySelector('#contact-topic').value}`,
      body: document.querySelector('#contact-message').value.trim()
    };
  }
  form?.addEventListener('input', () => {
    const {subject, body} = emailContent();
    document.querySelector('#gmail-link').href = `https://mail.google.com/mail/?view=cm&fs=1&to=support%40allcreatormind.com&su=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
  });
  form?.addEventListener('submit', event => {
    event.preventDefault();
    const {subject, body} = emailContent();
    if (!body) {
      document.querySelector('#contact-message').setCustomValidity('Please write a message.');
      document.querySelector('#contact-message').reportValidity();
      return;
    }
    document.querySelector('#contact-status').textContent = 'Continue in your email app to send. If it didn’t open, use the Gmail link below or copy our email address.';
    const emailLink = document.createElement('a');
    emailLink.href = `mailto:support@allcreatormind.com?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
    emailLink.target = '_blank';
    emailLink.rel = 'noopener';
    document.body.append(emailLink);
    emailLink.click();
    emailLink.remove();
  });
  document.querySelector('#contact-message')?.addEventListener('input', event => event.target.setCustomValidity(''));
})();
