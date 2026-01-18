"""
RAG Service - Excel Format
Stores and retrieves confirmed AI suggestions
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path
import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RAGService:
    """RAG Storage using Excel format"""
    
    def __init__(self, excel_file: str = "rag_suggestions.xlsx"):
        self.excel_file = Path(excel_file)
        self._ensure_file_exists()
    
    def _ensure_file_exists(self):
        """Create Excel file with headers if it doesn't exist"""
        if not self.excel_file.exists():
            df = pd.DataFrame(columns=[
                "timestamp",
                "error_message",
                "suggestion",
                "build_type",
                "confirmed",
                "model_used",
                "prompt_sent",
                "raw_response",
                "source"  # "rag" or "ai"
            ])
            df.to_excel(self.excel_file, index=False)
            logger.info(f"Created RAG storage file: {self.excel_file}")
    
    def search_similar_errors(self, error_message: str, limit: int = 5) -> List[Dict]:
        """
        Search for similar errors in RAG storage
        
        Args:
            error_message: Error message to search for
            limit: Maximum number of results
        
        Returns:
            List of similar error-suggestion pairs
        """
        try:
            if not self.excel_file.exists():
                return []
            
            df = pd.read_excel(self.excel_file)
            
            # Simple keyword matching (can be enhanced with embeddings)
            error_lower = error_message.lower()
            matches = []
            
            for _, row in df.iterrows():
                stored_error = str(row.get("error_message", "")).lower()
                # Check if keywords match
                error_words = set(error_lower.split())
                stored_words = set(stored_error.split())
                
                # Calculate simple similarity
                common_words = error_words.intersection(stored_words)
                if len(common_words) > 0:
                    similarity = len(common_words) / max(len(error_words), len(stored_words))
                    if similarity > 0.3:  # 30% similarity threshold
                        matches.append({
                            "error_message": row.get("error_message", ""),
                            "suggestion": row.get("suggestion", ""),
                            "build_type": row.get("build_type", ""),
                            "similarity": similarity,
                            "timestamp": row.get("timestamp", ""),
                            "source": "rag"
                        })
            
            # Sort by similarity and return top results
            matches.sort(key=lambda x: x["similarity"], reverse=True)
            return matches[:limit]
            
        except Exception as e:
            logger.error(f"Error searching RAG storage: {e}")
            return []
    
    def add_suggestion(self, error_message: str, suggestion: str, 
                      build_type: str = "python", model_used: str = "",
                      prompt_sent: str = "", raw_response: str = "",
                      source: str = "ai") -> bool:
        """
        Add a confirmed suggestion to RAG storage
        
        Args:
            error_message: The error/warning message
            suggestion: The AI-generated suggestion
            build_type: Type of build (frontend/backend/python)
            model_used: Model used for generation
            prompt_sent: Prompt sent to model
            raw_response: Raw response from model
            source: "rag" or "ai"
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Read existing data
            if self.excel_file.exists():
                df = pd.read_excel(self.excel_file)
            else:
                df = pd.DataFrame(columns=[
                    "timestamp",
                    "error_message",
                    "suggestion",
                    "build_type",
                    "confirmed",
                    "model_used",
                    "prompt_sent",
                    "raw_response",
                    "source"
                ])
            
            # Add new row
            new_row = {
                "timestamp": datetime.utcnow().isoformat(),
                "error_message": error_message,
                "suggestion": suggestion,
                "build_type": build_type,
                "confirmed": True,
                "model_used": model_used,
                "prompt_sent": prompt_sent,
                "raw_response": raw_response,
                "source": source
            }
            
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            
            # Save to Excel
            df.to_excel(self.excel_file, index=False)
            
            logger.info(f" Added suggestion to RAG storage: {self.excel_file}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding suggestion to RAG: {e}")
            return False
    
    def get_all_suggestions(self) -> List[Dict]:
        """Get all confirmed suggestions from RAG storage"""
        try:
            if not self.excel_file.exists():
                return []
            
            df = pd.read_excel(self.excel_file)
            return df.to_dict('records')
            
        except Exception as e:
            logger.error(f"Error reading RAG storage: {e}")
            return []


# Global instance
_rag_service_instance = None

def get_rag_service() -> RAGService:
    """Get or create RAG service instance"""
    global _rag_service_instance
    if _rag_service_instance is None:
        _rag_service_instance = RAGService()
    return _rag_service_instance

