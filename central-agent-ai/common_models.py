"""
Common Pydantic Models for Build and Docker Routes
Shared request/response models used by both build and docker suggestion services
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class SuggestionRequest(BaseModel):
    """Request for getting suggestion - accepts full build response from build-phase or docker-deploy"""
    build_response: Dict[str, Any] = Field(..., description="Full build response from build-phase or docker-deploy")


class ConfirmSuggestionRequest(BaseModel):
    """Request for confirming suggestion - accepts AI suggestion output directly"""
    # Accept the full AI suggestion response as input for RAG
    error_message: str
    suggestion: str
    build_type: Optional[str] = Field(default="python")
    model_used: Optional[str] = Field(default="")
    prompt_sent: Optional[str] = Field(default="")
    raw_response: Optional[str] = Field(default="")
    source: str = Field(default="ai", description="Source: 'rag' or 'ai'")

