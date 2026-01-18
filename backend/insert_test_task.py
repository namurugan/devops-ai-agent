"""
Insert a test task with title "naveen" into Supabase database
This task will NOT be deleted so you can verify it in Supabase
"""
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from datetime import datetime

# Use the same connection string as the app
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres.hpbjvghtvnjqfzrgjwrt:Naveenkumar1698%21@aws-1-ap-south-1.pooler.supabase.com:6543/postgres"
)

print("=" * 70)
print("Inserting Test Task to Supabase")
print("=" * 70)
print(f"Connection: {DATABASE_URL.split('@')[0]}@[HIDDEN]")
print()

try:
    # Create engine
    print("Step 1: Creating database engine...")
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    print("[OK] Engine created")
    
    # Test connection
    print("\nStep 2: Testing connection...")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT version()"))
        version = result.fetchone()[0]
        print(f"[OK] Connected to PostgreSQL!")
        print(f"PostgreSQL Version: {version.split(',')[0]}")
    
    # Check if table exists
    print("\nStep 3: Checking if 'tasks' table exists...")
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'tasks'
            )
        """))
        exists = result.scalar()
        if not exists:
            print("[ERROR] Table 'tasks' does not exist!")
            exit(1)
        print(f"[OK] Table 'tasks' exists")
    
    # Insert test task
    print("\nStep 4: Inserting test task with title 'naveen'...")
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Insert using raw SQL
        insert_sql = text("""
            INSERT INTO tasks (title, description, status, priority, created_at, updated_at)
            VALUES (:title, :description, :status, :priority, :created_at, :updated_at)
            RETURNING id
        """)
        
        now = datetime.utcnow()
        result = db.execute(
            insert_sql,
            {
                "title": "naveen",
                "description": "Test task inserted from backend script",
                "status": "todo",
                "priority": "medium",
                "created_at": now,
                "updated_at": now
            }
        )
        db.commit()
        
        task_id = result.scalar()
        print(f"[OK] Test task inserted successfully!")
        print(f"  Task ID: {task_id}")
        print(f"  Title: naveen")
        print(f"  Status: todo")
        print(f"  Priority: medium")
        
        # Verify the insert
        print("\nStep 5: Verifying the inserted task...")
        result = db.execute(text("SELECT id, title, status, priority, created_at FROM tasks WHERE id = :id"), {"id": task_id})
        task = result.fetchone()
        if task:
            print(f"[OK] Task verified in database:")
            print(f"  ID: {task[0]}")
            print(f"  Title: {task[1]}")
            print(f"  Status: {task[2]}")
            print(f"  Priority: {task[3]}")
            print(f"  Created At: {task[4]}")
        else:
            print("[ERROR] Task not found after insert!")
        
        print("\n" + "=" * 70)
        print("[SUCCESS] Task inserted successfully!")
        print("=" * 70)
        print("\nYou can now check Supabase dashboard:")
        print("1. Go to: https://supabase.com/dashboard/project/hpbjvghtvnjqfzrgjwrt")
        print("2. Click on 'Table Editor' in the left sidebar")
        print("3. Select 'tasks' table")
        print("4. You should see a task with title 'naveen'")
        print("\nThis task was NOT deleted - it's still in the database for you to verify!")
        
    except Exception as e:
        print(f"\n[ERROR] during insert: {type(e).__name__}: {e}")
        import traceback
        print("\nFull traceback:")
        traceback.print_exc()
        db.rollback()
        exit(1)
    finally:
        db.close()
    
except Exception as e:
    print(f"\n[ERROR] {type(e).__name__}: {e}")
    import traceback
    print("\nFull traceback:")
    traceback.print_exc()
    exit(1)
