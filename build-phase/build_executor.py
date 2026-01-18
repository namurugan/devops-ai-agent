"""
Build Executor - Builds frontend and backend into deployable format
Integrates with Jenkins CI/CD pipeline
"""

import subprocess
import os
import logging
import platform
import re
from typing import Dict, Optional, List
from pathlib import Path
import json
from datetime import datetime
import shutil

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Detect Windows
IS_WINDOWS = platform.system() == "Windows"


class BuildExecutor:
    """Executes builds for frontend and backend projects"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        self.frontend_path = self.project_root / "frontend"
        self.backend_path = self.project_root / "backend"
        self.build_outputs = {}
    
    def build_frontend(self, build_command: str = "npm run build") -> Dict:
        """
        Build frontend project into deployable format
        Returns: {success: bool, output: str, error: str, artifacts: List[str], build_log: str}
        """
        logger.info(" Building Frontend...")
        
        if not self.frontend_path.exists():
            return {
                "success": False,
                "error": f"Frontend directory not found: {self.frontend_path}",
                "build_log": ""
            }
        
        build_log = []
        artifacts = []
        
        try:
            original_dir = os.getcwd()
            os.chdir(self.frontend_path)
            
            # Step 0: Clean previous build artifacts to force fresh build
            logger.info("🧹 Cleaning previous build artifacts...")
            build_log.append("=== Cleaning Previous Build ===")
            dist_dirs = ["dist", "build", "out", ".next", "node_modules/.vite"]
            for dist_dir in dist_dirs:
                dist_path = Path(dist_dir)
                if dist_path.exists():
                    import shutil
                    try:
                        shutil.rmtree(dist_path)
                        build_log.append(f"Removed: {dist_dir}")
                    except Exception as e:
                        build_log.append(f"Could not remove {dist_dir}: {e}")
            
            # Step 0.5: Validate source files for missing imports
            logger.info(" Validating source files...")
            build_log.append("\n=== Validating Source Files ===")
            validation_errors = []
            
            # Check all .jsx and .js files in src directory
            src_path = self.frontend_path / "src"
            if src_path.exists():
                source_files = list(src_path.rglob("*.jsx")) + list(src_path.rglob("*.js"))
                
                for source_file in source_files:
                    try:
                        with open(source_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                            lines = content.split('\n')
                            
                        # Get import lines (usually first 20 lines), excluding commented lines
                        active_import_lines = []
                        for line in lines[:20]:
                            stripped = line.strip()
                            # Skip empty lines and comments
                            if stripped and not stripped.startswith('//') and not stripped.startswith('/*'):
                                active_import_lines.append(line)
                        
                        import_lines = '\n'.join(active_import_lines)
                        
                        # Check for React hooks usage without imports
                        # Check if hook is used in the code (not in comments)
                        code_without_comments = re.sub(r'//.*?$|/\*.*?\*/', '', content, flags=re.MULTILINE | re.DOTALL)
                        
                        if re.search(r'\buseState\b', code_without_comments) and not re.search(r'\buseState\b', import_lines):
                            validation_errors.append(f"{source_file.name}: useState is used but not imported")
                        
                        if re.search(r'\buseEffect\b', code_without_comments) and not re.search(r'\buseEffect\b', import_lines):
                            validation_errors.append(f"{source_file.name}: useEffect is used but not imported")
                        
                        if re.search(r'\buseContext\b', code_without_comments) and not re.search(r'\buseContext\b', import_lines):
                            validation_errors.append(f"{source_file.name}: useContext is used but not imported")
                        
                        if re.search(r'\buseReducer\b', code_without_comments) and not re.search(r'\buseReducer\b', import_lines):
                            validation_errors.append(f"{source_file.name}: useReducer is used but not imported")
                        
                        # Check for component usage without imports
                        # Look for JSX tags that match component names (in code without comments)
                        # Find all JSX component tags (e.g., <TaskList, <TaskForm)
                        jsx_tags = re.findall(r'<([A-Z][a-zA-Z0-9]*)\b', code_without_comments)
                        
                        # Check each tag against imports
                        for tag in set(jsx_tags):  # Remove duplicates
                            # Skip HTML tags
                            html_tags = ['div', 'span', 'button', 'input', 'form', 'select', 'option', 
                                       'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'a', 'img', 'ul', 'li',
                                       'table', 'tr', 'td', 'th', 'thead', 'tbody', 'section', 'article',
                                       'header', 'footer', 'nav', 'main', 'aside', 'label', 'textarea']
                            
                            if tag.lower() not in html_tags:
                                # Check if this component is imported
                                import_pattern = re.compile(rf'import\s+.*\b{tag}\b', re.IGNORECASE)
                                if not import_pattern.search(import_lines):
                                    # Check if it's defined in the same file
                                    component_def_pattern = re.compile(rf'(function|const|class)\s+{tag}\b', re.IGNORECASE)
                                    if not component_def_pattern.search(content):
                                        validation_errors.append(f"{source_file.name}: Component '{tag}' is used but not imported or defined")
                        
                        # Check for React import if JSX is used
                        if '<' in content and '>' in content and 'React' not in import_lines and 'react' not in import_lines.lower():
                            # React 17+ doesn't require React import, but check if it's actually needed
                            # Only flag if there are explicit React.* calls
                            if re.search(r'\bReact\.', content):
                                validation_errors.append(f"{source_file.name}: React is used but not imported")
                    
                    except Exception as e:
                        logger.warning(f"Could not validate {source_file}: {e}")
                        build_log.append(f"Warning: Could not validate {source_file.name}: {e}")
            
            if validation_errors:
                error_message = "Source validation failed:\n" + "\n".join(f"  - {err}" for err in validation_errors)
                build_log.append(error_message)
                logger.error(f" Source validation failed: {len(validation_errors)} errors found")
                os.chdir(original_dir)
                return {
                    "success": False,
                    "error": error_message,
                    "build_log": "\n".join(build_log),
                    "stage": "source_validation_failed",
                    "validation_errors": validation_errors
                }
            else:
                build_log.append(" Source validation passed")
                logger.info(" Source validation passed")
            
            # Step 1: Install dependencies
            logger.info(" Installing frontend dependencies...")
            build_log.append("\n=== Installing Dependencies ===")
            install_result = subprocess.run(
                "npm install" if IS_WINDOWS else ["npm", "install"],
                capture_output=True,
                text=True,
                timeout=600,
                shell=IS_WINDOWS
            )
            build_log.append(install_result.stdout)
            if install_result.stderr:
                build_log.append(install_result.stderr)
            
            if install_result.returncode != 0:
                os.chdir(original_dir)
                return {
                    "success": False,
                    "error": install_result.stderr or install_result.stdout,
                    "build_log": "\n".join(build_log),
                    "stage": "dependency_installation"
                }
            
            # Step 2: Build project (force clean build)
            logger.info(f" Running: {build_command}")
            build_log.append(f"\n=== Building Project: {build_command} ===")
            
            # For Vite, add --force flag to ensure clean build
            if "vite" in build_command.lower() and "--force" not in build_command:
                build_command_with_force = build_command + " --force"
            else:
                build_command_with_force = build_command
            
            build_result = subprocess.run(
                build_command_with_force if IS_WINDOWS else build_command_with_force.split(),
                capture_output=True,
                text=True,
                timeout=600,
                shell=IS_WINDOWS
            )
            
            # Capture both stdout and stderr
            full_output = build_result.stdout
            if build_result.stderr:
                full_output += "\n" + build_result.stderr
            
            build_log.append(full_output)
            
            os.chdir(original_dir)
            
            # Check for errors in output even if returncode is 0
            # (Some build tools might return 0 but still have errors)
            error_indicators = [
                "error",
                "failed",
                "cannot find",
                "is not defined",
                "module not found",
                "cannot resolve",
                "unresolved import",
                "syntax error",
                "unexpected token",
                "missing",
                "not found"
            ]
            
            # More specific error detection for Vite/React builds
            vite_error_patterns = [
                "error during build",
                "build failed",
                "failed to resolve",
                "cannot find module",
                "is not defined",
                "unresolved import",
                "unexpected token",
                "syntaxerror",
                "referenceerror",
                "typeerror"
            ]
            
            output_lower = full_output.lower()
            
            # Also check if build artifacts were actually created
            artifacts_created = False
            dist_dirs = ["dist", "build", "out", ".next"]
            for dist_dir in dist_dirs:
                dist_path = self.frontend_path / dist_dir
                if dist_path.exists() and any(dist_path.iterdir()):
                    artifacts_created = True
                    break
            
            has_errors = (
                build_result.returncode != 0 or
                any(indicator in output_lower for indicator in error_indicators) or
                any(pattern in output_lower for pattern in vite_error_patterns) or
                (build_result.returncode == 0 and not artifacts_created and len(output_lower) > 100)  # If no artifacts and output exists, likely failed
            )
            
            if has_errors:
                error_message = full_output if build_result.returncode != 0 else f"Build completed but contains errors:\n{full_output}"
                logger.warning(f" Frontend build failed or contains errors")
                logger.warning(f"Return code: {build_result.returncode}, Artifacts created: {artifacts_created}")
                logger.warning(f"Output preview: {full_output[:500]}")
                return {
                    "success": False,
                    "error": error_message,
                    "build_log": "\n".join(build_log),
                    "stage": "build_failed"
                }
            
            # Build succeeded - find artifacts
            dist_dirs = ["dist", "build", "out", ".next"]
            for dist_dir in dist_dirs:
                dist_path = self.frontend_path / dist_dir
                if dist_path.exists():
                    artifacts.append(str(dist_path))
            
            logger.info(" Frontend build successful!")
            return {
                "success": True,
                "output": build_result.stdout,
                "error": None,
                "artifacts": artifacts,
                "build_log": "\n".join(build_log),
                "stage": "build_complete"
            }
                
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Build timeout after 10 minutes",
                "build_log": "\n".join(build_log),
                "stage": "timeout"
            }
        except Exception as e:
            logger.error(f"Frontend build error: {e}")
            return {
                "success": False,
                "error": str(e),
                "build_log": "\n".join(build_log),
                "stage": "exception"
            }
    
    def build_backend(self, build_type: str = "python") -> Dict:
        """
        Build backend project into deployable format
        Returns: {success: bool, output: str, error: str, artifacts: List[str], build_log: str}
        """
        logger.info(" Building Backend...")
        
        if not self.backend_path.exists():
            return {
                "success": False,
                "error": f"Backend directory not found: {self.backend_path}",
                "build_log": ""
            }
        
        build_log = []
        artifacts = []
        
        try:
            original_dir = os.getcwd()
            os.chdir(self.backend_path)
            
            if build_type == "python":
                # Step 1: Install dependencies
                logger.info(" Installing Python dependencies...")
                build_log.append("=== Installing Python Dependencies ===")
                
                if (self.backend_path / "requirements.txt").exists():
                    install_result = subprocess.run(
                        ["pip", "install", "-r", "requirements.txt"],
                        capture_output=True,
                        text=True,
                        timeout=600
                    )
                    build_log.append(install_result.stdout)
                    if install_result.stderr:
                        build_log.append(install_result.stderr)
                    
                    if install_result.returncode != 0:
                        os.chdir(original_dir)
                        return {
                            "success": False,
                            "error": install_result.stderr or install_result.stdout,
                            "build_log": "\n".join(build_log),
                            "stage": "dependency_installation"
                        }
                
                # Step 1.5: Validate Python source files (syntax and imports)
                logger.info(" Validating Python source files...")
                build_log.append("\n=== Validating Python Source Files ===")
                validation_errors = []
                
                # Check all .py files in backend directory
                python_files = list(self.backend_path.rglob("*.py"))
                
                for py_file in python_files:
                    try:
                        # Skip __pycache__ and virtualenv directories
                        if '__pycache__' in str(py_file) or 'venv' in str(py_file) or '.venv' in str(py_file):
                            continue
                        
                        # Step 1: Check Python syntax
                        import ast
                        import py_compile
                        
                        with open(py_file, 'r', encoding='utf-8') as f:
                            source_code = f.read()
                        
                        # Try to parse AST to check syntax
                        try:
                            ast.parse(source_code, filename=str(py_file))
                        except SyntaxError as e:
                            validation_errors.append(f"{py_file.name}: SyntaxError - {e.msg} at line {e.lineno}")
                            continue
                        
                        # Step 2: Try to compile (catches some syntax issues py_compile can catch)
                        try:
                            py_compile.compile(str(py_file), doraise=True)
                        except py_compile.PyCompileError as e:
                            # py_compile mostly catches syntax, but log it anyway
                            error_msg = str(e)
                            if "SyntaxError" in error_msg:
                                # Already caught by AST parse, but keep for completeness
                                pass
                            else:
                                logger.debug(f"py_compile warning for {py_file.name}: {error_msg}")
                    
                    except Exception as e:
                        logger.warning(f"Could not validate {py_file}: {e}")
                        build_log.append(f"Warning: Could not validate {py_file.name}: {e}")
                
                # Step 3: Try to actually import main.py to catch ALL import errors in the dependency chain
                main_py = self.backend_path / "main.py"
                if main_py.exists():
                    try:
                        logger.info(" Testing import of main.py to catch import errors...")
                        # Try to import main.py - this will catch all import errors in the chain
                        import_result = subprocess.run(
                            ["python", "-c", f"import sys; sys.path.insert(0, '{self.backend_path}'); import main"],
                            capture_output=True,
                            text=True,
                            timeout=15,
                            cwd=str(self.backend_path)
                        )
                        
                        if import_result.returncode != 0:
                            error_output = import_result.stderr or import_result.stdout
                            
                            # Parse common Python errors
                            if "ModuleNotFoundError" in error_output:
                                import re
                                # Extract the module name
                                module_match = re.search(r"ModuleNotFoundError: No module named ['\"]([\w.]+)['\"]", error_output)
                                if module_match:
                                    module_name = module_match.group(1)
                                    validation_errors.append(f"main.py: ModuleNotFoundError - No module named '{module_name}'")
                                else:
                                    # Extract line number and file if available
                                    line_match = re.search(r'File "([^"]+)", line (\d+)', error_output)
                                    if line_match:
                                        file_name = Path(line_match.group(1)).name
                                        line_num = line_match.group(2)
                                        validation_errors.append(f"{file_name} (line {line_num}): ModuleNotFoundError - {error_output.split('ModuleNotFoundError:')[-1].strip().split('\\n')[0]}")
                                    else:
                                        validation_errors.append(f"main.py: ModuleNotFoundError - {error_output.split('ModuleNotFoundError:')[-1].strip().split(chr(10))[0]}")
                            
                            elif "ImportError" in error_output:
                                import re
                                line_match = re.search(r'File "([^"]+)", line (\d+)', error_output)
                                if line_match:
                                    file_name = Path(line_match.group(1)).name
                                    line_num = line_match.group(2)
                                    validation_errors.append(f"{file_name} (line {line_num}): ImportError - {error_output.split('ImportError:')[-1].strip().split(chr(10))[0]}")
                                else:
                                    validation_errors.append(f"main.py: ImportError - {error_output.split('ImportError:')[-1].strip().split(chr(10))[0]}")
                            
                            elif "SyntaxError" in error_output:
                                import re
                                line_match = re.search(r'File "([^"]+)", line (\d+)', error_output)
                                if line_match:
                                    file_name = Path(line_match.group(1)).name
                                    line_num = line_match.group(2)
                                    validation_errors.append(f"{file_name} (line {line_num}): SyntaxError - {error_output.split('SyntaxError:')[-1].strip().split(chr(10))[0]}")
                                else:
                                    validation_errors.append(f"main.py: SyntaxError - {error_output.split('SyntaxError:')[-1].strip().split(chr(10))[0]}")
                            
                            elif "IndentationError" in error_output:
                                import re
                                line_match = re.search(r'File "([^"]+)", line (\d+)', error_output)
                                if line_match:
                                    file_name = Path(line_match.group(1)).name
                                    line_num = line_match.group(2)
                                    validation_errors.append(f"{file_name} (line {line_num}): IndentationError - {error_output.split('IndentationError:')[-1].strip().split(chr(10))[0]}")
                            
                            else:
                                # Generic error - include first meaningful line
                                error_lines = [line.strip() for line in error_output.split('\n') if line.strip() and not line.strip().startswith('Traceback')]
                                if error_lines:
                                    validation_errors.append(f"main.py: {error_lines[0]}")
                                else:
                                    validation_errors.append(f"main.py: Import/execution failed - {error_output[:200]}")
                    
                    except subprocess.TimeoutExpired:
                        validation_errors.append("main.py: Import timeout (possible circular import, infinite loop, or blocking operation)")
                    except Exception as import_error:
                        logger.warning(f"Could not test import of main.py: {import_error}")
                        # Don't fail build if we can't test import, but log it
                    
                    except Exception as e:
                        logger.warning(f"Could not validate {py_file}: {e}")
                        build_log.append(f"Warning: Could not validate {py_file.name}: {e}")
                
                if validation_errors:
                    error_message = "Python source validation failed:\n" + "\n".join(f"  - {err}" for err in validation_errors)
                    build_log.append(error_message)
                    logger.error(f" Python source validation failed: {len(validation_errors)} errors found")
                    os.chdir(original_dir)
                    return {
                        "success": False,
                        "error": error_message,
                        "build_log": "\n".join(build_log),
                        "stage": "source_validation_failed",
                        "validation_errors": validation_errors
                    }
                else:
                    build_log.append(" Python source validation passed")
                    logger.info(" Python source validation passed")
                
                # Step 2: Build Python package (if needed)
                if (self.backend_path / "setup.py").exists():
                    logger.info(" Building Python package...")
                    build_log.append("\n=== Building Python Package ===")
                    build_result = subprocess.run(
                        ["python", "setup.py", "build"],
                        capture_output=True,
                        text=True,
                        timeout=300
                    )
                    build_log.append(build_result.stdout)
                    if build_result.stderr:
                        build_log.append(build_result.stderr)
                    
                    if build_result.returncode == 0:
                        # Find build artifacts
                        build_dir = self.backend_path / "build"
                        dist_dir = self.backend_path / "dist"
                        if build_dir.exists():
                            artifacts.append(str(build_dir))
                        if dist_dir.exists():
                            artifacts.append(str(dist_dir))
                
                # Step 3: Create deployable package
                logger.info(" Creating deployable package...")
                build_log.append("\n=== Creating Deployable Package ===")
                
                # Create deployment directory
                deploy_dir = self.backend_path / "deploy"
                deploy_dir.mkdir(exist_ok=True)
                
                # Copy necessary files
                import shutil
                files_to_copy = ["main.py", "requirements.txt", "*.py"]
                for pattern in files_to_copy:
                    for file_path in self.backend_path.glob(pattern):
                        if file_path.is_file():
                            shutil.copy2(file_path, deploy_dir)
                
                artifacts.append(str(deploy_dir))
                
                os.chdir(original_dir)
                logger.info(" Backend build successful!")
                return {
                    "success": True,
                    "output": "Backend built successfully",
                    "error": None,
                    "artifacts": artifacts,
                    "build_log": "\n".join(build_log),
                    "stage": "build_complete"
                }
            
            elif build_type == "docker":
                return self.build_docker()
                
        except Exception as e:
            logger.error(f"Backend build error: {e}")
            return {
                "success": False,
                "error": str(e),
                "build_log": "\n".join(build_log),
                "stage": "exception"
            }
    
    def build_docker(self, image_name: str = None) -> Dict:
        """Build Docker image for deployment"""
        logger.info(" Building Docker image...")
        
        build_log = []
        
        try:
            original_dir = os.getcwd()
            
            # Build frontend Docker image
            if self.frontend_path.exists() and (self.frontend_path / "Dockerfile").exists():
                os.chdir(self.frontend_path)
                frontend_image = image_name or "frontend-app:latest"
                build_log.append("=== Building Frontend Docker Image ===")
                
                result = subprocess.run(
                    ["docker", "build", "-t", frontend_image, "."],
                    capture_output=True,
                    text=True,
                    timeout=1800
                )
                build_log.append(result.stdout)
                if result.stderr:
                    build_log.append(result.stderr)
                
                if result.returncode != 0:
                    os.chdir(original_dir)
                    return {
                        "success": False,
                        "error": result.stderr or result.stdout,
                        "build_log": "\n".join(build_log),
                        "stage": "docker_build_failed"
                    }
            
            # Build backend Docker image
            if self.backend_path.exists() and (self.backend_path / "Dockerfile").exists():
                os.chdir(self.backend_path)
                backend_image = image_name or "backend-app:latest"
                build_log.append("\n=== Building Backend Docker Image ===")
                
                result = subprocess.run(
                    ["docker", "build", "-t", backend_image, "."],
                    capture_output=True,
                    text=True,
                    timeout=1800
                )
                build_log.append(result.stdout)
                if result.stderr:
                    build_log.append(result.stderr)
                
                if result.returncode != 0:
                    os.chdir(original_dir)
                    return {
                        "success": False,
                        "error": result.stderr or result.stdout,
                        "build_log": "\n".join(build_log),
                        "stage": "docker_build_failed"
                    }
            
            os.chdir(original_dir)
            logger.info(" Docker build successful!")
            return {
                "success": True,
                "output": "Docker images built successfully",
                "error": None,
                "artifacts": [frontend_image, backend_image] if 'frontend_image' in locals() and 'backend_image' in locals() else [],
                "build_log": "\n".join(build_log),
                "stage": "docker_build_complete"
            }
            
        except Exception as e:
            logger.error(f"Docker build error: {e}")
            return {
                "success": False,
                "error": str(e),
                "build_log": "\n".join(build_log),
                "stage": "exception"
            }
    
    def build_all(self) -> Dict:
        """Build both frontend and backend"""
        logger.info(" Building Full Stack Application...")
        
        results = {
            "frontend": None,
            "backend": None,
            "overall_success": False
        }
        
        # Build frontend
        results["frontend"] = self.build_frontend()
        
        # Build backend
        results["backend"] = self.build_backend()
        
        # Overall success
        results["overall_success"] = (
            results["frontend"].get("success", False) and
            results["backend"].get("success", False)
        )
        
        return results

