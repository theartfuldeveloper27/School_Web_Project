from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "vK7!qP2@xL9#nR4$zT8&bM6"  # Change this to a random secret key in production
DATABASE = os.path.join(app.root_path, "school.db")

DAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]
PERIODS = list(range(1,9))
IMAGE_EXTENSIONS = {"png","jpg","jpeg","webp","gif"}
PRINCIPAL_EXTENSIONS = {"png","jpg","jpeg","webp"}

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS teachers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        teacher_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        password TEXT NOT NULL,
        subject TEXT DEFAULT '',
        assigned_class TEXT DEFAULT '',
        class_teacher_of TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS admins(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        admin_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        password TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS classes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_name TEXT NOT NULL,
        section TEXT NOT NULL,
        UNIQUE(class_name,section)
    );
    CREATE TABLE IF NOT EXISTS teacher_subjects(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        teacher_id INTEGER NOT NULL,
        subject TEXT NOT NULL,
        FOREIGN KEY(teacher_id) REFERENCES teachers(id) ON DELETE CASCADE,
        UNIQUE(teacher_id,subject)
    );
    CREATE TABLE IF NOT EXISTS teacher_classes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        teacher_id INTEGER NOT NULL,
        class_id INTEGER NOT NULL,
        FOREIGN KEY(teacher_id) REFERENCES teachers(id) ON DELETE CASCADE,
        FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE CASCADE,
        UNIQUE(teacher_id,class_id)
    );
    CREATE TABLE IF NOT EXISTS timetable(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id INTEGER NOT NULL,
        teacher_id INTEGER NOT NULL,
        subject TEXT NOT NULL,
        day TEXT NOT NULL,
        period INTEGER NOT NULL,
        room TEXT DEFAULT '',
        UNIQUE(class_id,day,period),
        FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE CASCADE,
        FOREIGN KEY(teacher_id) REFERENCES teachers(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS notices(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        notice_date TEXT NOT NULL,
        description TEXT NOT NULL,
        important INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS gallery(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        event_date TEXT DEFAULT '',
        image_filename TEXT NOT NULL,
        description TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS achievements(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        achievement_date TEXT DEFAULT '',
        description TEXT DEFAULT '',
        category TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS facilities(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT DEFAULT '',
        category TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS school_info(
        id INTEGER PRIMARY KEY CHECK(id=1),
        school_name TEXT NOT NULL DEFAULT 'ATSBV',
        tagline TEXT DEFAULT '',
        address TEXT DEFAULT '',
        phone TEXT DEFAULT '',
        email TEXT DEFAULT '',
        about_text TEXT DEFAULT '',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS principal(
        id INTEGER PRIMARY KEY CHECK(id=1),
        name TEXT NOT NULL DEFAULT '',
        designation TEXT DEFAULT 'Principal',
        message TEXT DEFAULT '',
        photo_filename TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.execute("""INSERT OR IGNORE INTO school_info
        (id,school_name,about_text) VALUES(1,'ATSBV',
        'Official school information will be added here.')""")
    conn.execute("""INSERT OR IGNORE INTO principal
        (id,name,designation,message) VALUES(1,'','Principal','')""")
    conn.commit()
    conn.close()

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
        "latest_notices":conn.execute("""SELECT * FROM notices ORDER BY important DESC,date(notice_date) DESC,id DESC LIMIT 5""").fetchall(),
        "gallery_items":conn.execute("""SELECT * FROM gallery ORDER BY date(event_date) DESC,id DESC LIMIT 8""").fetchall(),
        "achievements":conn.execute("""SELECT * FROM achievements ORDER BY date(achievement_date) DESC,id DESC LIMIT 6""").fetchall(),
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
        ORDER BY date(achievement_date) DESC,id DESC""").fetchall(); conn.close()
    return render_template("achievements.html",achievements=rows)

@app.route("/notices")
def notices():
    conn=get_db(); rows=conn.execute("""SELECT * FROM notices
        ORDER BY important DESC,date(notice_date) DESC,id DESC""").fetchall(); conn.close()
    return render_template("notices.html",notices=rows)

@app.route("/gallery")
def gallery():
    conn=get_db(); rows=conn.execute("""SELECT * FROM gallery
        ORDER BY date(event_date) DESC,id DESC""").fetchall(); conn.close()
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
        conn=get_db(); teacher=conn.execute("SELECT * FROM teachers WHERE teacher_id=?",(tid,)).fetchone(); conn.close()
        ok=False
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
    teacher=conn.execute("SELECT * FROM teachers WHERE teacher_id=?",(tid,)).fetchone()
    if teacher is None:
        conn.close(); session.clear(); return redirect(url_for("teacher_login"))
    subjects=conn.execute("SELECT subject FROM teacher_subjects WHERE teacher_id=? ORDER BY subject",(teacher["id"],)).fetchall()
    classes=conn.execute("""SELECT c.class_name,c.section FROM teacher_classes tc
        JOIN classes c ON tc.class_id=c.id WHERE tc.teacher_id=?
        ORDER BY CAST(c.class_name AS INTEGER),c.section""",(teacher["id"],)).fetchall()
    timetable=conn.execute("""SELECT t.*,c.class_name,c.section FROM timetable t
        JOIN classes c ON t.class_id=c.id WHERE t.teacher_id=?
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
        conn=get_db(); admin=conn.execute("SELECT * FROM admins WHERE admin_id=?",(aid,)).fetchone(); conn.close()
        ok=False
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
            q=",".join("?"*len(class_ids))
            selected=conn.execute(f"SELECT class_name,section FROM classes WHERE id IN ({q}) ORDER BY CAST(class_name AS INTEGER),section",tuple(class_ids)).fetchall()
            assigned=", ".join(f"{r['class_name']}-{r['section']}" for r in selected)
        try:
            cur=conn.execute("""INSERT INTO teachers
                (teacher_id,name,password,subject,assigned_class,class_teacher_of)
                VALUES(?,?,?,?,?,?)""",(next_teacher_id(conn),name,generate_password_hash(password),
                ", ".join(subjects),assigned,cto))
            dbid=cur.lastrowid
            for subject in subjects:
                conn.execute("INSERT OR IGNORE INTO teacher_subjects(teacher_id,subject) VALUES(?,?)",(dbid,subject))
            for cid in class_ids:
                conn.execute("INSERT OR IGNORE INTO teacher_classes(teacher_id,class_id) VALUES(?,?)",(dbid,cid))
            conn.commit(); conn.close()
            return redirect(url_for("manage_teachers"))
        except sqlite3.IntegrityError:
            conn.rollback(); conn.close()
            return render_template("add-teacher.html",error="Could not create teacher account.",classes=classes)
    conn.close()
    return render_template("add-teacher.html",classes=classes)

@app.route("/admin/teachers/delete/<int:teacher_db_id>",methods=["POST"])
def delete_teacher(teacher_db_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM teachers WHERE id=?",(teacher_db_id,)); conn.commit(); conn.close()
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
            conn.execute("INSERT INTO classes(class_name,section) VALUES(?,?)",(cn,sec)); conn.commit(); conn.close()
            return redirect(url_for("manage_classes"))
        except sqlite3.IntegrityError:
            conn.close(); return render_template("add-class.html",error="This class and section already exist.")
    return render_template("add-class.html")

@app.route("/admin/classes/delete/<int:class_id>",methods=["POST"])
def delete_class(class_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM classes WHERE id=?",(class_id,)); conn.commit(); conn.close()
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
    busy=conn.execute("SELECT id FROM timetable WHERE teacher_id=? AND day=? AND period=?",(tid,day,period)).fetchone()
    if busy:
        conn.close(); return redirect(url_for("manage_timetable"))
    try:
        conn.execute("INSERT INTO timetable(class_id,teacher_id,subject,day,period,room) VALUES(?,?,?,?,?,?)",(cid,tid,subject,day,period,room))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
    conn.close()
    return redirect(url_for("manage_timetable"))

@app.route("/admin/timetable/delete/<int:entry_id>",methods=["POST"])
def delete_timetable(entry_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM timetable WHERE id=?",(entry_id,)); conn.commit(); conn.close()
    return redirect(url_for("manage_timetable"))

# ---------------- NOTICES ----------------

@app.route("/admin/notices")
def manage_notices():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); rows=conn.execute("SELECT * FROM notices ORDER BY important DESC,date(notice_date) DESC,id DESC").fetchall(); conn.close()
    return render_template("admin-notices.html",notices=rows)

@app.route("/admin/notices/add",methods=["POST"])
def add_notice():
    if not admin_only(): return redirect(url_for("admin_login"))
    title=request.form.get("title","").strip(); nd=request.form.get("notice_date","").strip()
    desc=request.form.get("description","").strip(); important=1 if request.form.get("important")=="1" else 0
    if not title or not nd or not desc: return redirect(url_for("manage_notices"))
    conn=get_db(); conn.execute("INSERT INTO notices(title,notice_date,description,important) VALUES(?,?,?,?)",(title,nd,desc,important)); conn.commit(); conn.close()
    return redirect(url_for("manage_notices"))

@app.route("/admin/notices/delete/<int:notice_id>",methods=["POST"])
def delete_notice(notice_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM notices WHERE id=?",(notice_id,)); conn.commit(); conn.close()
    return redirect(url_for("manage_notices"))

# ---------------- GALLERY ----------------

@app.route("/admin/gallery")
def manage_gallery():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); rows=conn.execute("SELECT * FROM gallery ORDER BY date(event_date) DESC,id DESC").fetchall(); conn.close()
    return render_template("admin-gallery.html",gallery_items=rows)

@app.route("/admin/gallery/add",methods=["POST"])
def add_gallery():
    if not admin_only(): return redirect(url_for("admin_login"))
    title=request.form.get("title","").strip(); event_date=request.form.get("event_date","").strip()
    desc=request.form.get("description","").strip(); image=request.files.get("image")
    if not title or not image or not image.filename or not allowed(image.filename,IMAGE_EXTENSIONS): return redirect(url_for("manage_gallery"))
    folder=os.path.join(app.root_path,"static","uploads","gallery"); os.makedirs(folder,exist_ok=True)
    filename=secure_filename(image.filename)
    if not filename: return redirect(url_for("manage_gallery"))
    base,ext=os.path.splitext(filename); candidate=filename; n=1
    while os.path.exists(os.path.join(folder,candidate)):
        candidate=f"{base}_{n}{ext}"; n+=1
    image.save(os.path.join(folder,candidate))
    conn=get_db(); conn.execute("INSERT INTO gallery(title,event_date,image_filename,description) VALUES(?,?,?,?)",(title,event_date,candidate,desc)); conn.commit(); conn.close()
    return redirect(url_for("manage_gallery"))

@app.route("/admin/gallery/delete/<int:gallery_id>",methods=["POST"])
def delete_gallery(gallery_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); row=conn.execute("SELECT image_filename FROM gallery WHERE id=?",(gallery_id,)).fetchone()
    if row:
        path=os.path.join(app.root_path,"static","uploads","gallery",row["image_filename"])
        if os.path.isfile(path): os.remove(path)
        conn.execute("DELETE FROM gallery WHERE id=?",(gallery_id,)); conn.commit()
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
            rows=conn.execute("SELECT * FROM achievements ORDER BY date(achievement_date) DESC,id DESC").fetchall()
            conn.close()
            return render_template("admin-achievements.html",achievements=rows,error="Achievement title is required.")
        conn.execute("INSERT INTO achievements(title,achievement_date,description,category) VALUES(?,?,?,?)",(title,ad,desc,category))
        conn.commit()
    rows=conn.execute("SELECT * FROM achievements ORDER BY date(achievement_date) DESC,id DESC").fetchall()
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
        "INSERT INTO achievements(title,achievement_date,description,category) VALUES(?,?,?,?)",
        (title, achievement_date, description, category)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("manage_achievements"))

@app.route("/admin/achievements/delete/<int:achievement_id>",methods=["POST"])
def delete_achievement(achievement_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM achievements WHERE id=?",(achievement_id,)); conn.commit(); conn.close()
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
        conn.execute("INSERT INTO facilities(name,description,category) VALUES(?,?,?)",(name,desc,category)); conn.commit()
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
        "INSERT INTO facilities(name,description,category) VALUES(?,?,?)",
        (name, description, category)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("manage_facilities"))

@app.route("/admin/facilities/delete/<int:facility_id>",methods=["POST"])
def delete_facility(facility_id):
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db(); conn.execute("DELETE FROM facilities WHERE id=?",(facility_id,)); conn.commit(); conn.close()
    return redirect(url_for("manage_facilities"))

# ---------------- SCHOOL INFO ----------------

@app.route("/admin/school-info",methods=["GET","POST"])
def manage_school_info():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db()
    if request.method=="POST":
        values=[request.form.get(x,"").strip() for x in ["school_name","tagline","address","phone","email","about_text"]]
        if not values[0]: values[0]="ATSBV"
        conn.execute("""UPDATE school_info SET school_name=?,tagline=?,address=?,phone=?,email=?,about_text=?,
            updated_at=CURRENT_TIMESTAMP WHERE id=1""",tuple(values)); conn.commit()
    info=conn.execute("SELECT * FROM school_info WHERE id=1").fetchone(); conn.close()
    return render_template("admin-school-info.html",school_info=info)

# ---------------- PRINCIPAL ----------------

@app.route("/admin/principal",methods=["GET","POST"])
def manage_principal():
    if not admin_only(): return redirect(url_for("admin_login"))
    conn=get_db()
    if request.method=="POST":
        name=request.form.get("name","").strip(); designation=request.form.get("designation","").strip()
        message=request.form.get("message","").strip(); image=request.files.get("photo")
        current=conn.execute("SELECT * FROM principal WHERE id=1").fetchone()
        photo=current["photo_filename"] if current else None
        if image and image.filename and allowed(image.filename,PRINCIPAL_EXTENSIONS):
            folder=os.path.join(app.root_path,"static","uploads","principal"); os.makedirs(folder,exist_ok=True)
            filename=secure_filename(image.filename)
            if filename:
                base,ext=os.path.splitext(filename); candidate=filename; n=1
                while os.path.exists(os.path.join(folder,candidate)):
                    candidate=f"{base}_{n}{ext}"; n+=1
                image.save(os.path.join(folder,candidate))
                if photo:
                    old=os.path.join(folder,photo)
                    if os.path.isfile(old): os.remove(old)
                photo=candidate
        conn.execute("""UPDATE principal SET name=?,designation=?,message=?,photo_filename=?,updated_at=CURRENT_TIMESTAMP WHERE id=1""",
                     (name,designation or "Principal",message,photo))
        conn.commit()
    principal=conn.execute("SELECT * FROM principal WHERE id=1").fetchone(); conn.close()
    return render_template("admin-principal.html",principal=principal)

# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# Initialize on import so Flask/reloader also has all tables.
init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0" , port=5000, debug=True)