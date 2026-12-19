/* ATSBV — lightweight animations & interactions (no layout thrash, no injected CSS) */
(function () {
    "use strict";
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    /* Header shadow on scroll + scroll-to-top button (one rAF-throttled listener) */
    function setupScroll() {
        var header = document.querySelector(".header");
        var btn = document.createElement("button");
        btn.id = "scrollTopBtn"; btn.type = "button";
        btn.setAttribute("aria-label", "Scroll to top"); btn.innerHTML = "&uarr;";
        document.body.appendChild(btn);
        btn.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });

        var ticking = false;
        function update() {
            var y = window.scrollY;
            if (header) header.classList.toggle("is-scrolled", y > 40);
            btn.classList.toggle("show", y > 400);
            ticking = false;
        }
        window.addEventListener("scroll", function () {
            if (!ticking) { ticking = true; requestAnimationFrame(update); }
        }, { passive: true });
        update();
    }

    /* Reveal-on-scroll: only items below the fold are hidden, so nothing flashes */
    function setupReveal() {
        if (reduceMotion || !("IntersectionObserver" in window)) return;
        var nodes = document.querySelectorAll(
            ".section-heading,.welcome-grid>div,.welcome-card,.highlight-card,.facility-card," +
            ".dashboard-card,.principal-photo,.principal-message,.notice,.teacher-table-card," +
            ".form-card,.login-card,.virtual-tour .container>*,.footer-grid>div,.dashboard-security,.admin-welcome"
        );
        var vh = window.innerHeight, counts = new Map(), pending = [];
        nodes.forEach(function (el) {
            var r = el.getBoundingClientRect();
            if (r.top < vh * 0.92 && r.bottom > 0) return;          /* already on screen */
            var n = counts.get(el.parentElement) || 0;
            counts.set(el.parentElement, n + 1);
            el.style.setProperty("--d", (n % 6) * 70 + "ms");
            var dir = "";
            if (el.matches(".principal-photo")) dir = "left";
            else if (el.matches(".principal-message")) dir = "right";
            else if (el.matches(".highlight-card,.facility-card,.dashboard-card")) dir = "zoom";
            el.setAttribute("data-reveal", dir);
            pending.push(el);
        });
        var io = new IntersectionObserver(function (entries) {
            entries.forEach(function (e) {
                if (!e.isIntersecting) return;
                var el = e.target; io.unobserve(el);
                el.classList.add("is-visible");
                /* clean up afterwards so normal hover transitions are not delayed */
                setTimeout(function () {
                    el.removeAttribute("data-reveal"); el.classList.remove("is-visible");
                    el.style.removeProperty("--d");
                }, 1200);
            });
        }, { threshold: 0.1, rootMargin: "0px 0px -40px 0px" });
        pending.forEach(function (el) { io.observe(el); });
    }

    /* Button ripple */
    function setupRipple() {
        var sel = ".teacher-login,.admin-login,.admin-primary-button,button[type='submit'],.cancel-button,.delete-button";
        document.addEventListener("click", function (e) {
            var btn = e.target.closest(sel);
            if (!btn || reduceMotion) return;
            var rect = btn.getBoundingClientRect(), size = Math.max(rect.width, rect.height);
            var s = document.createElement("span");
            s.className = "ripple-span";
            s.style.cssText = "width:" + size + "px;height:" + size + "px;left:" +
                (e.clientX - rect.left - size / 2) + "px;top:" + (e.clientY - rect.top - size / 2) + "px";
            btn.appendChild(s);
            setTimeout(function () { s.remove(); }, 650);
        });
    }

    /* Table row stagger (delay handled in CSS via --i) */
    function setupTables() {
        document.querySelectorAll(".teacher-table-card tbody").forEach(function (tb) {
            Array.prototype.forEach.call(tb.children, function (row, i) { row.style.setProperty("--i", i); });
        });
    }

    /* Login dropdown: close on outside click / Esc; close mobile menu after link tap */
    function setupMenus() {
        var menu = document.querySelector(".login-menu");
        var toggle = document.getElementById("navToggle");
        document.addEventListener("click", function (e) {
            if (menu && menu.open && !menu.contains(e.target)) menu.open = false;
            if (toggle && toggle.checked && !e.target.closest(".navbar")) toggle.checked = false;
        });
        document.addEventListener("keydown", function (e) {
            if (e.key !== "Escape") return;
            if (menu) menu.open = false;
            if (toggle) toggle.checked = false;
        });
    }

    function init() { setupScroll(); setupReveal(); setupRipple(); setupTables(); setupMenus(); }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
    else init();
})();
