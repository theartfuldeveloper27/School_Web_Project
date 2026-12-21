import io
import os
import time
import uuid
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from supabase import create_client
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, flash, Response, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("SECRET_KEY environment variable is missing")

DATABASE_URL = os.environ.get("DATABASE_URL")
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").strip()
SUPABASE_SECRET_KEY = (os.environ.get("SUPABASE_SECRET_KEY") or "").strip()
STORAGE_BUCKET = os.environ.get("SUPABASE_STORAGE_BUCKET", "school-media")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is missing")
if not SUPABASE_URL or not SUPABASE_SECRET_KEY:
    raise RuntimeError("SUPABASE_URL or SUPABASE_SECRET_KEY environment variable is missing")
supabase = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)

DAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]
PERIODS = list(range(1,9))
IMAGE_EXTENSIONS = {"png","jpg","jpeg","webp","gif"}
PRINCIPAL_EXTENSIONS = {"png","jpg","jpeg","webp"}

def get_db():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, prepare_threshold=None)

ALLOWED_MEDIA_TYPES = {".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp",".gif":"image/gif"}

def optimize_image(content, ext, max_side=1400):
    """Badi photo ko chhota WEBP bana do. Fail ho to original hi use hoga."""
    if ext == ".gif":
        return content, ext
    try:
        from PIL import Image, ImageOps
        img = Image.open(io.BytesIO(content))
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA" if (img.mode in ("LA", "P") or "transparency" in img.info) else "RGB")
        img.thumbnail((max_side, max_side))
        out = io.BytesIO()
        img.save(out, "WEBP", quality=82, method=4)
        data = out.getvalue()
        if len(data) < len(content):
            return data, ".webp"
    except Exception:
        app.logger.exception("Image optimization skipped")
    return content, ext

def upload_image(file_storage, folder):
    """Image ko database (media table) me save karta hai aur /media/<id> link lautata hai."""
    original = secure_filename(file_storage.filename or "")
    if not original:
        raise ValueError("Invalid image filename")
    ext = Path(original).suffix.lower()
    if ext not in ALLOWED_MEDIA_TYPES:
        raise ValueError("Unsupported image type")
    content = file_storage.read()
    if not content:
        raise ValueError("The uploaded image is empty")
    content, ext = optimize_image(content, ext)
    media_id = f"{folder}-{uuid.uuid4().hex}"
    conn = get_db()
    try:
        conn.execute("""CREATE TABLE IF NOT EXISTS media (
            id TEXT PRIMARY KEY,
            content_type TEXT NOT NULL,
            data BYTEA NOT NULL,
            created_at TIMESTAMPTZ DEFAULT now())""")
        conn.execute("INSERT INTO media(id,content_type,data) VALUES(%s,%s,%s)",
                     (media_id, ALLOWED_MEDIA_TYPES[ext], content))
        conn.commit()
    finally:
        conn.close()
    return f"/media/{media_id}"

def delete_storage_image(public_url):
    if not public_url or not public_url.startswith("/media/"):
        return
    media_id = public_url.split("/media/", 1)[1].split("?", 1)[0]
    try:
        conn = get_db()
        try:
            conn.execute("DELETE FROM media WHERE id=%s", (media_id,))
            conn.commit()
        finally:
            conn.close()
    except Exception:
        app.logger.exception("Could not remove media %s", media_id)

@app.route("/media/<media_id>")
def media(media_id):
    conn = get_db()
    try:
        row = conn.execute("SELECT content_type,data FROM media WHERE id=%s", (media_id,)).fetchone()
    finally:
        conn.close()
    if not row:
        abort(404)
    return Response(bytes(row["data"]), mimetype=row["content_type"], headers={
        "Cache-Control": "public, max-age=31536000, s-maxage=31536000, immutable",
        "X-Content-Type-Options": "nosniff"})

PUBLIC_ENDPOINTS = {"home","about","academics","facilities","faculty","achievements","notices","gallery","contact"}
HEADER_ENDPOINTS = PUBLIC_ENDPOINTS | {"teacher_login","admin_login"}
_SITE_CACHE = {"t": 0.0, "v": None}

def get_site_info():
    """School name/phone/email for the shared header; cached 60 sec per server instance."""
    now = time.time()
    if _SITE_CACHE["v"] is not None and now - _SITE_CACHE["t"] < 60:
        return _SITE_CACHE["v"]
    try:
        conn = get_db()
        try:
            row = conn.execute("SELECT school_name,tagline,phone,email FROM school_info WHERE id=1").fetchone()
        finally:
            conn.close()
        if row:
            _SITE_CACHE.update(t=now, v=row)
        return row
    except Exception:
        app.logger.exception("Could not load site info")
        return _SITE_CACHE["v"]

@app.context_processor
def inject_site_info():
    if request.endpoint in HEADER_ENDPOINTS:
        return {"site_info": get_site_info()}
    return {}

@app.after_request
def add_cache_headers(resp):
    # Public pages ko Vercel CDN 60 sec cache karega (login wale users ko hamesha fresh page)
    if (request.method == "GET" and request.endpoint in PUBLIC_ENDPOINTS
            and resp.status_code == 200 and not session.get("user_type")
            and "Set-Cookie" not in resp.headers):
        resp.headers["Cache-Control"] = "public, max-age=0, s-maxage=60, stale-while-revalidate=300"
    return resp

def admin_only():
    return session.get("user_type") == "admin"

def teacher_only():
    return session.get("user_type") == "teacher"

def allowed(filename, extensions):
    return "." in filename and filename.rsplit(".",1)[1].lower() in extensions

def next_teacher_id(conn):
    row = conn.execute("""SELECT teacher_id FROM teachers
        WHERE teacher_id LIKE 'TSL%'
        ORDER BY CAST(SUBSTR(teacher_id,4) AS INTEGER) DESC LIMIT 1""").fetchone()
    if not row:
        return "TSL101"
    try:
        return f"TSL{int(row['teacher_id'][3:])+1}"
    except (ValueError,TypeError):
        return "TSL101"

# ---------------- PUBLIC ----------------

@app.route("/")
def home():
    conn=get_db()
    data={
        "school_info":conn.execute("SELECT * FROM school_info WHERE id=1").fetchone(),
        "principal":conn.execute("SELECT * FROM principal WHERE id=1").fetchone(),
        "latest_notices":conn.execute("""SELECT * FROM notices ORDER BY important DESC,notice_date DESC,id DESC LIMIT 5""").fetchall(),
        "gallery_items":conn.execute("""SELECT * FROM gallery ORDER BY event_date DESC,id DESC LIMIT 8""").fetchall(),
        "achievements":conn.execute("""SELECT * FROM achievements ORDER BY achievement_date DESC,id DESC LIMIT 6""").fetchall(),
        "facilities":conn.execute("SELECT * FROM facilities ORDER BY category,name").fetchall()
    }
    conn.close()
    return render_template("index.html",**data)

@app.route("/about")
def about():
    conn=get_db()
    school_info=conn.execute("SELECT * FROM school_info WHERE id=1").fetchone()
    principal=conn.execute("SELECT * FROM principal WHERE id=1").fetchone()
    conn.close()
    return render_template("about.html",school_info=school_info,principal=principal)

@app.route("/academics")
def academics(): return render_template("academics.html")

@app.route("/facilities")
def facilities():
    conn=get_db(); rows=conn.execute("SELECT * FROM facilities ORDER BY category,name").fetchall(); conn.close()
    return render_template("facilities.html",facilities=rows)

@app.route("/faculty")
def faculty():
    conn=get_db(); rows=conn.execute("""SELECT id,teacher_id,name,subject,assigned_class,class_teacher_of
        FROM teachers ORDER BY name""").fetchall(); conn.close()
    return render_template("faculty.html",teachers=rows)

@app.route("/achievements")
def achievements():
    conn=get_db(); rows=conn.execute("""SELECT * FROM achievements
        ORDER BY achievement_date DESC,id DESC""").fetchall(); conn.close()
    return render_template("achievements.html",achievements=rows)

@app.route("/notices")
def notices():
    conn=get_db(); rows=conn.execute("""SELECT * FROM notices
        ORDER BY important DESC,notice_date DESC,id DESC""").fetchall(); conn.close()
    return render_template("notices.html",notices=rows)

@app.route("/gallery")
def gallery():
    conn=get_db(); rows=conn.execute("""SELECT * FROM gallery
        ORDER BY event_date DESC,id DESC""").fetchall(); conn.close()
    return render_template("gallery.html",gallery_items=rows)

@app.route("/contact")
def contact():
    conn=get_db(); info=conn.execute("SELECT * FROM school_info WHERE id=1").fetchone(); conn.close()
    return render_template("contact.html",school_info=info)

# ---------------- TEACHER ----------------

@app.route("/teacher-login",methods=["GET","POST"])
def teacher_login():
    if request.method=="POST":
        tid=request.form.get("teacher_id","").strip().upper()
        password=request.form.get("password","")
        conn=get_db(); teacher=conn.execute("SELECT * FROM teachers WHERE teacher_id=%s",(tid,)).fetchone(); conn.close()
        ok=False
        if not teacher: check_password_hash(DUMMY_HASH,password)
        if teacher:
            try: ok=check_password_hash(teacher["password"],password)
            except (ValueError,TypeError): ok=False
        if ok:
            session.clear(); session["user_type"]="teacher"; session["teacher_id"]=teacher["teacher_id"]
            return redirect(url_for("teacher_dashboard"))
        return render_template("teacher-login.html",error="Invalid Teacher ID or Password.")
    return render_template("teacher-login.html")

@app.route("/teacher-dashboard")
def teacher_dashboard():
    if not teacher_only(): return redirect(url_for("teacher_login"))
    conn=get_db(); tid=session.get("teacher_id")
    teacher=conn.execute("SELECT * FROM teachers WHERE teacher_id=%s",(tid,)).fetchone()
    if teacher is None:
        conn.close(); session.clear(); return redirect(url_for("teacher_login"))
    subjects=conn.execute("SELECT subject FROM teacher_subjects WHERE teacher_id=%s ORDER BY subject",(teacher["id"],)).fetchall()
    classes=conn.execute("""SELECT c.class_name,c.section FROM teacher_classes tc
        JOIN classes c ON tc.class_id=c.id WHERE tc.teacher_id=%s
        ORDER BY CAST(c.class_name AS INTEGER),c.section""",(teacher["id"],)).fetchall()
    timetable=conn.execute("""SELECT t.*,c.class_name,c.section FROM timetable t
        JOIN classes c ON t.class_id=c.id WHERE t.teacher_id=%s
        ORDER BY CASE t.day WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2
        WHEN 'Wednesday' THEN 3 WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5
        WHEN 'Saturday' THEN 6 ELSE 7 END,t.period""",(teacher["id"],)).fetchall()
    conn.close()
    return render_template("teacher-dashboard.html",teacher=teacher,subjects=subjects,
                           classes=classes,teacher_timetable=timetable,days=DAYS,periods=PERIODS)

# ---------------- ADMIN LOGIN/DASHBOARD ----------------

@app.route("/admin-login",methods=["GET","POST"])
def admin_login():
    if request.method=="POST":
        aid=request.form.get("admin_id","").strip().upper()
        password=request.form.get("password","")
        conn=get_db(); admin=conn.execute("SELECT * FROM admins WHERE admin_id=%s",(aid,)).fetchone(); conn.close()
        ok=False
        if not admin: check_password_hash(DUMMY_HASH,password)
        if admin:
            try: ok=check_password_hash(admin["password"],password)
            except (ValueError,TypeError): ok=False
        if ok:
            session.clear(); session["user_type"]="admin"; session["admin_id"]=admin["admin_id"]
            return redirect(url_for("admin_dashboard"))
        return render_template("admin-login.html",error="Invalid Admin ID or Password.")
    return render_template("admin-login.html")

@app.route("/admin-dashboard")
def admin_dashboard():
    if not admin_only(): return redirect(url_for("admin_login"))
    return render_template("admin-dashboard.html")

# ---------------- TEACHERS ----------------

@app.route("/admin/teachers")
def manage_teachers():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); rows=conn.execute("SELECT * FROM teachers ORDER BY teacher_id").fetchall(); conn.close()
    return render_template("teachers.html",teachers=rows)

@app.route("/admin/teachers/add",methods=["GET","POST"])
def add_teacher():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db()
    classes=conn.execute("SELECT * FROM classes ORDER BY CAST(class_name AS INTEGER),section").fetchall()
    if request.method=="POST":
        name=request.form.get("name","").strip()
        password=request.form.get("password","")
        subjects=[x.strip() for x in request.form.getlist("subjects") if x.strip()]
        class_ids=[]
        for x in request.form.getlist("class_ids"):
            try: class_ids.append(int(x))
            except ValueError: pass
        cto=request.form.get("class_teacher_of","").strip()
        if not name or not password:
            conn.close()
            return render_template("add-teacher.html",error="Teacher name and password are required.",classes=classes)
        assigned=""
        if class_ids:
            q=",".join(["%s"]*len(class_ids))
            selected=conn.execute(f"SELECT class_name,section FROM classes WHERE id IN ({q}) ORDER BY CAST(class_name AS INTEGER),section",tuple(class_ids)).fetchall()
            assigned=", ".join(f"{r['class_name']}-{r['section']}" for r in selected)
        try:
            cur=conn.execute("""INSERT INTO teachers
                (teacher_id,name,password,subject,assigned_class,class_teacher_of)
                VALUES(%s,%s,%s,%s,%s,%s) RETURNING id""", (next_teacher_id(conn),name,generate_password_hash(password),
                ", ".join(subjects),assigned,cto))
            dbid=cur.fetchone()["id"]
            for subject in subjects:
                conn.execute("INSERT INTO teacher_subjects(teacher_id,subject) VALUES(%s,%s) ON CONFLICT (teacher_id,subject) DO NOTHING",(dbid,subject))
            for cid in class_ids:
                conn.execute("INSERT INTO teacher_classes(teacher_id,class_id) VALUES(%s,%s) ON CONFLICT (teacher_id,class_id) DO NOTHING",(dbid,cid))
            conn.commit(); conn.close()
            return redirect(url_for("manage_teachers"))
        except psycopg.IntegrityError:
            conn.rollback(); conn.close()
            return render_template("add-teacher.html",error="Could not create teacher account.",classes=classes)
    conn.close()
    return render_template("add-teacher.html",classes=classes)

@app.route("/admin/teachers/delete/<int:teacher_db_id>",methods=["POST"])
def delete_teacher(teacher_db_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM teachers WHERE id=%s",(teacher_db_id,)); conn.commit(); conn.close()
    return redirect(url_for("manage_teachers"))

# ---------------- CLASSES ----------------

@app.route("/admin/classes")
def manage_classes():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); rows=conn.execute("SELECT * FROM classes ORDER BY CAST(class_name AS INTEGER),section").fetchall(); conn.close()
    return render_template("classes.html",classes=rows)

@app.route("/admin/classes/add",methods=["GET","POST"])
def add_class():
    if not admin_only(): return redirect(url_for("admin_login"))
    if request.method=="POST":
        cn=request.form.get("class_name","").strip(); sec=request.form.get("section","").strip().upper()
        if not cn or not sec: return render_template("add-class.html",error="Class and section are required.")
        conn=get_db()
        try:
            conn.execute("INSERT INTO classes(class_name,section) VALUES(%s,%s)",(cn,sec)); conn.commit(); conn.close()
            return redirect(url_for("manage_classes"))
        except psycopg.IntegrityError:
            conn.close(); return render_template("add-class.html",error="This class and section already exist.")
    return render_template("add-class.html")

@app.route("/admin/classes/delete/<int:class_id>",methods=["POST"])
def delete_class(class_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM classes WHERE id=%s",(class_id,)); conn.commit(); conn.close()
    return redirect(url_for("manage_classes"))

# ---------------- TIMETABLE ----------------

@app.route("/admin/timetable")
def manage_timetable():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db()
    classes=conn.execute("SELECT * FROM classes ORDER BY CAST(class_name AS INTEGER),section").fetchall()
    teachers=conn.execute("SELECT id,teacher_id,name FROM teachers ORDER BY teacher_id").fetchall()
    timetable=conn.execute("""SELECT t.*,c.class_name,c.section,te.name teacher_name,te.teacher_id teacher_code
        FROM timetable t JOIN classes c ON t.class_id=c.id JOIN teachers te ON t.teacher_id=te.id
        ORDER BY CAST(c.class_name AS INTEGER),c.section,
        CASE t.day WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3
        WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 WHEN 'Saturday' THEN 6 ELSE 7 END,t.period""").fetchall()
    conn.close()
    return render_template("timetable.html",classes=classes,teachers=teachers,timetable=timetable,days=DAYS,periods=PERIODS)

@app.route("/admin/timetable/add",methods=["POST"])
def add_timetable():
    if not admin_only(): return redirect(url_for("admin_login"))
    try:
        cid=int(request.form.get("class_id","")); tid=int(request.form.get("teacher_id","")); period=int(request.form.get("period",""))
    except ValueError:
        return redirect(url_for("manage_timetable"))
    subject=request.form.get("subject","").strip(); day=request.form.get("day","").strip(); room=request.form.get("room","").strip()
    if not subject or day not in DAYS or period not in PERIODS: return redirect(url_for("manage_timetable"))
    conn=get_db()
    busy=conn.execute("SELECT id FROM timetable WHERE teacher_id=%s AND day=%s AND period=%s",(tid,day,period)).fetchone()
    if busy:
        conn.close(); return redirect(url_for("manage_timetable"))
    try:
        conn.execute("INSERT INTO timetable(class_id,teacher_id,subject,day,period,room) VALUES(%s,%s,%s,%s,%s,%s)",(cid,tid,subject,day,period,room))
        conn.commit()
    except psycopg.IntegrityError:
        conn.rollback()
    conn.close()
    return redirect(url_for("manage_timetable"))

@app.route("/admin/timetable/delete/<int:entry_id>",methods=["POST"])
def delete_timetable(entry_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM timetable WHERE id=%s",(entry_id,)); conn.commit(); conn.close()
    return redirect(url_for("manage_timetable"))

# ---------------- NOTICES ----------------

@app.route("/admin/notices")
def manage_notices():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); rows=conn.execute("SELECT * FROM notices ORDER BY important DESC,notice_date DESC,id DESC").fetchall(); conn.close()
    return render_template("admin-notices.html",notices=rows)

@app.route("/admin/notices/add",methods=["POST"])
def add_notice():
    if not admin_only(): return redirect(url_for("admin_login"))
    title=request.form.get("title","").strip(); nd=request.form.get("notice_date","").strip()
    desc=request.form.get("description","").strip(); important=1 if request.form.get("important")=="1" else 0
    if not title or not nd or not desc: return redirect(url_for("manage_notices"))
    conn=get_db(); conn.execute("INSERT INTO notices(title,notice_date,description,important) VALUES(%s,%s,%s,%s)",(title,nd,desc,important)); conn.commit(); conn.close()
    return redirect(url_for("manage_notices"))

@app.route("/admin/notices/delete/<int:notice_id>",methods=["POST"])
def delete_notice(notice_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM notices WHERE id=%s",(notice_id,)); conn.commit(); conn.close()
    return redirect(url_for("manage_notices"))

# ---------------- GALLERY ----------------

@app.route("/admin/gallery")
def manage_gallery():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); rows=conn.execute("SELECT * FROM gallery ORDER BY event_date DESC,id DESC").fetchall(); conn.close()
    return render_template("admin-gallery.html",gallery_items=rows)

@app.route("/admin/gallery/add",methods=["POST"])
def add_gallery():
    if not admin_only(): return redirect(url_for("admin_login"))
    title=request.form.get("title","").strip(); event_date=request.form.get("event_date","").strip()
    desc=request.form.get("description","").strip(); image=request.files.get("image")
    if not title or not image or not image.filename or not allowed(image.filename,IMAGE_EXTENSIONS): return redirect(url_for("manage_gallery"))
    try:
        image_url = upload_image(image, "gallery")
    except Exception:
        app.logger.exception("Gallery image upload failed")
        return redirect(url_for("manage_gallery"))
    conn=get_db()
    try:
        conn.execute("INSERT INTO gallery(title,event_date,image_filename,description) VALUES(%s,%s,%s,%s)",(title,event_date,image_url,desc))
        conn.commit()
    finally:
        conn.close()
    return redirect(url_for("manage_gallery"))

@app.route("/admin/gallery/delete/<int:gallery_id>",methods=["POST"])
def delete_gallery(gallery_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db()
    row=conn.execute("SELECT image_filename FROM gallery WHERE id=%s",(gallery_id,)).fetchone()
    if row:
        conn.execute("DELETE FROM gallery WHERE id=%s",(gallery_id,)); conn.commit()
        delete_storage_image(row["image_filename"])
    conn.close(); return redirect(url_for("manage_gallery"))

# ---------------- ACHIEVEMENTS ----------------

@app.route("/admin/achievements",methods=["GET","POST"])
def manage_achievements():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db()
    if request.method=="POST":
        title=request.form.get("title","").strip()
        ad=request.form.get("achievement_date","").strip()
        desc=request.form.get("description","").strip()
        category=request.form.get("category","").strip()
        if not title:
            rows=conn.execute("SELECT * FROM achievements ORDER BY achievement_date DESC,id DESC").fetchall()
            conn.close()
            return render_template("admin-achievements.html",achievements=rows,error="Achievement title is required.")
        conn.execute("INSERT INTO achievements(title,achievement_date,description,category) VALUES(%s,%s,%s,%s)",(title,ad,desc,category))
        conn.commit()
    rows=conn.execute("SELECT * FROM achievements ORDER BY achievement_date DESC,id DESC").fetchall()
    conn.close()
    return render_template("admin-achievements.html",achievements=rows)

@app.route("/admin/achievements/add", methods=["POST"])
def add_achievement():
    """Add a new achievement from the admin achievements form."""
    if not admin_only():
        return redirect(url_for("admin_login"))

    title = request.form.get("title", "").strip()
    achievement_date = request.form.get("achievement_date", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", "").strip()

    if not title:
        return redirect(url_for("manage_achievements"))

    conn = get_db()
    conn.execute(
        "INSERT INTO achievements(title,achievement_date,description,category) VALUES(%s,%s,%s,%s)",
        (title, achievement_date, description, category)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("manage_achievements"))

@app.route("/admin/achievements/delete/<int:achievement_id>",methods=["POST"])
def delete_achievement(achievement_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM achievements WHERE id=%s",(achievement_id,)); conn.commit(); conn.close()
    return redirect(url_for("manage_achievements"))

# ---------------- FACILITIES ----------------

@app.route("/admin/facilities",methods=["GET","POST"])
def manage_facilities():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db()
    if request.method=="POST":
        name=request.form.get("name","").strip(); desc=request.form.get("description","").strip(); category=request.form.get("category","").strip()
        if not name:
            rows=conn.execute("SELECT * FROM facilities ORDER BY category,name").fetchall()
            conn.close()
            return render_template("admin-facilities.html",facilities=rows,error="Facility name is required.")
        conn.execute("INSERT INTO facilities(name,description,category) VALUES(%s,%s,%s)",(name,desc,category)); conn.commit()
    rows=conn.execute("SELECT * FROM facilities ORDER BY category,name").fetchall(); conn.close()
    return render_template("admin-facilities.html",facilities=rows)

@app.route("/admin/facilities/add", methods=["POST"])
def add_facility():
    """Add a new facility from the admin facilities form."""
    if not admin_only():
        return redirect(url_for("admin_login"))

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", "").strip()

    if not name:
        return redirect(url_for("manage_facilities"))

    conn = get_db()
    conn.execute(
        "INSERT INTO facilities(name,description,category) VALUES(%s,%s,%s)",
        (name, description, category)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("manage_facilities"))

@app.route("/admin/facilities/delete/<int:facility_id>",methods=["POST"])
def delete_facility(facility_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM facilities WHERE id=%s",(facility_id,)); conn.commit(); conn.close()
    return redirect(url_for("manage_facilities"))

# ---------------- SCHOOL INFO ----------------

@app.route("/admin/school-info",methods=["GET","POST"])
def manage_school_info():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db()
    if request.method=="POST":
        values=[request.form.get(x,"").strip() for x in ["school_name","tagline","address","phone","email","about_text"]]
        if not values[0]: values[0]="ATSBV"
        conn.execute("""UPDATE school_info SET school_name=%s,tagline=%s,address=%s,phone=%s,email=%s,about_text=%s,
            updated_at=CURRENT_TIMESTAMP WHERE id=1""",tuple(values)); conn.commit()
    info=conn.execute("SELECT * FROM school_info WHERE id=1").fetchone(); conn.close()
    return render_template("admin-school-info.html",school_info=info)

# ---------------- PRINCIPAL ----------------

@app.route("/admin/principal",methods=["GET","POST"])
def manage_principal():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db()
    try:
        # Fresh database me id=1 wali row nahi hoti, isliye pehle bana lo
        conn.execute("INSERT INTO principal(id) VALUES(1) ON CONFLICT (id) DO NOTHING")
        conn.commit()
        if request.method=="POST":
            name=request.form.get("name","").strip(); designation=request.form.get("designation","").strip()
            message=request.form.get("message","").strip(); image=request.files.get("photo")
            current=conn.execute("SELECT * FROM principal WHERE id=1").fetchone()
            photo=current["photo_filename"] if current else None
            if image and image.filename:
                if not allowed(image.filename,PRINCIPAL_EXTENSIONS):
                    flash("Photo sirf PNG, JPG, JPEG ya WEBP format me honi chahiye.","error")
                else:
                    try:
                        new_photo = upload_image(image, "principal")
                        if photo:
                            delete_storage_image(photo)
                        photo = new_photo
                        flash("Photo upload ho gayi.","success")
                    except Exception as e:
                        app.logger.exception("Principal photo upload failed")
                        flash(f"Photo upload fail hui: {e}","error")
            conn.execute("""UPDATE principal SET name=%s,designation=%s,message=%s,photo_filename=%s,updated_at=CURRENT_TIMESTAMP WHERE id=1""",
                         (name,designation or "Principal",message,photo))
            conn.commit()
            return redirect(url_for("manage_principal"))
        principal=conn.execute("SELECT * FROM principal WHERE id=1").fetchone()
    finally:
        conn.close()
    return render_template("admin-principal.html",principal=principal)

# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

DUMMY_HASH = generate_password_hash("dummy-password")
from security import harden
harden(app, get_db)

if __name__ == "__main__":
    app.run(host="0.0.0.0" , port=5000, debug=False)