"""CSRF, login rate-limit, secure cookies, session timeout, security headers."""
import hmac, hashlib, os, re, secrets, time
from datetime import timedelta
from flask import request, session, redirect, url_for, Response

LOGIN = {"/teacher-login": "teacher_id", "/admin-login": "admin_id"}
SECURE = os.environ.get("COOKIE_SECURE", "1") != "0"   # local http testing: COOKIE_SECURE=0
IDLE, ABSOLUTE = 30 * 60, 8 * 3600
FORM = re.compile(r'<form\b(?=[^>]*\bmethod\s*=\s*["\']post["\'])[^>]*>', re.I)
HEAD = '<link rel="stylesheet" href="/static/css/fx.css?v=1"><script src="/static/js/fx.js?v=1"></script>'
CSP = ("default-src 'self'; script-src 'self'; script-src-attr 'unsafe-inline'; "
       "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
       "img-src 'self' data: https:; frame-src https://www.google.com; object-src 'none'; "
       "base-uri 'self'; form-action 'self'; frame-ancestors 'none'")

def harden(app, get_db):
    app.config.update(SESSION_COOKIE_NAME="__Host-atsbv" if SECURE else "atsbv",
        SESSION_COOKIE_SECURE=SECURE, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
        SESSION_COOKIE_PATH="/", PERMANENT_SESSION_LIFETIME=timedelta(seconds=ABSOLUTE),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024)
    ready = []

    def ua(): return hashlib.sha256(request.headers.get("User-Agent", "").encode()).hexdigest()[:16]
    def ip():
        if os.environ.get("VERCEL"):
            return request.headers.get("x-real-ip") or request.remote_addr or "?"
        return request.remote_addr or "?"
    def key(): return (request.path + ":" + request.form.get(LOGIN[request.path], "").strip().upper())[:80]
    def stop(text, code): return Response(text, code, mimetype="text/plain")

    def throttled():
        with get_db() as c:
            if not ready:
                c.execute("CREATE TABLE IF NOT EXISTS login_attempts(id BIGSERIAL PRIMARY KEY, ip TEXT NOT NULL, account TEXT NOT NULL, at TIMESTAMPTZ NOT NULL DEFAULT now())")
                c.execute("ALTER TABLE login_attempts ENABLE ROW LEVEL SECURITY")
                ready.append(1)
            a, i = key(), ip()
            c.execute("DELETE FROM login_attempts WHERE at < now() - interval '1 day'")
            c.execute("INSERT INTO login_attempts(ip,account) VALUES(%s,%s)", (i, a))
            c.commit()
            r = c.execute("""SELECT count(*) FILTER (WHERE ip=%s AND account=%s) AS p,
                count(*) FILTER (WHERE ip=%s) AS i, count(*) FILTER (WHERE account=%s) AS a
                FROM login_attempts WHERE at > now() - interval '15 minutes'""", (i, a, i, a)).fetchone()
        return r["p"] > 5 or r["i"] > 30 or r["a"] > 30

    @app.before_request
    def guard():
        p = request.path
        if p.startswith(("/static/", "/media/")):
            return
        if session.get("user_type"):
            now = time.time()
            if now - session.get("_seen", 0) > IDLE or now - session.get("_start", 0) > ABSOLUTE or session.get("_ua") != ua():
                session.clear()
            else:
                session["_seen"] = now
        if (p.startswith("/admin/") or p == "/admin-dashboard") and session.get("user_type") != "admin":
            return redirect(url_for("admin_login"))
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            sent, real = request.form.get("_csrf", ""), session.get("_csrf", "")
            if not real or not hmac.compare_digest(sent.encode(), real.encode()):
                return stop("Form expire ho gaya. Page refresh karke dobara try karein.", 400)
            if p in LOGIN and throttled():
                return stop("Bahut zyada login attempts. 15 minute baad try karein.", 429)
            if p == "/admin/teachers/add" and 0 < len(request.form.get("password", "")) < 10:
                return stop("Password kam se kam 10 characters ka rakhein.", 400)
            for f in request.files.values():
                if f.filename:
                    try:
                        from PIL import Image
                        Image.open(f.stream).verify()
                        f.stream.seek(0)
                    except Exception:
                        return stop("Yeh valid image nahi hai.", 400)

    @app.after_request
    def seal(resp):
        p = request.path
        if request.method == "POST" and p in LOGIN and resp.status_code == 302 and session.get("user_type"):
            session.permanent = True
            session.update(_start=time.time(), _seen=time.time(), _ua=ua())
            with get_db() as c:
                c.execute("DELETE FROM login_attempts WHERE ip=%s AND account=%s", (ip(), key()))
                c.commit()
        forms = 0
        if resp.mimetype == "text/html" and not resp.direct_passthrough:
            def add(m):
                token = session.get("_csrf") or secrets.token_urlsafe(32)
                session["_csrf"] = token
                return m.group(0) + f'<input type="hidden" name="_csrf" value="{token}">'
            html = resp.get_data(as_text=True).replace("width=device-width, initial-scale=1.0",
                "width=device-width, initial-scale=1.0, viewport-fit=cover", 1)
            html, forms = FORM.subn(add, html.replace("</head>", HEAD + "</head>", 1))
            resp.set_data(html)
        if forms or session.get("user_type"):
            resp.headers["Cache-Control"] = "no-store"
        resp.headers.update({"Content-Security-Policy": CSP, "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff", "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            "Cross-Origin-Opener-Policy": "same-origin"})
        if SECURE:
            resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return resp
