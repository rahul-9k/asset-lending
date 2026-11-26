import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base


load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not set in the .env file")

# 4. Create the SQLAlchemy engine
# pool_pre_ping=True checks if the connection is alive before using it.
# This is crucial for Supabase because free-tier databases drop idle connections.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# 5. Create a SessionLocal class
# autocommit=False means we control exactly when data is saved (using db.commit())
# autoflush=False prevents premature writes to the DB before we're ready
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 6. Create a Base class for our models to inherit from
Base = declarative_base()

# 7. Dependency to get the DB session for FastAPI routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

