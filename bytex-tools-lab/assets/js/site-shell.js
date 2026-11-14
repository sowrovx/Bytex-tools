/* ByteX shared shell, derived from main.js: theme, menus, rolling links, footer form and header. No homepage animation, loading, slider or scroll libraries required. Keep behavior aligned with main.js. */
(() => {
  'use strict';

  /* ------------------------------------------------------------------------
     EDITABLE SETTINGS
     Timings are in seconds.
     ------------------------------------------------------------------------ */
  const SETTINGS = {
    defaultTheme: 'dark',            // 'dark' or 'light' for first-time visitors
    themeStorageKey: 'bytex-theme',  // remembers ONLY the theme choice
    smoothScrollStrength: 2,         // desktop smooth-scroll amount
    sectionScrollSeconds: 0.4,       // duration for links such as #about
    backToTopSeconds: 0.55,          // duration for the back-to-top button

    // Newsletter: ByteX has no mailing-list service yet. The form offers an
    // email draft to this address instead (see initNewsletter()).
    contactEmail: 'bytex.my@gmail.com',
    newsletterDraftSubject: 'Please keep me updated about ByteX'
  };


  /* ------------------------------------------------------------------------
     SMALL HELPERS
     select()    finds ONE element (or null).
     selectAll() finds ALL matching elements as a normal array.
     ------------------------------------------------------------------------ */
  const select = (selector, parent = document) => parent.querySelector(selector);
  const selectAll = (selector, parent = document) => [...parent.querySelectorAll(selector)];

  // Shared page references. The class names must match index.html.
  const body = document.body;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const gsap = window.gsap;
  const ScrollTrigger = window.ScrollTrigger;
  const menu = select('.hamenu');                 // full-screen / mobile menu
  const menuButton = select('.navbar-menu-btn');  // "three lines" button
  const themeButton = select('.theme-icon');      // moon / sun button
  let smoother = null;                            // set by initScrollEffects()


  /* ------------------------------------------------------------------------
     THEME (dark / light)
     Trigger: clicking the moon/sun button in the header.
     Adds or removes the "light" class on <body>; the CSS does the rest.
     Only the word "dark" or "light" is saved in the browser — no personal data.
     ------------------------------------------------------------------------ */
  const themePreference = {
    get() {
      try {
        return localStorage.getItem(SETTINGS.themeStorageKey);
      } catch {
        return null; // Some private/restricted browsers block storage.
      }
    },
    set(value) {
      try {
        localStorage.setItem(SETTINGS.themeStorageKey, value);
      } catch {
        // The theme still changes; it just will not be remembered.
      }
    }
  };

  function applyTheme(theme) {
    const isLight = theme === 'light';
    body.classList.toggle('light', isLight);

    if (themeButton) {
      themeButton.setAttribute('aria-pressed', String(isLight));
      themeButton.setAttribute('aria-label', isLight ? 'Switch to dark theme' : 'Switch to light theme');
    }

    // Some sections change height between themes; re-measure animations.
    if (ScrollTrigger) requestAnimationFrame(() => ScrollTrigger.refresh());
  }

  function initTheme() {
    applyTheme(themePreference.get() || SETTINGS.defaultTheme);

    themeButton?.addEventListener('click', () => {
      const nextTheme = body.classList.contains('light') ? 'dark' : 'light';
      applyTheme(nextTheme);
      themePreference.set(nextTheme);
    });
  }


  function buildNewsletterDraftLink(visitorEmail) {
    const subject = encodeURIComponent(SETTINGS.newsletterDraftSubject);
    const bodyText = encodeURIComponent(
      `Hello ByteX,\n\nPlease let me know about ByteX updates and services.\n` +
      `My email address: ${visitorEmail}\n`
    );
    return `mailto:${SETTINGS.contactEmail}?subject=${subject}&body=${bodyText}`;
  }

  function showNewsletterMessage(status, visitorEmail) {
    const link = document.createElement('a');
    link.href = buildNewsletterDraftLink(visitorEmail);
    link.textContent = 'Open an email draft to ByteX';

    status.replaceChildren(
      'ByteX does not have a newsletter service yet, so your address has not been saved or sent. ',
      link,
      ' (opens your own email app; nothing is sent until you press Send there).'
    );
    status.hidden = false;
  }

  function initNewsletter() {
    const form = select('#newsletter-form');
    const emailField = select('#newsletter-email');
    const status = select('#newsletter-status');
    if (!form || !emailField || !status) return;

    // Clear the error outline as soon as the visitor edits the field.
    emailField.addEventListener('input', () => emailField.removeAttribute('aria-invalid'));

    form.addEventListener('submit', event => {
      event.preventDefault(); // There is no server to submit to.

      if (!form.checkValidity()) {
        emailField.setAttribute('aria-invalid', 'true');
        status.textContent = 'Please enter a valid email address, for example name@example.com.';
        status.hidden = false;
        form.reportValidity();
        return;
      }

      emailField.removeAttribute('aria-invalid');
      showNewsletterMessage(status, emailField.value.trim());
    });
  }


  function closeAllSubmenus() {
    selectAll('.sub-menu', menu).forEach(submenu => {
      submenu.style.display = 'none';
      submenu.classList.remove('sub-open');
    });
    selectAll('.dmenu', menu).forEach(link => {
      link.classList.remove('dopen');
      link.setAttribute('aria-expanded', 'false');
    });
  }

  function setMenuOpen(open) {
    if (!menu || !menuButton) return;

    menu.inert = !open;
    menu.classList.toggle('open', open);
    menu.setAttribute('aria-hidden', String(!open));
    menu.setAttribute('role', 'dialog');
    menu.setAttribute('aria-modal', String(open));
    menuButton.setAttribute('aria-expanded', String(open));
    body.style.overflow = open ? 'hidden' : '';
    smoother?.paused(open); // stop the page scrolling behind the menu

    if (open) {
      select('.close-menu', menu)?.focus({ preventScroll: true });
    } else {
      closeAllSubmenus();
      menuButton.focus({ preventScroll: true });
    }
  }

  // Trigger: clicking a menu item that has a submenu (class "dmenu-children").
  function toggleSubmenu(link, event) {
    const submenu = select(':scope > .sub-menu', link.parentElement);
    if (!submenu) return;

    event.preventDefault();
    const open = !submenu.classList.contains('sub-open');
    submenu.classList.toggle('sub-open', open);
    submenu.style.display = open ? 'block' : 'none';
    link.classList.toggle('dopen', open);
    link.setAttribute('aria-expanded', String(open));
  }

  // Keeps the Tab key inside the open menu (keyboard accessibility).
  function keepFocusInsideMenu(event) {
    const controls = selectAll('a[href], button, [tabindex="0"]', menu)
      .filter(element => element.getClientRects().length && getComputedStyle(element).visibility !== 'hidden');
    const first = controls[0];
    const last = controls[controls.length - 1];

    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last?.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first?.focus();
    }
  }

  function initMenu() {
    menuButton?.addEventListener('click', () => setMenuOpen(!menu.classList.contains('open')));
    select('.close-menu')?.addEventListener('click', () => setMenuOpen(false));

    selectAll('.dmenu-children', menu || document).forEach(link => {
      link.setAttribute('aria-expanded', 'false');
      link.addEventListener('click', event => toggleSubmenu(link, event));
    });

    // Escape closes the menu; Tab stays inside it while it is open.
    document.addEventListener('keydown', event => {
      if (!menu?.classList.contains('open')) return;
      if (event.key === 'Escape') {
        event.preventDefault();
        setMenuOpen(false);
      }
      if (event.key === 'Tab') keepFocusInsideMenu(event);
    });
  }


  /* ------------------------------------------------------------------------
     DESKTOP DROPDOWNS (header navigation)
     Trigger: mouse hover or keyboard focus on a top menu item that has a
     submenu (class "menu-item-has-children").
     ------------------------------------------------------------------------ */
  function initDesktopDropdowns() {
    selectAll('.navbar .menu-item-has-children').forEach(item => {
      const submenu = select(':scope > .dropdown-menu', item);
      if (!submenu) return;

      const toggle = select(':scope > a', item);
      toggle?.setAttribute('aria-haspopup', 'true');

      const show = open => {
        submenu.classList.toggle('show', open);
        toggle?.setAttribute('aria-expanded', String(open));
      };

      item.addEventListener('mouseenter', () => show(true));
      item.addEventListener('mouseleave', () => show(false));
      item.addEventListener('focusin', () => show(true));
      item.addEventListener('focusout', event => {
        if (!item.contains(event.relatedTarget)) show(false);
      });
    });
  }


  /* ------------------------------------------------------------------------
     KEYBOARD SUPPORT for elements with role="button" that are not real
     <button> elements (menu open/close, slider arrows, back-to-top).
     Trigger: pressing Enter or Space while the element is focused.
     ------------------------------------------------------------------------ */
  function initKeyboardButtons() {
    selectAll('[role="button"]').forEach(control => {
      if (control.tagName === 'BUTTON') return;
      control.addEventListener('keydown', event => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          control.click();
        }
      });
    });
  }


  /* ------------------------------------------------------------------------
     ROLLING TEXT (desktop header links)
     Splits each ".rolling-text" label into letters for the hover animation.
     The link keeps one readable name for screen readers (aria-label).
     ------------------------------------------------------------------------ */
  function initRollingText() {
    selectAll('.rolling-text').forEach(element => {
      const text = element.textContent.trim();
      const link = element.closest('a');
      if (link && !link.getAttribute('aria-label')) link.setAttribute('aria-label', text);

      element.textContent = '';
      const block = document.createElement('div');
      block.className = 'block';
      block.setAttribute('aria-hidden', 'true');

      [...text].forEach(letter => {
        const span = document.createElement('span');
        span.className = 'letter';
        span.textContent = letter.trim() ? letter : '\u00a0';
        block.appendChild(span);
      });

      element.append(block, block.cloneNode(true));
    });
  }


  function initBackToTopAndHeader() {
    const progress = select('.progress-wrap');
    const progressPath = progress ? select('path', progress) : null;
    const pathLength = progressPath?.getTotalLength();
    const navbar = select('.navbar.navbar-expand-lg');

    if (progressPath && pathLength) {
      progressPath.style.strokeDasharray = `${pathLength} ${pathLength}`;
      progressPath.style.strokeDashoffset = pathLength;
    }

    let lastScroll = 0;
    let scrollQueued = false;

    function updateHeader(position) {
      if (!navbar) return;
      navbar.classList.toggle('mil-scroll', position > 0);
      navbar.classList.toggle('mil-sticky', position > (window.innerWidth <= 600 ? 32 : 150));
      navbar.classList.toggle('mil-nosticky', position < 1);
      navbar.classList.toggle('mil-slideUp', position > lastScroll && position > 150);
      navbar.classList.toggle('mil-slideDown', position < lastScroll && position > 0);
      selectAll('.navbar-collapse', navbar).forEach(collapse => {
        collapse.classList.toggle('mil-scroll', position > 0);
        collapse.style.top = `${navbar.offsetHeight}px`;
      });
    }

    function updateOnScroll() {
      const position = window.scrollY;
      const maximum = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);

      if (progressPath) progressPath.style.strokeDashoffset = pathLength * (1 - position / maximum);
      progress?.classList.toggle('active-progress', position > 150);
      updateHeader(position);

      lastScroll = position;
      scrollQueued = false;
    }

    window.addEventListener('scroll', () => {
      if (!scrollQueued) {
        scrollQueued = true;
        requestAnimationFrame(updateOnScroll);
      }
    }, { passive: true });
    updateOnScroll();

    progress?.addEventListener('click', () => {
      if (!reducedMotion && gsap) {
        gsap.to(window, { duration: SETTINGS.backToTopSeconds, scrollTo: 0, overwrite: 'auto' });
      } else {
        window.scrollTo({ top: 0, behavior: 'auto' });
      }
    });
  }



  initTheme();initNewsletter();initMenu();initDesktopDropdowns();initKeyboardButtons();initRollingText();initBackToTopAndHeader();
  document.addEventListener('click', event => {
    const link=event.target.closest('a[href]');
    if(link && !link.classList.contains('dmenu-children') && menu?.contains(link)) setMenuOpen(false);
  });
})();
