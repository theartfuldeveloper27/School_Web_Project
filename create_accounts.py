import sqlite3
from werkzeug.security import generate_password_hash

DATABASE = "school.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


conn = get_db()

# =========================
# ADMIN ACCOUNTS
# =========================

admin_accounts = [
    ("ADM999", "Website Admin", "Admin@12345"),
    ("ADM998", "School Principal", "Principal@12345")
]

for admin_id, name, password in admin_accounts:

    try:
        conn.execute(
            """
            INSERT INTO admins
            (admin_id, name, password)
            VALUES (?, ?, ?)
            """,
            (
                admin_id,
                name,
                generate_password_hash(password)
            )
        )

        print(f"Created admin: {admin_id}")

    except sqlite3.IntegrityError:
        print(f"{admin_id} already exists.")


# =========================
# TEST TEACHER
# =========================

try:

    conn.execute(
        """
        INSERT INTO teachers
        (teacher_id, name, password, subject,
         assigned_class, class_teacher_of)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            "TSL101",
            "Test Teacher",
            generate_password_hash("Teacher@12345"),
            "Computer Science",
            "Class 10",
            "Class 10"
        )
    )

    print("Created teacher: TSL101")

except sqlite3.IntegrityError:

    print("TSL101 already exists.")


conn.commit()
conn.close()

print("\nAccount setup complete.")