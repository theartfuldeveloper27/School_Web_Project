"""Create initial ATSBV PostgreSQL accounts securely. Run once from the project root."""
import os
from getpass import getpass
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
from werkzeug.security import generate_password_hash

load_dotenv()
db_url = os.environ.get("DATABASE_URL")
if not db_url:
    raise SystemExit("DATABASE_URL is missing from your local .env")

def prompt_account(kind):
    print(f"\nCreate {kind} account")
    account_id = input(f"{kind} ID: ").strip().upper()
    name = input("Full name: ").strip()
    password = getpass("Set a strong password: ")
    confirm = getpass("Confirm password: ")
    if not account_id or not name or len(password) < 12 or password != confirm:
        raise SystemExit("Invalid details. Use matching passwords of at least 12 characters.")
    return account_id, name, generate_password_hash(password)

with psycopg.connect(db_url, row_factory=dict_row, prepare_threshold=None) as conn:
    while True:
        choice = input("\nCreate (A)dmin, (T)eacher, or (Q)uit? ").strip().lower()
        if choice == "q":
            break
        if choice == "a":
            aid, name, hashed = prompt_account("Admin")
            conn.execute("INSERT INTO admins(admin_id,name,password) VALUES(%s,%s,%s) ON CONFLICT (admin_id) DO NOTHING", (aid,name,hashed))
        elif choice == "t":
            tid, name, hashed = prompt_account("Teacher")
            conn.execute("INSERT INTO teachers(teacher_id,name,password) VALUES(%s,%s,%s) ON CONFLICT (teacher_id) DO NOTHING", (tid,name,hashed))
        else:
            print("Choose A, T, or Q.")
            continue
        conn.commit()
        print("Account saved (or ID already existed).")
