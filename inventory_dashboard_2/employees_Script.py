import bcrypt
from sqlalchemy import create_engine, text

# 🔌 DB connection
engine = create_engine(
    "mysql+mysqlconnector://root:asharaniyadav72@localhost/inventory_db"
)

# 📂 File path
file_path = "employees_credentials.txt"

# 🔄 Process file
with open(file_path, "r") as file:
    lines = file.readlines()

with engine.begin() as conn:
    for line in lines:
        # Extract ID
        emp_id = int(line.split("|")[0].split(":")[1].strip())

        # Extract Password
        password = line.split("Password:")[1].split("|")[0].strip()

        # 🔐 Hash password
        hashed = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        # 📝 Update DB
        conn.execute(
            text("""
                UPDATE employees
                SET password_hash = :hash
                WHERE id = :id
            """),
            {"hash": hashed, "id": emp_id}
        )

        print(f"✅ Updated ID {emp_id}")

print("🎉 All passwords updated successfully!")
