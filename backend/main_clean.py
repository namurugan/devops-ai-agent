"""
Clean Backend API - Task Management System
Connected to Supabase PostgreSQL Database
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError
from typing import List, Optional
import os
from datetime import datetime

from database import SessionLocal, engine, Base
from models import Task

# Initialize FastAPI app
app = FastAPI(
    title="Task Management API",
    description="Task Management System with Supabase",
    version="2.0.0"
)

# CORS Configuration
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

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    try:
        Base.metadata.create_all(bind=engine)
        print("=" * 70)
        print("Backend started successfully!")
        print("Connected to Supabase database")
        print("=" * 70)
    except Exception as e:
        print(f"Warning: Database initialization: {str(e)[:200]}")

# Health check
@app.get("/")
def root():
    return {"message": "Task Management API", "version": "2.0.0"}

@app.get("/api/health")
def health():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

# Get all tasks
@app.get("/api/tasks")
def get_tasks(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Task)
    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)
    tasks = query.offset(skip).limit(limit).all()
    return [
        {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "tags": task.tags
        }
        for task in tasks
    ]

# Get single task
@app.get("/api/tasks/{task_id}")
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "tags": task.tags
    }

# Create task
@app.post("/api/tasks", status_code=201)
def create_task(
    title: str,
    description: Optional[str] = None,
    status: str = "todo",
    priority: str = "medium",
    due_date: Optional[str] = None,
    tags: Optional[str] = None,
    db: Session = Depends(get_db)
):
    try:
        # Normalize status and priority to lowercase
        status = status.lower() if status else "todo"
        priority = priority.lower() if priority else "medium"
        
        # Parse due_date if provided
        due_date_obj = None
        if due_date:
            try:
                due_date_obj = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
            except:
                pass
        
        # Create task object
        task = Task(
            title=title,
            description=description,
            status=status,
            priority=priority,
            due_date=due_date_obj,
            tags=tags
        )
        
        db.add(task)
        db.commit()
        db.refresh(task)
        
        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "tags": task.tags
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create task: {str(e)}")

# Create task (JSON body version - for frontend)
@app.post("/api/tasks/json", status_code=201)
def create_task_json(data: dict, db: Session = Depends(get_db)):
    """Create task from JSON body (for frontend compatibility)"""
    try:
        title = data.get("title", "")
        if not title:
            raise HTTPException(status_code=400, detail="Title is required")
        
        description = data.get("description")
        status = data.get("status", "todo")
        priority = data.get("priority", "medium")
        due_date = data.get("due_date")
        tags = data.get("tags")
        
        # Normalize to lowercase
        status = status.lower() if status else "todo"
        priority = priority.lower() if priority else "medium"
        
        # Parse due_date if provided
        due_date_obj = None
        if due_date:
            try:
                if isinstance(due_date, str):
                    due_date_obj = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
                else:
                    due_date_obj = due_date
            except:
                pass
        
        task = Task(
            title=title,
            description=description,
            status=status,
            priority=priority,
            due_date=due_date_obj,
            tags=tags
        )
        
        db.add(task)
        db.commit()
        db.refresh(task)
        
        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "tags": task.tags
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create task: {str(e)}")

# Update task
@app.put("/api/tasks/{task_id}")
def update_task(task_id: int, data: dict, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    try:
        if "title" in data:
            task.title = data["title"]
        if "description" in data:
            task.description = data.get("description")
        if "status" in data:
            task.status = data["status"].lower() if data["status"] else "todo"
        if "priority" in data:
            task.priority = data["priority"].lower() if data["priority"] else "medium"
        if "due_date" in data:
            due_date = data["due_date"]
            if due_date:
                try:
                    task.due_date = datetime.fromisoformat(due_date.replace('Z', '+00:00')) if isinstance(due_date, str) else due_date
                except:
                    task.due_date = None
            else:
                task.due_date = None
        if "tags" in data:
            task.tags = data.get("tags")
        
        task.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(task)
        
        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "tags": task.tags
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update task: {str(e)}")

# Delete task
@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
