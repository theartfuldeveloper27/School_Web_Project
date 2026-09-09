/* =====================================================================
   ATSBV SCHOOL WEBSITE — script.js
   Adds animations, transitions & micro-interactions across every page
   (public site, admin portal, teacher portal) without touching any
   HTML or CSS files. All required styles are injected dynamically.
===================================================================== */

(function () {
    "use strict";

    /* -----------------------------------------------------------------
       0. INJECT ANIMATION CSS (keyframes + helper classes)
    ----------------------------------------------------------------- */
    function injectStyles() {
        const css = `
        /* Base reveal state */
        [data-reveal] {
            opacity: 0;
            transform: translateY(28px);
            transition: opacity 0.7s cubic-bezier(0.16, 1, 0.3, 1),
                        transform 0.7s cubic-bezier(0.16, 1, 0.3, 1);
            will-change: opacity, transform;
        }
        [data-reveal].is-visible {
            opacity: 1;
            transform: translateY(0);
        }
        [data-reveal="left"] { transform: translateX(-40px); }
        [data-reveal="left"].is-visible { transform: translateX(0); }
        [data-reveal="right"] { transform: translateX(40px); }
        [data-reveal="right"].is-visible { transform: translateX(0); }
        [data-reveal="zoom"] { transform: scale(0.88); }
        [data-reveal="zoom"].is-visible { transform: scale(1); }

        /* Header scroll state */
        .header {
            transition: box-shadow 0.35s ease, background 0.35s ease, min-height 0.35s ease;
        }
        .header.is-scrolled {
            box-shadow: 0 8px 30px rgba(0,0,0,0.08);
        }
        .header.is-scrolled .navbar {
            min-height: 70px;
        }
        .header .logo {
            transition: transform 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
        }
        .brand:hover .logo {
            transform: rotate(-8deg) scale(1.08);
        }

        /* Hero entrance */
        .hero-small,
        .hero h2,
        .hero-content > p:last-child {
            opacity: 0;
            transform: translateY(24px);
            animation: heroRise 0.85s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }
        .hero-small { animation-delay: 0.05s; }
        .hero h2 { animation-delay: 0.2s; }
        .hero-content > p:last-child { animation-delay: 0.4s; }

        @keyframes heroRise {
            to { opacity: 1; transform: translateY(0); }
        }

        /* Hero background subtle zoom */
        .hero {
            background-size: 112% !important;
            animation: heroZoom 14s ease-in-out infinite alternate;
        }
        @keyframes heroZoom {
            from { background-size: 112%; }
            to { background-size: 122%; }
        }

        /* Cards lift + glow on hover (grid + facility + highlight cards) */
        .dashboard-card,
        .highlight-card,
        .facility-card,
        .welcome-card,
        .teacher-table-card,
        .form-card,
        .login-card {
            transition: transform 0.35s cubic-bezier(0.16, 1, 0.3, 1),
                        box-shadow 0.35s ease;
        }
        .dashboard-card:hover,
        .highlight-card:hover,
        .facility-card:hover {
            transform: translateY(-8px);
            box-shadow: 0 20px 40px rgba(0,0,0,0.10);
        }
        .dashboard-card-icon,
        .highlight-card span,
        .facility-card span,
        .card-icon {
            transition: transform 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
            display: inline-block;
        }
        .dashboard-card:hover .dashboard-card-icon,
        .highlight-card:hover span,
        .facility-card:hover span,
        .welcome-card:hover .card-icon {
            transform: scale(1.18) rotate(-6deg);
        }

        /* Buttons — ripple + subtle press */
        .teacher-login,
        .admin-login,
        .admin-primary-button,
        .delete-button,
        .cancel-button,
        button[type="submit"] {
            position: relative;
            overflow: hidden;
            transition: transform 0.2s ease, box-shadow 0.25s ease, filter 0.25s ease;
        }
        .teacher-login:hover,
        .admin-login:hover,
        .admin-primary-button:hover,
        button[type="submit"]:hover {
            transform: translateY(-2px);
            filter: brightness(1.05);
            box-shadow: 0 10px 22px rgba(0,0,0,0.15);
        }
        .teacher-login:active,
        .admin-login:active,
        .admin-primary-button:active,
        button[type="submit"]:active {
            transform: translateY(0) scale(0.97);
        }
        .ripple-span {
            position: absolute;
            border-radius: 50%;
            background: rgba(255,255,255,0.55);
            transform: scale(0);
            animation: rippleAnim 0.6s ease-out;
            pointer-events: none;
        }
        @keyframes rippleAnim {
            to { transform: scale(2.6); opacity: 0; }
        }

        /* Nav links underline sweep */
        nav a:not(.teacher-login):not(.admin-login) {
            position: relative;
        }
        nav a:not(.teacher-login):not(.admin-login)::after {
            content: "";
            position: absolute;
            left: 0;
            bottom: -6px;
            width: 0%;
            height: 2px;
            background: #e34a35;
            transition: width 0.3s ease;
        }
        nav a:not(.teacher-login):not(.admin-login):hover::after {
            width: 100%;
        }

        /* Table rows stagger + hover */
        .teacher-table-card tbody tr {
            opacity: 0;
            transform: translateX(-14px);
            animation: rowIn 0.5s ease forwards;
            transition: background 0.25s ease;
        }
        .teacher-table-card tbody tr:hover {
            background: #fbfbfb;
        }
        @keyframes rowIn {
            to { opacity: 1; transform: translateX(0); }
        }

        /* Notices slide-in */
        .notice {
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        .notice:hover {
            transform: translateX(6px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.06);
        }

        /* Gallery images zoom on hover */
        .dashboard-card img {
            transition: transform 0.5s ease;
            overflow: hidden;
        }
        .dashboard-card:hover img {
            transform: scale(1.07);
        }

        /* Form input focus glow */
        input, textarea, select {
            transition: border-color 0.25s ease, box-shadow 0.25s ease, transform 0.2s ease;
        }
        input:focus, textarea:focus, select:focus {
            box-shadow: 0 0 0 4px rgba(227, 74, 53, 0.12);
            transform: translateY(-1px);
        }

        /* Login icon float */
        .login-icon {
            animation: floatY 3s ease-in-out infinite;
        }
        @keyframes floatY {
            0%, 100% { transform: translateY(0); }
            50% { transform: translateY(-8px); }
        }

        /* Page fade-in on load */
        body {
            animation: pageFadeIn 0.5s ease;
        }
        @keyframes pageFadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }

        /* Scroll-to-top button */
        #scrollTopBtn {
            position: fixed;
            bottom: 28px;
            right: 28px;
            width: 46px;
            height: 46px;
            border-radius: 50%;
            background: #e34a35;
            color: #fff;
            border: none;
            font-size: 20px;
            cursor: pointer;
            display: grid;
            place-items: center;
            box-shadow: 0 10px 25px rgba(0,0,0,0.18);
            opacity: 0;
            transform: translateY(20px) scale(0.8);
            pointer-events: none;
            transition: opacity 0.3s ease, transform 0.3s ease, background 0.3s ease;
            z-index: 2000;
        }
        #scrollTopBtn.show {
            opacity: 1;
            transform: translateY(0) scale(1);
            pointer-events: auto;
        }
        #scrollTopBtn:hover {
            background: #d9362e;
        }

        /* Reduced motion respect */
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                animation-duration: 0.001ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: 0.001ms !important;
            }
        }
        `;
        const styleTag = document.createElement("style");
        styleTag.setAttribute("id", "atsbv-animations");
        styleTag.textContent = css;
        document.head.appendChild(styleTag);
    }

    /* -----------------------------------------------------------------
       1. SCROLL REVEAL — tag sections/cards, observe, reveal on view
    ----------------------------------------------------------------- */
    function setupScrollReveal() {
        const selectors = [
            ".section-heading",
            ".welcome-grid > div",
            ".welcome-card",
            ".highlight-card",
            ".facility-card",
            ".dashboard-card",
            ".principal-photo",
            ".principal-message",
            ".notice",
            ".teacher-table-card",
            ".form-card",
            ".login-card",
            ".virtual-tour .container > *",
            ".footer-grid > div",
            ".dashboard-security",
            ".admin-welcome"
        ];

        const nodes = document.querySelectorAll(selectors.join(","));

        nodes.forEach((el, index) => {
            if (el.hasAttribute("data-reveal")) return;

            // Alternate direction for two-column grids for a nicer effect
            let direction = "";
            if (el.matches(".principal-photo")) direction = "left";
            else if (el.matches(".principal-message")) direction = "right";
            else if (el.matches(".highlight-card, .facility-card, .dashboard-card")) direction = "zoom";

            el.setAttribute("data-reveal", direction);
            el.style.transitionDelay = (index % 6) * 70 + "ms";
        });

        if (!("IntersectionObserver" in window)) {
            nodes.forEach((el) => el.classList.add("is-visible"));
            return;
        }

        const observer = new IntersectionObserver(
            (entries, obs) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        entry.target.classList.add("is-visible");
                        obs.unobserve(entry.target);
                    }
                });
            },
            { threshold: 0.12, rootMargin: "0px 0px -60px 0px" }
        );

        nodes.forEach((el) => observer.observe(el));
    }

    /* -----------------------------------------------------------------
       2. HEADER SCROLL EFFECT (shrink + shadow)
    ----------------------------------------------------------------- */
    function setupHeaderScroll() {
        const header = document.querySelector(".header");
        if (!header) return;

        function toggleScrolled() {
            if (window.scrollY > 40) {
                header.classList.add("is-scrolled");
            } else {
                header.classList.remove("is-scrolled");
            }
        }

        toggleScrolled();
        window.addEventListener("scroll", toggleScrolled, { passive: true });
    }

    /* -----------------------------------------------------------------
       3. BUTTON RIPPLE EFFECT
    ----------------------------------------------------------------- */
    function setupRipple() {
        const selector =
            ".teacher-login, .admin-login, .admin-primary-button, button[type='submit'], .cancel-button, .delete-button";

        document.addEventListener("click", function (e) {
            const btn = e.target.closest(selector);
            if (!btn) return;

            const rect = btn.getBoundingClientRect();
            const span = document.createElement("span");
            const size = Math.max(rect.width, rect.height);

            span.className = "ripple-span";
            span.style.width = span.style.height = size + "px";
            span.style.left = e.clientX - rect.left - size / 2 + "px";
            span.style.top = e.clientY - rect.top - size / 2 + "px";

            const computedPosition = getComputedStyle(btn).position;
            if (computedPosition === "static") {
                btn.style.position = "relative";
            }

            btn.appendChild(span);
            setTimeout(() => span.remove(), 650);
        });
    }

    /* -----------------------------------------------------------------
       4. TABLE ROWS — staggered entrance delay
    ----------------------------------------------------------------- */
    function setupTableStagger() {
        document.querySelectorAll(".teacher-table-card tbody").forEach((tbody) => {
            const rows = tbody.querySelectorAll("tr");
            rows.forEach((row, i) => {
                row.style.animationDelay = i * 60 + "ms";
            });
        });
    }

    /* -----------------------------------------------------------------
       5. DASHBOARD GRID — staggered card entrance delay (extra on top
          of scroll reveal, for a nicer "waterfall" effect)
    ----------------------------------------------------------------- */
    function setupGridStagger() {
        document.querySelectorAll(".dashboard-grid, .highlight-grid, .facility-grid").forEach((grid) => {
            const items = grid.children;
            Array.from(items).forEach((item, i) => {
                item.style.transitionDelay = i * 80 + "ms";
            });
        });
    }

    /* -----------------------------------------------------------------
       6. SCROLL-TO-TOP BUTTON
    ----------------------------------------------------------------- */
    function setupScrollTopButton() {
        const btn = document.createElement("button");
        btn.id = "scrollTopBtn";
        btn.type = "button";
        btn.setAttribute("aria-label", "Scroll to top");
        btn.innerHTML = "&uarr;";
        document.body.appendChild(btn);

        window.addEventListener(
            "scroll",
            function () {
                if (window.scrollY > 400) {
                    btn.classList.add("show");
                } else {
                    btn.classList.remove("show");
                }
            },
            { passive: true }
        );

        btn.addEventListener("click", function () {
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    /* -----------------------------------------------------------------
       7. DELETE CONFIRM — gentle shake before native confirm fires
          (only for forms without an existing onsubmit confirm)
    ----------------------------------------------------------------- */
    function setupDeleteFeedback() {
        document.querySelectorAll(".delete-button").forEach((btn) => {
            btn.addEventListener("mouseenter", function () {
                btn.style.transform = "rotate(-2deg)";
            });
            btn.addEventListener("mouseleave", function () {
                btn.style.transform = "";
            });
        });
    }

    /* -----------------------------------------------------------------
       8. MOBILE NAV WRAP ANIMATION (subtle fade for wrapped nav links
          on smaller screens where nav wraps to multiple lines)
    ----------------------------------------------------------------- */
    function setupNavEntrance() {
        const navLinks = document.querySelectorAll("nav a");
        navLinks.forEach((link, i) => {
            link.style.opacity = "0";
            link.style.transform = "translateY(-8px)";
            link.style.transition = `opacity 0.4s ease ${i * 45}ms, transform 0.4s ease ${i * 45}ms`;
            requestAnimationFrame(() => {
                setTimeout(() => {
                    link.style.opacity = "1";
                    link.style.transform = "translateY(0)";
                }, 30);
            });
        });
    }

    /* -----------------------------------------------------------------
       INIT
    ----------------------------------------------------------------- */
    function init() {
        injectStyles();
        setupHeaderScroll();
        setupNavEntrance();
        setupTableStagger();
        setupGridStagger();
        setupScrollReveal();
        setupRipple();
        setupScrollTopButton();
        setupDeleteFeedback();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();