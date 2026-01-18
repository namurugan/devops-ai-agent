"""
Middleware to log all requests and responses
"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import time
import sys

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Force flush stdout/stderr to ensure logs appear
        sys.stdout.flush()
        sys.stderr.flush()
        
        print("=" * 70)
        print(f"[MIDDLEWARE] Request: {request.method} {request.url}")
        print(f"[MIDDLEWARE] Headers: {dict(request.headers)}")
        
        try:
            body = await request.body()
            if body:
                print(f"[MIDDLEWARE] Body: {body.decode('utf-8')[:200]}")
        except:
            pass
        
        sys.stdout.flush()
        
        start_time = time.time()
        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            print(f"[MIDDLEWARE] Response: {response.status_code} (took {process_time:.3f}s)")
            sys.stdout.flush()
            return response
        except Exception as e:
            process_time = time.time() - start_time
            print(f"[MIDDLEWARE] ERROR after {process_time:.3f}s: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            sys.stdout.flush()
            raise
