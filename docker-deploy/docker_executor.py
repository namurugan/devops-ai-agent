"""
Docker Executor - Executes Docker deployment commands
Captures output and errors for AI analysis
"""

import subprocess
import os
import logging
import platform
import re
import threading
import time
from typing import Dict, Optional, List
from pathlib import Path
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Detect Windows
IS_WINDOWS = platform.system() == "Windows"


class DockerExecutor:
    """Executes Docker deployment commands"""
    
    def __init__(self, project_root: str = "."):
        # Get the directory where this file is located (docker-deploy/)
        docker_deploy_dir = Path(__file__).parent.resolve()
        self._docker_deploy_dir = docker_deploy_dir  # Store for later use
        
        # docker-compose.yml is in docker-deploy/ directory
        # Always resolve relative to docker-deploy/ directory, not current working directory
        if project_root == "." or project_root == ".." or project_root.startswith(".."):
            # Use docker-deploy/ as project root
            self.project_root = docker_deploy_dir.resolve()
        else:
            # If absolute path provided, use it
            self.project_root = Path(project_root).resolve()
        
        # docker-compose.yml is in docker-deploy/ directory
        self.docker_compose_file = self.project_root / "docker-compose.yml"
        
        # Log for debugging
        logger.info(f"=== DockerExecutor Path Resolution ===")
        logger.info(f"Current working directory: {os.getcwd()}")
        logger.info(f"Docker deploy directory (__file__ parent): {docker_deploy_dir}")
        logger.info(f"Resolved project_root: {self.project_root}")
        logger.info(f"docker-compose.yml path: {self.docker_compose_file}")
        logger.info(f"docker-compose.yml exists: {self.docker_compose_file.exists()}")
        
        # If file doesn't exist, try alternative locations
        if not self.docker_compose_file.exists():
            # Try multiple locations
            possible_locations = [
                (Path(os.getcwd()) / "docker-compose.yml", "current working directory"),
                (docker_deploy_dir / "docker-compose.yml", "docker-deploy directory"),
                (docker_deploy_dir.parent / "docker-compose.yml", "parent of docker-deploy"),
            ]
            
            logger.warning(f"docker-compose.yml not found at {self.docker_compose_file}")
            for location, desc in possible_locations:
                abs_location = location.resolve()
                exists = abs_location.exists()
                logger.warning(f"Trying {desc}: {abs_location} (exists: {exists})")
                
                if exists:
                    self.project_root = abs_location.parent
                    self.docker_compose_file = abs_location
                    logger.info(f"Found docker-compose.yml at: {abs_location}")
                    break
    
    def check_docker_available(self) -> bool:
        """Check if Docker is available"""
        try:
            result = subprocess.run(
                ["docker", "--version"] if not IS_WINDOWS else "docker --version",
                capture_output=True,
                text=True,
                timeout=10,
                shell=IS_WINDOWS
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Docker check failed: {e}")
            return False
    
    def check_docker_compose_file(self) -> bool:
        """Check if docker-compose.yml exists"""
        return self.docker_compose_file.exists()
    
    def deploy(self, rebuild: bool = True, detach: bool = True) -> Dict:
        """
        Deploy using docker compose
        Returns: {success: bool, output: str, error: str, errors: List, warnings: List, build_log: str}
        """
        logger.info(" Starting Docker deployment...")
        
        # Get current directory at the start to avoid scoping issues
        current_dir = os.getcwd()
        
        # Check prerequisites
        if not self.check_docker_available():
            return {
                "success": False,
                "error": "Docker is not available. Please ensure Docker Desktop is running.",
                "build_log": "Docker not found. Is Docker Desktop running?",
                "errors": [{"message": "Docker is not available", "type": "docker_not_found"}],
                "warnings": []
            }
        
        if not self.check_docker_compose_file():
            # Try to find docker-compose.yml in common locations
            possible_locations = [
                Path(current_dir) / "docker-compose.yml",  # Current working directory
                self._docker_deploy_dir / "docker-compose.yml",  # docker-deploy directory
                self._docker_deploy_dir.parent / "docker-compose.yml",  # Parent of docker-deploy
                Path(".") / "docker-compose.yml",  # Relative current
                Path("..") / "docker-compose.yml",  # Parent relative
            ]
            
            found_location = None
            for location in possible_locations:
                abs_location = location.resolve()
                if abs_location.exists():
                    found_location = abs_location
                    logger.info(f"Found docker-compose.yml at: {abs_location}")
                    self.project_root = abs_location.parent
                    self.docker_compose_file = abs_location
                    break
            
            if not found_location:
                error_msg = f"docker-compose.yml not found. Searched:\n"
                for loc in possible_locations:
                    abs_loc = loc.resolve()
                    error_msg += f"  - {abs_loc} (exists: {abs_loc.exists()})\n"
                error_msg += f"  - {self.docker_compose_file} (exists: {self.docker_compose_file.exists()})"
                
                return {
                    "success": False,
                    "error": error_msg,
                    "build_log": error_msg,
                    "errors": [{"message": "docker-compose.yml not found in any expected location", "type": "file_not_found"}],
                    "warnings": []
                }
        
        build_log = []
        errors = []
        warnings = []
        
        try:
            # Use module-level os import
            original_dir = os.getcwd()
            os.chdir(self.project_root)
            
            # Build command
            base_command = "docker compose" if not IS_WINDOWS else "docker compose"
            command_parts = [base_command, "up"]
            
            if rebuild:
                command_parts.append("--build")
            
            if detach:
                command_parts.append("-d")
            
            command = " ".join(command_parts) if IS_WINDOWS else command_parts
            
            logger.info(f"Executing: {command}")
            print("\n" + "=" * 80)
            print(" DOCKER DEPLOYMENT STARTED")
            print("=" * 80)
            print(f"Command: {command}")
            print(f"Working Directory: {self.project_root}")
            print(f"Timestamp: {datetime.utcnow().isoformat()}")
            print("=" * 80 + "\n")
            
            build_log.append(f"=== Docker Deployment Started ===")
            build_log.append(f"Command: {command}")
            build_log.append(f"Working Directory: {self.project_root}")
            build_log.append(f"Timestamp: {datetime.utcnow().isoformat()}")
            
            # Execute docker compose command with real-time output streaming
            full_output = ""
            full_stderr = ""
            
            # Use Popen to stream output in real-time
            process = subprocess.Popen(
                command if IS_WINDOWS else command_parts,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,  # Merge stderr into stdout
                text=True,
                bufsize=1,  # Line buffered
                shell=IS_WINDOWS,
                universal_newlines=True
            )
            
            # Stream output in real-time
            print(" Docker Compose Output (streaming):\n")
            for line in process.stdout:
                # Print to terminal in real-time
                print(line, end='', flush=True)
                # Also capture for parsing
                full_output += line
                build_log.append(line.rstrip())
            
            # Wait for process to complete with timeout
            def kill_process():
                time.sleep(1800)  # 30 minutes
                if process.poll() is None:  # Process still running
                    print("\nTIMEOUT: Deployment exceeded 30 minutes, terminating...")
                    process.kill()
            
            # Start timeout thread
            timeout_thread = threading.Thread(target=kill_process, daemon=True)
            timeout_thread.start()
            
            # Wait for process to complete
            returncode = process.wait()
            
            # Create result-like object for compatibility
            class Result:
                def __init__(self, returncode, stdout, stderr):
                    self.returncode = returncode
                    self.stdout = stdout
                    self.stderr = stderr
            
            result = Result(returncode, full_output, full_stderr)
            
            os.chdir(original_dir)
            
            # Parse output for errors and warnings
            output_lower = full_output.lower()
            log_lines = full_output.split("\n")
            
            # Docker error patterns - only actual errors, not warnings
            # Exclude lines that contain "level=warning" or start with "WARNING"
            error_patterns = [
                r"failed\s+to\s+solve",  # Docker build errors
                r"failed\s+to\s+compute",  # Docker cache errors
                r"failed\s+to\s+calculate",  # Docker checksum errors
                r"error\s+\[",  # Docker build stage errors like "ERROR [frontend builder 3/6]"
                r"=>\s+error\s+\[",  # Docker build error markers
                r"error\s+response\s+from\s+daemon",
                r"cannot\s+.*connect",
                r"port\s+is\s+already\s+allocated",
                r"bind\s+for\s+.*failed",
                r"failed\s+to\s+build",
                r"failed\s+to\s+start",
                r"service\s+.*failed",
                r"connection\s+refused",
                r"unauthorized",
                r"permission\s+denied",
                r"not\s+found",  # File not found errors (but exclude warnings)
                r"no\s+such\s+file\s+or\s+directory"
            ]
            
            warning_patterns = [
                r"level=warning",  # Docker warning logs
                r"^\s*warning\s*:",  # Warning markers
                r"deprecated",
                r"unused",
                r"notice"
            ]
            
            # Extract errors (ignore warnings)
            for i, line in enumerate(log_lines):
                line_lower = line.lower().strip()
                if not line_lower:
                    continue
                
                # Skip if this is a warning line
                is_warning = any(re.search(pattern, line_lower) for pattern in warning_patterns)
                if is_warning:
                    # Only add to warnings if it's not also an error
                    if not any(re.search(pattern, line_lower) for pattern in [
                        r"failed", r"error", r"cannot", r"not\s+found"
                    ]):
                        warnings.append({
                            "message": line.strip(),
                            "line_number": i + 1
                        })
                    continue  # Skip warnings, don't treat as errors
                
                # Check for actual errors (not warnings)
                for pattern in error_patterns:
                    if re.search(pattern, line_lower):
                        # Double-check it's not a warning
                        if "level=warning" not in line_lower and "warning:" not in line_lower:
                            errors.append({
                                "message": line.strip(),
                                "line_number": i + 1,
                                "type": self._classify_error(line)
                            })
                            break
            
            # Determine success - only check for actual errors, ignore warnings
            # Filter out warning indicators from error detection
            error_indicators = [
                "error [",  # Docker build errors
                "=> error [",  # Docker error markers
                "failed to solve",
                "failed to compute",
                "failed to calculate",
                "error response from daemon",
                "cannot connect",
                "connection refused"
            ]
            
            # Check if output contains actual errors (not warnings)
            has_actual_errors = any(
                indicator in output_lower and "level=warning" not in output_lower
                for indicator in error_indicators
            )
            
            has_errors = (
                result.returncode != 0 or
                len(errors) > 0 or
                has_actual_errors
            )
            
            if has_errors:
                error_message = full_output if result.returncode != 0 else "\n".join([e["message"] for e in errors[:5]])
                
                # Display errors in terminal before returning
                print("\n" + "=" * 80)
                print("DOCKER DEPLOYMENT FAILED OR CONTAINS ERRORS")
                print("=" * 80)
                print(f"\nReturn Code: {result.returncode}")
                print(f"\nErrors Found: {len(errors)}")
                
                if errors:
                    print("\nError Details:")
                    for i, err in enumerate(errors[:10], 1):  # Show top 10 errors
                        print(f"  {i}. [{err.get('type', 'unknown')}] {err.get('message', '')[:200]}")
                
                if warnings:
                    print(f"\nWarnings Found: {len(warnings)}")
                    for i, warn in enumerate(warnings[:5], 1):  # Show top 5 warnings
                        print(f"  {i}. {warn.get('message', '')[:200]}")
                
                print("\n" + "=" * 80)
                print("🤖 Calling AI for suggestions...")
                print("=" * 80 + "\n")
                
                logger.warning(f"Docker deployment failed or contains errors")
                return {
                    "success": False,
                    "error": error_message,
                    "build_log": "\n".join(build_log),
                    "errors": errors[:20],  # Limit to top 20
                    "warnings": warnings[:10],  # Limit to top 10
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Display success message
            print("\n" + "=" * 80)
            print("DOCKER DEPLOYMENT SUCCESSFUL!")
            print("=" * 80)
            if warnings:
                print(f"  Warnings: {len(warnings)} (non-critical)")
            print("=" * 80 + "\n")
            
            logger.info("Docker deployment successful!")
            return {
                "success": True,
                "output": full_output,
                "error": None,
                "build_log": "\n".join(build_log),
                "errors": [],
                "warnings": warnings[:10],
                "timestamp": datetime.utcnow().isoformat(),
                "message": "Docker containers deployed successfully"
            }
                
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Docker deployment timeout after 30 minutes",
                "build_log": "\n".join(build_log),
                "errors": [{"message": "Deployment timeout after 30 minutes", "type": "timeout"}],
                "warnings": [],
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Docker deployment error: {e}")
            return {
                "success": False,
                "error": str(e),
                "build_log": "\n".join(build_log),
                "errors": [{"message": str(e), "type": "exception"}],
                "warnings": [],
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def _classify_error(self, error_line: str) -> str:
        """Classify error type from error message"""
        error_lower = error_line.lower()
        
        # Docker build errors
        if "failed to solve" in error_lower or "failed to compute" in error_lower:
            return "build_error"
        elif "failed to calculate" in error_lower or "checksum" in error_lower:
            return "build_error"
        elif "not found" in error_lower and "level=warning" not in error_lower:
            return "file_not_found"
        elif "port" in error_lower and "allocated" in error_lower:
            return "port_conflict"
        elif "file not found" in error_lower or "no such file" in error_lower:
            return "file_not_found"
        elif "cannot connect" in error_lower or "connection refused" in error_lower:
            return "connection_error"
        elif "permission denied" in error_lower or "unauthorized" in error_lower:
            return "permission_error"
        elif "failed to build" in error_lower:
            return "build_error"
        elif "timeout" in error_lower:
            return "timeout"
        else:
            return "unknown_error"

