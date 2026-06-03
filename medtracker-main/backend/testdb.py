from app.core.database import SessionLocal, engine
from app.models.user import User
from sqlalchemy import text, inspect

if __name__ == "__main__":
    db = SessionLocal()
    print("Tables mapped:", inspect(engine).get_table_names())
    print("Session Direct:", db.execute(text("SELECT * FROM users")).fetchall())
    print("ORM:", db.query(User).all())
