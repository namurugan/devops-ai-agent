from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from models import TaskStatus, TaskPriority


class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    # Accept both enum and string - Pydantic will convert string to enum automatically
    status: TaskStatus | str = TaskStatus.TODO
    priority: TaskPriority | str = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None
    tags: Optional[str] = None


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    tags: Optional[str] = None


class TaskResponse(TaskBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True



