/* ============================================================
   Intelligence Designed To Evolve — interactions
   Mobile menu + eased count-up stats
   ============================================================ */

/* ---------- Mobile menu ---------- */
const burger = document.querySelector(".burger");
const menu = document.querySelector(".mobile-menu");
const overlay = document.querySelector(".mobile-menu__overlay");

function isMobile() {
  return window.innerWidth <= 720;
}

function setMenu(open) {
  document.body.classList.toggle("menu-open", open);
  burger.setAttribute("aria-expanded", String(open));
  burger.setAttribute("aria-label", open ? "Close menu" : "Open menu");
  menu.hidden = !open;
}

burger.addEventListener("click", () => {
  setMenu(menu.hidden);
});

overlay.addEventListener("click", () => setMenu(false));

document.querySelectorAll(".mobile-menu__link, .mobile-menu__signin").forEach((link) => {
  link.addEventListener("click", () => setMenu(false));
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !menu.hidden) setMenu(false);
});

window.addEventListener("resize", () => {
  if (window.innerWidth > 720 && !menu.hidden) setMenu(false);
});

/* ---------- Count-up stats ---------- */
const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);

function renderValue(statEl, el, progress) {
  const target = parseFloat(statEl.dataset.target);
  const decimals = parseInt(statEl.dataset.decimals, 10) || 0;
  const suffix = statEl.dataset.suffix || "";
  const value = target * easeOutCubic(progress);
  el.textContent = value.toFixed(decimals) + suffix;
}

function animateCount(statEl, index) {
  const valueEl = statEl.querySelector(".stat__value");
  const duration = 1500 + index * 80;
  const startDelay = 480 + index * 90;
  const startAt = performance.now() + startDelay;

  function tick(now) {
    const elapsed = now - startAt;
    if (elapsed < 0) {
      requestAnimationFrame(tick);
      return;
    }
    const progress = Math.min(elapsed / duration, 1);
    renderValue(statEl, valueEl, progress);
    if (progress < 1) requestAnimationFrame(tick);
  }

  requestAnimationFrame(tick);
}

const statsObserver = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      const stat = entry.target;
      const valueEl = stat.querySelector(".stat__value");
      const index = Array.from(document.querySelectorAll(".stat")).indexOf(stat);
      statsObserver.unobserve(stat);
      animateCount(stat, index);
    });
  },
  { threshold: 0.25 }
);

document.querySelectorAll(".stat").forEach((stat) => {
  statsObserver.observe(stat);
});

/* ---------- Keep trust-brand icons on Font Awesome if CDN fails ---------- */
window.addEventListener("load", () => {
  document.querySelectorAll(".trust__inner i").forEach((icon) => {
    const style = window.getComputedStyle(icon, "::before");
    const content = style.getPropertyValue("content");
    if (!content || content === "none" || content === '""' || content === 'normal') {
      icon.style.display = "none";
    }
  });
});
