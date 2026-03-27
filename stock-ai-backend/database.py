from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Paste your Neon Connection String here
DATABASE_URL = "postgresql://neondb_owner:npg_PaGpLy3bwe7D@ep-late-feather-aemi5akw-pooler.c-2.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

# Add pool_recycle and pool_pre_ping
engine = create_engine(
    DATABASE_URL,
    pool_recycle=300,  # Closes and reopens the connection every 5 minutes
    pool_pre_ping=True # Checks if the connection is alive before every query
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()