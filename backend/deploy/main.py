from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError
from typing import List, Optional
import uvicorn
import time

from datetime import datetime
from database import SessionLocal, engine, Base
from models import Task, TaskStatus, TaskPriority  # Import Task and enums
from schemas import TaskCreate, TaskUpdate, TaskResponse

def init_db():
    """Initialize database tables with retry logic"""
    max_retries = 3
    retry_delay = 2  # seconds
    
    for attempt in range(max_retries):
        try:
            Base.metadata.create_all(bind=engine)
            print("Database tables created successfully!")
            return True
        except OperationalError as e:
            if attempt < max_retries - 1:
                print(f"Database connection failed (attempt {attempt + 1}/{max_retries}): {str(e)[:100]}")
                print(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                print(f"Failed to connect to database after {max_retries} attempts")
                print(f"Error: {str(e)[:200]}")
                print("App will start but database operations may fail until connection is available")
                return False
        except Exception as e:
            print(f"Unexpected error initializing database: {str(e)[:200]}")
            return False
    
    return False

app = FastAPI(
    title="Task Management API",
    description="A full-stack task management system with agentic AI integration",
    version="1.0.0"
)

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup (non-blocking)"""
    print("Starting up application...")
    init_db()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://frontend:80",
        "http://task-manager-frontend:80",
    ],
    allow_origin_regex=r"https?://.*\.onrender\.com",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
async def root():
    return {
        "message": "Task Management API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/api/tasks", response_model=List[TaskResponse])
def get_tasks(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all tasks with optional filtering"""
    query = db.query(Task)
    
    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)
    
    tasks = query.offset(skip).limit(limit).all()
    return tasks


@app.get("/api/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    """Get a specific task by ID"""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.post("/api/tasks", response_model=TaskResponse, status_code=201)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """Create a new task"""
    try:
        print(f"DEBUG: Creating task with data: {task.model_dump()}")
        
        # Test database connection first
        try:
            from sqlalchemy import text
            db.execute(text("SELECT 1"))
            print("DEBUG: Database connection OK")
        except Exception as conn_e:
            print(f"DEBUG: Database connection test failed: {conn_e}")
            db.rollback()
            raise HTTPException(
                status_code=503,
                detail=f"Database connection failed: {str(conn_e)[:200]}"
            )
        
        # Check if table exists
        try:
            from sqlalchemy import text
            result = db.execute(text("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'tasks')"))
            table_exists = result.scalar()
            print(f"DEBUG: Table 'tasks' exists: {table_exists}")
            if not table_exists:
                print("DEBUG: Table 'tasks' does not exist, creating...")
                Base.metadata.create_all(bind=engine)
                print("DEBUG: Table created")
        except Exception as table_e:
            print(f"DEBUG: Error checking/creating table: {table_e}")
        
        # Create task
        print(f"DEBUG: Creating Task object...")
        # Get raw dict - convert enums to strings explicitly
        task_data = task.model_dump()
        print(f"DEBUG: Task data from model_dump(): {task_data}")
        
        # Convert enum values to lowercase strings explicitly
        # Frontend sends lowercase strings, but Pydantic converts them to enum objects
        # We need to convert enum objects back to lowercase strings for String columns
        if 'status' in task_data:
            status_val = task_data['status']
            if isinstance(status_val, TaskStatus):
                task_data['status'] = status_val.value  # Get lowercase string from enum
            elif hasattr(status_val, 'value'):
                task_data['status'] = status_val.value
            elif isinstance(status_val, str):
                task_data['status'] = status_val.lower()  # Ensure lowercase
            else:
                task_data['status'] = str(status_val).lower()
            print(f"DEBUG: Status converted: '{task_data['status']}' (type: {type(task_data['status']).__name__})")
        
        if 'priority' in task_data:
            priority_val = task_data['priority']
            if isinstance(priority_val, TaskPriority):
                task_data['priority'] = priority_val.value  # Get lowercase string from enum
            elif hasattr(priority_val, 'value'):
                task_data['priority'] = priority_val.value
            elif isinstance(priority_val, str):
                task_data['priority'] = priority_val.lower()  # Ensure lowercase
            else:
                task_data['priority'] = str(priority_val).lower()
            print(f"DEBUG: Priority converted: '{task_data['priority']}' (type: {type(task_data['priority']).__name__})")
        
        print(f"DEBUG: Final task data: {task_data}")
        db_task = Task(**task_data)
        print(f"DEBUG: Task object created: {db_task}")
        db.add(db_task)
        print(f"DEBUG: Task added to session")
        db.commit()
        print(f"DEBUG: Transaction committed")
        db.refresh(db_task)
        print(f"DEBUG: Task refreshed with ID: {db_task.id}")
        return db_task
    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except Exception as e:
        error_type = type(e).__name__
        error_msg = str(e)
        print(f"ERROR creating task: {error_type}: {error_msg}")
        import traceback
        print("Full traceback:")
        traceback.print_exc()
        try:
            db.rollback()
        except:
            pass
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create task: {error_type}: {error_msg[:200]}"
        )


@app.put("/api/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db)):
    """Update an existing task"""
    try:
        db_task = db.query(Task).filter(Task.id == task_id).first()
        if not db_task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        update_data = task_update.model_dump(exclude_unset=True)
        
        # Convert enum values to lowercase strings
        if 'status' in update_data:
            status_val = update_data['status']
            if isinstance(status_val, TaskStatus):
                update_data['status'] = status_val.value
            elif hasattr(status_val, 'value'):
                update_data['status'] = status_val.value
            elif isinstance(status_val, str):
                update_data['status'] = status_val.lower()
        
        if 'priority' in update_data:
            priority_val = update_data['priority']
            if isinstance(priority_val, TaskPriority):
                update_data['priority'] = priority_val.value
            elif hasattr(priority_val, 'value'):
                update_data['priority'] = priority_val.value
            elif isinstance(priority_val, str):
                update_data['priority'] = priority_val.lower()
        
        for field, value in update_data.items():
            setattr(db_task, field, value)
        
        db_task.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(db_task)
        return db_task
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"ERROR updating task: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update task: {str(e)[:200]}"
        )


@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """Delete a task"""
    db_task = db.query(Task).filter(Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    db.delete(db_task)
    db.commit()
    return None


# Docker routes moved to docker-deploy project
# app.include_router(docker_router)

@app.get("/api/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

