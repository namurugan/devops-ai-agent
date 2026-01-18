from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from urllib.parse import quote

# Database URL - can be overridden via environment variable
# PostgreSQL format: postgresql://user:password@host:port/database
# Default: Supabase PostgreSQL database
# SQLite fallback: sqlite:///./tasks.db (if needed for local testing)
#"postgresql://postgres:admin@localhost:5432/taskdb"

# Default connection string - Transaction Pooler URL (port 6543)
# IMPORTANT: Use connection pooler (port 6543) instead of direct connection (port 5432)
# Direct connection (port 5432) is blocked by Supabase unless IP is allowlisted
# Transaction pooler URL format: postgresql://postgres.PROJECT_REF:[PASSWORD]@REGION.pooler.supabase.com:6543/postgres
# Password is URL-encoded: ! becomes %21
_default_password = "Naveenkumar1698!"
_default_url_encoded_password = quote(_default_password, safe="")
_default_connection_string = f"postgresql://postgres.hpbjvghtvnjqfzrgjwrt:{_default_url_encoded_password}@aws-1-ap-south-1.pooler.supabase.com:6543/postgres"

# Validate connection string - warn if using direct connection (port 5432)
if "db.hpbjvghtvnjqfzrgjwrt.supabase.co:5432" in _default_connection_string or ":5432" in _default_connection_string:
    print("WARNING: Using direct connection (port 5432). This may be blocked by Supabase!")
    print("Use connection pooler (port 6543) instead: aws-1-ap-south-1.pooler.supabase.com:6543")

DATABASE_URL = os.getenv("DATABASE_URL", _default_connection_string)

# Validate DATABASE_URL - check if it's using direct connection (port 5432) which is blocked
if DATABASE_URL and ("db.hpbjvghtvnjqfzrgjwrt.supabase.co:5432" in DATABASE_URL or 
                      (":5432" in DATABASE_URL and "pooler" not in DATABASE_URL)):
    print("=" * 70)
    print("ERROR: DATABASE_URL is using direct connection (port 5432) which is blocked!")
    print("=" * 70)
    print("Direct connection to Supabase is blocked unless your IP is allowlisted.")
    print("SOLUTION: Use connection pooler (port 6543) instead.")
    print("")
    print("Correct format:")
    print("postgresql://postgres.hpbjvghtvnjqfzrgjwrt:[PASSWORD]@aws-1-ap-south-1.pooler.supabase.com:6543/postgres")
    print("")
    print("Current DATABASE_URL:", DATABASE_URL.split('@')[0] + '@[HIDDEN]' if '@' in DATABASE_URL else DATABASE_URL)
    print("=" * 70)
    # Override with pooler connection if direct connection detected
    if "db.hpbjvghtvnjqfzrgjwrt.supabase.co:5432" in DATABASE_URL:
        print("AUTO-FIXING: Switching to connection pooler...")
        DATABASE_URL = DATABASE_URL.replace("db.hpbjvghtvnjqfzrgjwrt.supabase.co:5432", 
                                            "aws-1-ap-south-1.pooler.supabase.com:6543")
        # Also fix username if needed
        if DATABASE_URL.startswith("postgresql://postgres:"):
            DATABASE_URL = DATABASE_URL.replace("postgresql://postgres:", 
                                               "postgresql://postgres.hpbjvghtvnjqfzrgjwrt:")
        print("Fixed DATABASE_URL:", DATABASE_URL.split('@')[0] + '@[HIDDEN]' if '@' in DATABASE_URL else DATABASE_URL)

# Log which database URL is being used (hide password for security)
if DATABASE_URL:
    db_url_display = DATABASE_URL.split('@')[0] + '@[HIDDEN]' if '@' in DATABASE_URL else DATABASE_URL
    print(f"Using DATABASE_URL: {db_url_display}")
    if "localhost" in DATABASE_URL or "127.0.0.1" in DATABASE_URL:
        print("WARNING: Using localhost database. If deploying to Render, set DATABASE_URL environment variable!")
    if "pooler" in DATABASE_URL and ":6543" in DATABASE_URL:
        print("INFO: Using Supabase connection pooler (correct configuration)")

# Create engine based on database type
if DATABASE_URL.startswith("sqlite"):
    # For SQLite, we need to add check_same_thread=False
    engine = create_engine(
        DATABASE_URL, connect_args={"check_same_thread": False}
    )
else:
    # For PostgreSQL and other databases (including Supabase connection pooler)
    # Note: For Supabase connection pooler (port 6543), pool_size should be set appropriately
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,  # Connection pool size for pooler
        max_overflow=10,  # Maximum overflow connections
        echo=False  # Set to True to see SQL queries in logs
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


