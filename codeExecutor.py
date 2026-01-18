"""
Hard-coded Executor for Agentic AI System
Phase 1: TaskForm and TaskList component handling

This module implements rule-based, hard-coded logic to automatically apply code changes
when the user clicks "Suggestion works" in the Agent AI UI.

Scope (Phase 1):
- Handle ONLY TaskForm and TaskList related responses
- Ignore all other components for now

HARDCODED FIXES IMPLEMENTED:
============================

FIX #1: Uncomment Import Statements
------------------------------------
- Uncomments the following import lines if they are commented:
  * import React, { useState, useEffect } from 'react'
  * import TaskList from './components/TaskList'
  * import TaskForm from './components/TaskForm'

FIX #2: Fix Incorrect Import Path
----------------------------------
- Fixes incorrect import path by removing '/services/' from the path
- Replaces: import TaskForm from './components/services/TaskForm'
- With:     import TaskForm from './components/TaskForm'
"""

import re
import os
import subprocess
import time
import platform


def should_execute_taskform_tasklist_changes(llm_response):
    """
    Check if the LLM response matches the hard-coded condition for TaskForm/TaskList changes.
    
    Condition (Phase 1):
    - Response contains keywords: "task form" or "task list" (case-insensitive)
    - OR response mentions the file path: D:\\AgenticAI\\frontend\\src\\App.jsx
    
    Args:
        llm_response (str): The LLM response text to check
        
    Returns:
        bool: True if condition matches, False otherwise
    """
    if not llm_response:
        print("DEBUG: llm_response is empty or None")
        return False
    
    # Convert to lowercase for case-insensitive matching
    response_lower = llm_response.lower()
    
    # Check for keywords - more flexible matching
    has_task_form = "task form" in response_lower or "taskform" in response_lower
    has_task_list = "task list" in response_lower or "tasklist" in response_lower
    has_task = "task" in response_lower  # More general
    has_form = "form" in response_lower
    has_list = "list" in response_lower
    has_component = "component" in response_lower
    
    # Match if form/list appears with task or component
    form_with_context = has_form and (has_task or has_component)
    list_with_context = has_list and (has_task or has_component)
    
    keyword_conditions = [has_task_form, has_task_list, form_with_context, list_with_context]
    
    # Check for file path (case-insensitive) - also check for forward slashes and different formats
    file_path_patterns = [
        r"d:\\agenticai\\frontend\\src\\app\.jsx",
        r"d:/agenticai/frontend/src/app\.jsx",
        r"frontend/src/app\.jsx",
        r"frontend[\\/]src[\\/]app\.jsx",
        r"app\.jsx",
        r"\.jsx",  # If it mentions .jsx and task/form/list, probably related
    ]
    file_path_match = any(re.search(pattern, response_lower) for pattern in file_path_patterns)
    
    # If it mentions .jsx and task/form/list together, consider it a match
    has_jsx = ".jsx" in response_lower
    jsx_with_task_component = has_jsx and (has_task or has_form or has_list)
    
    # Check for incorrect import path pattern in LLM response
    # This will match if LLM mentions the incorrect path (with or without quotes)
    # Also check for various quote styles and patterns
    has_incorrect_path_in_response = (
        "./components/services/taskform" in response_lower or
        "'./components/services/TaskForm'" in response_lower or
        '"./components/services/TaskForm"' in response_lower or
        "components/services/taskform" in response_lower or
        "components/services/TaskForm" in response_lower or
        "/services/TaskForm" in response_lower or
        "/services/taskform" in response_lower or
        "components/services" in response_lower and "taskform" in response_lower or
        ("components/services" in response_lower and "task" in response_lower and "form" in response_lower) or
        # Also match if it's in a code block or import statement
        ("import" in response_lower and "services" in response_lower and "taskform" in response_lower) or
        ("from" in response_lower and "services" in response_lower and "taskform" in response_lower)
    )
    
    # Debug output
    print(f"DEBUG should_execute_taskform_tasklist_changes:")
    print(f"  - has_task_form: {has_task_form}")
    print(f"  - has_task_list: {has_task_list}")
    print(f"  - form_with_context: {form_with_context}")
    print(f"  - list_with_context: {list_with_context}")
    print(f"  - file_path_match: {file_path_match}")
    print(f"  - jsx_with_task_component: {jsx_with_task_component}")
    print(f"  - has_incorrect_path_in_response: {has_incorrect_path_in_response}")
    print(f"  - keyword_conditions match: {any(keyword_conditions)}")
    print(f"  - response_lower[:300]: {response_lower[:300]}")
    
    # Check for curly brace or > mention (triggers hardcode fix #3)
    has_curly_brace = "curly brace" in response_lower
    has_greater_than = ">" in llm_response  # Check original response for > symbol
    
    # Check for NoSuchElementException with Create Tasks typo (triggers hardcode fix #4)
    has_nosuchelement = "nosuchelementexception" in response_lower
    has_create_tasks = "create tasks" in response_lower or "create taskss" in response_lower
    has_automation_test = has_nosuchelement and has_create_tasks
    
    # Return True if any condition matches
    result = any(keyword_conditions) or bool(file_path_match) or jsx_with_task_component or has_incorrect_path_in_response or has_curly_brace or has_greater_than or has_automation_test
    print(f"  - has_curly_brace: {has_curly_brace}")
    print(f"  - has_greater_than: {has_greater_than}")
    print(f"  - has_automation_test (NoSuchElementException + Create Tasks): {has_automation_test}")
    print(f"  - FINAL RESULT: {result}")
    return result


def fix_incorrect_import_path(file_path):
    """
    HARDCODED FIX #2: Fix incorrect TaskForm import path in App.jsx.
    
    This function fixes the import path by removing '/services/' from the path.
    
    Replaces:
    - import TaskForm from './components/services/TaskForm'
    - import TaskForm from './components/services/taskform'
    - import TaskForm from 'components/services/TaskForm'
    - Similar variations (case-insensitive)
    
    With:
    - import TaskForm from './components/TaskForm'
    
    Args:
        file_path (str): Path to the App.jsx file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
        lines = content.splitlines(keepends=True)
    
    changes_made = False
    
    # Pattern to match incorrect import paths (case-insensitive)
    patterns_to_fix = [
        (r"import\s+TaskForm\s+from\s+['\"]\.\/components\/services\/TaskForm['\"]", 
         "import TaskForm from './components/TaskForm'"),
        (r"import\s+TaskForm\s+from\s+['\"]\.\/components\/services\/taskform['\"]", 
         "import TaskForm from './components/TaskForm'"),
        (r"import\s+TaskForm\s+from\s+['\"]components\/services\/TaskForm['\"]", 
         "import TaskForm from './components/TaskForm'"),
        (r"import\s+TaskForm\s+from\s+['\"]components\/services\/taskform['\"]", 
         "import TaskForm from './components/TaskForm'"),
    ]
    
    # Check each line and fix if needed
    for i, line in enumerate(lines):
        original_line = line
        fixed_line = line
        line_was_fixed = False
        
        for pattern, replacement in patterns_to_fix:
            if re.search(pattern, line, re.IGNORECASE):
                # Replace the matched pattern with the correct import
                fixed_line = re.sub(pattern, replacement, line, flags=re.IGNORECASE)
                if fixed_line != original_line:
                    print(f"DEBUG: Fixing line {i+1}:")
                    print(f"  Original: {original_line.rstrip()}")
                    print(f"  Fixed:    {fixed_line.rstrip()}")
                    lines[i] = fixed_line
                    changes_made = True
                    line_was_fixed = True
                    break  # Only fix once per line
        
        # Continue to next line (whether fixed or not)
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Fixed incorrect import path in {file_path}")
        return True
    
    return False


def fix_div_closing_tag(file_path):
    """
    Simple hardcoded fix: Replace </div with </div> in App.jsx.
    
    This function fixes missing closing bracket in </div tags.
    - </div -> </div>
    
    Args:
        file_path (str): Path to the App.jsx file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
        lines = content.splitlines(keepends=True)
    
    changes_made = False
    
    # Check each line and fix if needed
    for i, line in enumerate(lines):
        original_line = line
        
        # Look for </div without closing >
        # Simple check: if line contains </div but not </div>, fix it
        if '</div' in line:
            # Check if it already has </div> (with closing >)
            if '</div>' not in line:
                # Replace </div with </div> (only the first occurrence on this line)
                fixed_line = line.replace('</div', '</div>', 1)
                if fixed_line != original_line:
                    print(f"DEBUG: Fixing </div on line {i+1}:")
                    print(f"  Original: {original_line.rstrip()}")
                    print(f"  Fixed:    {fixed_line.rstrip()}")
                    lines[i] = fixed_line
                    changes_made = True
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Fixed </div to </div> in {file_path}")
        return True
    else:
        print(f"DEBUG: No </div found that needs fixing in {file_path}")
    
    return False


def fix_create_task_typo_in_test_file(file_path):
    """
    HARDCODED FIX #4: Fix typo "Create Taskss" to "Create Task" in test files.
    
    This function fixes the typo in Selenium test files:
    - "Create Taskss" -> "Create Task"
    - Also fixes in XPath selectors: contains(., 'Create Taskss') -> contains(., 'Create Task')
    
    Args:
        file_path (str): Path to the test file (e.g., test_tasks_ui.py)
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: Test file not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
        lines = content.splitlines(keepends=True)
    
    changes_made = False
    
    # Check each line and fix if needed
    for i, line in enumerate(lines):
        original_line = line
        fixed_line = line
        
        # Fix "Create Taskss" to "Create Task" in XPath selectors
        if "Create Taskss" in line:
            fixed_line = line.replace("Create Taskss", "Create Task")
            if fixed_line != original_line:
                print(f"DEBUG: Fixing Create Taskss typo on line {i+1}:")
                print(f"  Original: {original_line.rstrip()}")
                print(f"  Fixed:    {fixed_line.rstrip()}")
                lines[i] = fixed_line
                changes_made = True
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Fixed Create Taskss typo in {file_path}")
        return True
    else:
        print(f"DEBUG: No Create Taskss typo found in {file_path}")
    
    return False


def fix_alert_accept_in_test_file(file_path):
    """
    HARDCODED FIX #5: Remove Alert(driver).accept() lines from test files.
    
    This function removes Alert(driver).accept() lines when there's NoAlertPresentException.
    Specifically targets alert logic in test_task_negative_empty_title_validation function
    and removes standalone Alert calls that are not wrapped in try-except or after WebDriverWait.
    
    Args:
        file_path (str): Path to the test file (e.g., test_tasks_ui.py)
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: Test file not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    function_start_line = -1
    function_end_line = -1
    
    # First pass: Find the test_task_negative_empty_title_validation function boundaries
    for i, line in enumerate(lines):
        stripped_line = line.strip()
        if "def test_task_negative_empty_title_validation" in stripped_line:
            function_start_line = i
            print(f"DEBUG: Found test_task_negative_empty_title_validation function starting at line {i+1}")
            
            # Find the end of the function (next function definition or end of file)
            for j in range(i + 1, len(lines)):
                next_line = lines[j].strip()
                # Next function starts with "def " or "@pytest.mark" followed by "def " on next non-empty line
                if next_line.startswith("def ") and "test_task_negative_empty_title_validation" not in next_line:
                    function_end_line = j
                    print(f"DEBUG: Function ends at line {j} (next function starts)")
                    break
                # Also check for pytest decorators that indicate next test
                if next_line.startswith("@pytest.mark") or next_line.startswith("@pytest.fixture"):
                    # Check next non-empty line
                    for k in range(j + 1, min(j + 5, len(lines))):
                        if lines[k].strip().startswith("def "):
                            function_end_line = j
                            print(f"DEBUG: Function ends at line {j} (pytest decorator before next function)")
                            break
                    if function_end_line > 0:
                        break
            
            if function_end_line == -1:
                function_end_line = len(lines)  # End of file
                print(f"DEBUG: Function ends at end of file (line {len(lines)})")
            break
    
    if function_start_line == -1:
        print(f"DEBUG: test_task_negative_empty_title_validation function not found")
        return False
    
    # Second pass: Remove Alert calls ONLY within the function boundaries
    print(f"DEBUG: Scanning lines {function_start_line+1} to {function_end_line} for Alert calls")
    for i in range(function_start_line, function_end_line):
        line = lines[i]
        original_line = line
        stripped_line = line.strip()
        
        # Check if line contains Alert(driver).accept() - be more flexible with whitespace
        # Match: Alert(driver).accept() with any whitespace variations
        has_alert_accept = (
            "Alert(driver).accept()" in stripped_line or 
            (stripped_line.startswith("Alert(") and ".accept()" in stripped_line) or
            "alert(driver).accept()" in stripped_line.lower()
        )
        
        if has_alert_accept:
            print(f"DEBUG: Found Alert on line {i+1}: {stripped_line}")
            # Check if there's a WebDriverWait before this (which expects an alert) - within function only
            has_webdriver_wait = False
            for j in range(max(function_start_line, i-10), i):
                prev_line = lines[j].strip()
                if "WebDriverWait" in prev_line and ("alert_is_present" in prev_line or "alert_is_present()" in prev_line):
                    has_webdriver_wait = True
                    print(f"DEBUG:   Found WebDriverWait before Alert on line {j+1}, keeping Alert")
                    break
            
            # Check if it's in a try-except block
            is_in_try_except = False
            if not has_webdriver_wait:
                for j in range(max(function_start_line, i-20), i):
                    prev_line = lines[j].strip()
                    if prev_line.startswith("try:") or prev_line == "try:":
                        # Check if there's a matching except
                        for k in range(j, min(i + 5, function_end_line)):
                            if "except" in lines[k] or "NoAlertPresentException" in lines[k]:
                                is_in_try_except = True
                                print(f"DEBUG:   Found try-except block, keeping Alert")
                                break
                        if is_in_try_except:
                            break
            
            # Remove if: in target function, standalone line, not in try-except, and not after WebDriverWait
            if not is_in_try_except and not has_webdriver_wait:
                print(f"DEBUG: Removing Alert(driver).accept() on line {i+1} in test_task_negative_empty_title_validation:")
                print(f"  Original: {original_line.rstrip()}")
                # Replace with empty line (preserve line structure)
                lines[i] = "\n"
                changes_made = True
            else:
                print(f"DEBUG:   Keeping Alert on line {i+1} (has_webdriver_wait={has_webdriver_wait}, is_in_try_except={is_in_try_except})")
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Removed Alert(driver).accept() lines from {file_path}")
        return True
    else:
        print(f"DEBUG: No Alert(driver).accept() lines found that need removal in {file_path}")
    
    return False


def fix_frame_switch_in_test_file(file_path):
    """
    HARDCODED FIX #6: Remove driver.switch_to.frame(0) from test_task_ui_empty_state_message function.
    
    This function removes driver.switch_to.frame(0) calls when there's a frame-related error.
    Specifically targets test_task_ui_empty_state_message function.
    
    Args:
        file_path (str): Path to the test file (e.g., test_tasks_ui.py)
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: Test file not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    function_start_line = -1
    function_end_line = -1
    
    # First pass: Find the test_task_ui_empty_state_message function boundaries
    for i, line in enumerate(lines):
        stripped_line = line.strip()
        if "def test_task_ui_empty_state_message" in stripped_line:
            function_start_line = i
            print(f"DEBUG: Found test_task_ui_empty_state_message function starting at line {i+1}")
            
            # Find the end of the function (next function definition or end of file)
            for j in range(i + 1, len(lines)):
                next_line = lines[j].strip()
                # Next function starts with "def " or "@pytest.mark" followed by "def " on next non-empty line
                if next_line.startswith("def ") and "test_task_ui_empty_state_message" not in next_line:
                    function_end_line = j
                    print(f"DEBUG: Function ends at line {j} (next function starts)")
                    break
                # Also check for pytest decorators that indicate next test
                if next_line.startswith("@pytest.mark") or next_line.startswith("@pytest.fixture"):
                    # Check next non-empty line
                    for k in range(j + 1, min(j + 5, len(lines))):
                        if lines[k].strip().startswith("def "):
                            function_end_line = j
                            print(f"DEBUG: Function ends at line {j} (pytest decorator before next function)")
                            break
                    if function_end_line > 0:
                        break
            
            if function_end_line == -1:
                function_end_line = len(lines)  # End of file
                print(f"DEBUG: Function ends at end of file (line {len(lines)})")
            break
    
    if function_start_line == -1:
        print(f"DEBUG: test_task_ui_empty_state_message function not found")
        return False
    
    # Second pass: Remove driver.switch_to.frame() calls ONLY within the function boundaries
    print(f"DEBUG: Scanning lines {function_start_line+1} to {function_end_line} for driver.switch_to.frame() calls")
    for i in range(function_start_line, function_end_line):
        line = lines[i]
        original_line = line
        stripped_line = line.strip()
        
        # Check if line contains driver.switch_to.frame() - various formats
        has_frame_switch = (
            "driver.switch_to.frame(" in stripped_line or
            "switch_to.frame(" in stripped_line or
            "switch_to_frame(" in stripped_line.lower()
        )
        
        if has_frame_switch:
            print(f"DEBUG: Found driver.switch_to.frame() on line {i+1}: {stripped_line}")
            print(f"DEBUG: Removing driver.switch_to.frame() on line {i+1} in test_task_ui_empty_state_message:")
            print(f"  Original: {original_line.rstrip()}")
            # Replace with empty line (preserve line structure)
            lines[i] = "\n"
            changes_made = True
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Removed driver.switch_to.frame() lines from {file_path}")
        return True
    else:
        print(f"DEBUG: No driver.switch_to.frame() lines found in test_task_ui_empty_state_message function")
    
    return False


def fix_docker_compose_version(file_path):
    """
    HARDCODED FIX #8: Remove version field from docker-compose.yml.
    
    This function removes the version field line from docker-compose.yml:
    - version: 3.8 -> (removed)
    - version: "3.8" -> (removed)
    - version: '3.8' -> (removed)
    
    Note: Docker Compose v2+ doesn't require the version field.
    
    Args:
        file_path (str): Path to the docker-compose.yml file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: docker-compose.yml not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    version_line_index = -1
    
    # Check each line for version field
    for i, line in enumerate(lines):
        stripped_line = line.strip()
        
        # Match version field patterns (case-insensitive)
        # Match: version: 3.8, version: "3.8", version: '3.8', etc.
        version_pattern = re.match(r'^version:\s*(.+)', stripped_line, re.IGNORECASE)
        
        if version_pattern:
            version_line_index = i
            print(f"DEBUG: Found version field on line {i+1}: {stripped_line}")
            print(f"  Removing version field line")
            changes_made = True
            break  # Only remove the first version field
    
    # Remove the version line if found
    if changes_made and version_line_index >= 0:
        # Simply remove the version line (line 1 typically)
        removed_line = lines.pop(version_line_index)
        print(f"  Removed line {version_line_index + 1}: {removed_line.rstrip()}")
        
        # Write back the modified content (without the version line)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Removed version field from {file_path}")
        return True
    else:
        print(f"DEBUG: Version field not found in {file_path}")
    
    return False


def fix_postgres_healthcheck(file_path):
    """
    HARDCODED FIX #9: Fix postgres healthcheck and restart configuration in docker-compose.yml.
    
    This function removes incorrect command and restart lines and replaces them with
    proper healthcheck configuration:
    - Removes: command: ["sh", "-c", "pg_isready -U wronguser || exit 1"]
    - Removes: restart: "no"
    - Adds proper healthcheck configuration with correct postgres user
    - Sets restart: unless-stopped
    
    Args:
        file_path (str): Path to the docker-compose.yml file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: docker-compose.yml not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    command_line_index = -1
    restart_line_index = -1
    postgres_section_start = -1
    
    # Find the postgres service section and the lines to replace
    in_postgres_section = False
    for i, line in enumerate(lines):
        stripped_line = line.strip()
        
        # Check if we're in the postgres service section
        if 'postgres:' in stripped_line.lower() or 'container_name: task-manager-postgres' in stripped_line.lower():
            in_postgres_section = True
            postgres_section_start = i
            print(f"DEBUG: Found postgres service section starting at line {i+1}")
        
        # Look for the incorrect command line
        if in_postgres_section and 'command:' in stripped_line.lower() and 'wronguser' in stripped_line.lower():
            command_line_index = i
            print(f"DEBUG: Found incorrect command line at {i+1}: {stripped_line}")
        
        # Look for restart: "no" line (should be near the command line)
        if in_postgres_section and re.match(r'^\s*restart:\s*["\']?no["\']?', stripped_line, re.IGNORECASE):
            restart_line_index = i
            print(f"DEBUG: Found restart: no at line {i+1}: {stripped_line}")
        
        # Stop looking if we've moved to next service (another service definition)
        if in_postgres_section and stripped_line and not stripped_line.startswith(' ') and not stripped_line.startswith('\t') and ':' in stripped_line and i > postgres_section_start + 2:
            # Check if it's a new service (but not a nested key)
            if ':' in stripped_line and not any(keyword in stripped_line.lower() for keyword in ['image', 'container_name', 'environment', 'ports', 'volumes', 'healthcheck', 'restart', 'networks', 'depends_on']):
                break
    
    # Replace the lines if found
    if command_line_index >= 0 or restart_line_index >= 0:
        # Determine insertion point FIRST (before removing lines)
        # Insert after volumes, before networks
        insert_index = -1
        for i, line in enumerate(lines):
            # Find where volumes ends - look for postgres_data volume line
            if '- postgres_data:' in line.lower():
                # Find the next non-volume line (should be command, restart, or networks)
                for j in range(i + 1, len(lines)):
                    if lines[j].strip() and not lines[j].strip().startswith('-') and not lines[j].strip().startswith('#'):
                        insert_index = j
                        break
                if insert_index == -1:
                    insert_index = i + 1  # Right after postgres_data line
                break
        
        # If we couldn't find insert point, use min of command/restart indices
        if insert_index == -1:
            indices = [idx for idx in [command_line_index, restart_line_index] if idx >= 0]
            if indices:
                insert_index = min(indices)
            else:
                # Fallback: find volumes and add after it
                for i, line in enumerate(lines):
                    if 'volumes:' in line.lower():
                        insert_index = i + 2
                        break
        
        lines_to_remove = []
        if command_line_index >= 0:
            lines_to_remove.append(command_line_index)
        if restart_line_index >= 0:
            lines_to_remove.append(restart_line_index)
        
        # Sort in reverse order to remove from bottom to top
        lines_to_remove = sorted(set(lines_to_remove), reverse=True)
        
        # Remove old lines (from bottom to top to preserve indices)
        for line_idx in lines_to_remove:
            removed_line = lines.pop(line_idx)
            print(f"  Removed line {line_idx + 1}: {removed_line.rstrip()}")
            # Adjust insert_index if we removed lines before or at the insertion point
            if line_idx <= insert_index:
                insert_index -= 1
        
        # Prepare new healthcheck configuration
        # Find indentation level from nearby lines
        indent = "    "  # Default 4 spaces
        if insert_index > 0:
            # Get indentation from previous line
            for prev_line in reversed(lines[:insert_index]):
                if prev_line.strip() and not prev_line.strip().startswith('#'):
                    # Get leading spaces
                    indent_match = re.match(r'^(\s+)', prev_line)
                    if indent_match:
                        indent = indent_match.group(1)
                        break
        
        # New healthcheck and restart configuration
        new_lines = [
            f"{indent}healthcheck:\n",
            f"{indent}  test: [\"CMD-SHELL\", \"pg_isready -U postgres\"]\n",
            f"{indent}  interval: 10s\n",
            f"{indent}  timeout: 5s\n",
            f"{indent}  retries: 5\n",
            f"{indent}restart: unless-stopped\n"
        ]
        
        # Insert new lines
        for i, new_line in enumerate(new_lines):
            lines.insert(insert_index + i, new_line)
        
        print(f"  Inserted healthcheck configuration at line {insert_index + 1}")
        changes_made = True
        
        # Write back the modified content
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Fixed postgres healthcheck and restart configuration in {file_path}")
        return True
    else:
        print(f"DEBUG: Incorrect command or restart: no not found in postgres section")
    
    return False


def fix_postgres_image(file_path):
    """
    HARDCODED FIX #10: Fix postgres image version in docker-compose.yml.
    
    This function changes the incorrect postgres image version:
    - image: postgres:99-alpine -> image: postgres:15-alpine
    
    Args:
        file_path (str): Path to the docker-compose.yml file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: docker-compose.yml not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    
    # Find and fix the postgres image line
    for i, line in enumerate(lines):
        stripped_line = line.strip()
        
        # Match image: postgres:99-alpine (case-insensitive)
        if re.match(r'^\s*image:\s*postgres:99-alpine', stripped_line, re.IGNORECASE):
            # Get indentation from the original line
            indent_match = re.match(r'^(\s*)', line)
            indent = indent_match.group(1) if indent_match else "    "
            
            # Replace with correct version
            fixed_line = f"{indent}image: postgres:15-alpine\n"
            print(f"DEBUG: Fixing postgres image on line {i+1}:")
            print(f"  Original: {line.rstrip()}")
            print(f"  Fixed:    {fixed_line.rstrip()}")
            lines[i] = fixed_line
            changes_made = True
            break
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Fixed postgres image version in {file_path}")
        return True
    else:
        print(f"DEBUG: postgres:99-alpine not found in {file_path}")
    
    return False


def fix_invalid_network(file_path):
    """
    HARDCODED FIX #11: Fix invalid-network to task-manager-network in docker-compose.yml.
    
    This function changes invalid network references:
    - networks: - invalid-network -> networks: - task-manager-network
    
    Args:
        file_path (str): Path to the docker-compose.yml file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: docker-compose.yml not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    
    # Find and fix invalid-network references
    for i, line in enumerate(lines):
        original_line = line
        stripped_line = line.strip()
        
        # Match networks line with invalid-network
        # Pattern: - invalid-network (with proper indentation)
        if re.search(r'-\s*invalid-network', stripped_line, re.IGNORECASE):
            # Get indentation from the original line
            indent_match = re.match(r'^(\s*)', line)
            indent = indent_match.group(1) if indent_match else "      "
            
            # Replace with correct network
            fixed_line = f"{indent}- task-manager-network\n"
            print(f"DEBUG: Fixing invalid-network on line {i+1}:")
            print(f"  Original: {original_line.rstrip()}")
            print(f"  Fixed:    {fixed_line.rstrip()}")
            lines[i] = fixed_line
            changes_made = True
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Fixed invalid-network references in {file_path}")
        return True
    else:
        print(f"DEBUG: invalid-network not found in {file_path}")
    
    return False


def fix_backend_context_path(file_path):
    """
    HARDCODED FIX #12: Fix backend context path in docker-compose.yml.
    
    This function changes incorrect backend context path:
    - context: ../backend-does-not-exist -> context: ../backend
    
    Args:
        file_path (str): Path to the docker-compose.yml file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: docker-compose.yml not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    
    # Find and fix backend context path
    for i, line in enumerate(lines):
        original_line = line
        stripped_line = line.strip()
        
        # Match context: ../backend-does-not-exist (case-insensitive)
        if re.search(r'context:\s*\.\./backend-does-not-exist', stripped_line, re.IGNORECASE):
            # Get indentation from the original line
            indent_match = re.match(r'^(\s*)', line)
            indent = indent_match.group(1) if indent_match else "      "
            
            # Replace with correct path
            fixed_line = f"{indent}context: ../backend\n"
            print(f"DEBUG: Fixing backend context path on line {i+1}:")
            print(f"  Original: {original_line.rstrip()}")
            print(f"  Fixed:    {fixed_line.rstrip()}")
            lines[i] = fixed_line
            changes_made = True
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Fixed backend context path in {file_path}")
        return True
    else:
        print(f"DEBUG: backend-does-not-exist context path not found in {file_path}")
    
    return False


def fix_dockerfile_name(file_path):
    """
    HARDCODED FIX #13: Fix incorrect dockerfile name in docker-compose.yml.
    
    This function fixes incorrect dockerfile names:
    - dockerfile: DockerfileX -> dockerfile: Dockerfile
    - Any incorrect dockerfile name -> dockerfile: Dockerfile
    
    Args:
        file_path (str): Path to the docker-compose.yml file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: docker-compose.yml not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    
    # Find and fix incorrect dockerfile names
    for i, line in enumerate(lines):
        original_line = line
        stripped_line = line.strip()
        
        # Match dockerfile: <something other than Dockerfile> (case-insensitive)
        # Pattern: dockerfile: DockerfileX or dockerfile: dockerfilex, etc. (anything except exactly "Dockerfile")
        dockerfile_pattern = re.match(r'^\s*dockerfile:\s*(.+)', stripped_line, re.IGNORECASE)
        
        if dockerfile_pattern:
            dockerfile_value = dockerfile_pattern.group(1).strip()
            
            # Check if it's not exactly "Dockerfile" (case-insensitive)
            if dockerfile_value.lower() != "dockerfile":
                # Get indentation from the original line
                indent_match = re.match(r'^(\s*)', line)
                indent = indent_match.group(1) if indent_match else "      "
                
                # Replace with correct dockerfile name
                fixed_line = f"{indent}dockerfile: Dockerfile\n"
                print(f"DEBUG: Fixing dockerfile name on line {i+1}:")
                print(f"  Original: {original_line.rstrip()}")
                print(f"  Fixed:    {fixed_line.rstrip()}")
                lines[i] = fixed_line
                changes_made = True
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Fixed dockerfile name in {file_path}")
        return True
    else:
        print(f"DEBUG: Incorrect dockerfile name not found in {file_path}")
    
    return False


def fix_restart_policy_typo(file_path):
    """
    HARDCODED FIX #14: Fix restart policy typo in docker-compose.yml.
    
    This function fixes restart policy typos:
    - restart: alwayss -> restart: unless-stopped
    - Any invalid restart policy -> restart: unless-stopped
    
    Args:
        file_path (str): Path to the docker-compose.yml file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: docker-compose.yml not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    
    # Valid restart policies
    valid_policies = ['no', 'always', 'on-failure', 'unless-stopped']
    
    # Find and fix restart policy typos
    for i, line in enumerate(lines):
        original_line = line
        stripped_line = line.strip()
        
        # Match restart: <policy> (case-insensitive)
        restart_pattern = re.match(r'^\s*restart:\s*(.+)', stripped_line, re.IGNORECASE)
        
        if restart_pattern:
            restart_value = restart_pattern.group(1).strip()
            # Remove quotes if present
            restart_value = restart_value.strip('"\'').lower()
            
            # Check if it's not a valid policy
            if restart_value not in valid_policies:
                # Get indentation from the original line
                indent_match = re.match(r'^(\s*)', line)
                indent = indent_match.group(1) if indent_match else "    "
                
                # Replace with correct restart policy
                fixed_line = f"{indent}restart: unless-stopped\n"
                print(f"DEBUG: Fixing restart policy on line {i+1}:")
                print(f"  Original: {original_line.rstrip()}")
                print(f"  Fixed:    {fixed_line.rstrip()}")
                lines[i] = fixed_line
                changes_made = True
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Fixed restart policy in {file_path}")
        return True
    else:
        print(f"DEBUG: Invalid restart policy not found in {file_path}")
    
    return False


def fix_volume_driver_issue(file_path):
    """
    HARDCODED FIX #15: Remove invalid volume driver entries in docker-compose.yml.
    
    This function removes invalid volume driver entries like:
    - - driver: invaliddriver (removed)
    - Keeps valid volume mounts like: - postgres_data:/var/lib/postgresql/data
    
    Args:
        file_path (str): Path to the docker-compose.yml file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: docker-compose.yml not found at {file_path}, skipping fix")
        return False
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    changes_made = False
    lines_to_remove = []
    
    # Find and mark invalid volume driver entries for removal
    for i, line in enumerate(lines):
        stripped_line = line.strip()
        
        # Match - driver: <anything> pattern (these are invalid volume entries)
        # Pattern: - driver: invaliddriver or - driver: <anything>
        if re.match(r'^\s*-\s+driver:\s+', stripped_line, re.IGNORECASE):
            print(f"DEBUG: Found invalid volume driver entry on line {i+1}: {stripped_line}")
            print(f"  Removing invalid volume driver entry")
            lines_to_remove.append(i)
            changes_made = True
    
    # Remove lines in reverse order to preserve indices
    if lines_to_remove:
        for line_idx in sorted(lines_to_remove, reverse=True):
            removed_line = lines.pop(line_idx)
            print(f"  Removed line {line_idx + 1}: {removed_line.rstrip()}")
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Removed invalid volume driver entries from {file_path}")
        return True
    else:
        print(f"DEBUG: Invalid volume driver entries not found in {file_path}")
    
    return False


def uncomment_imports_in_app_jsx(file_path):
    """
    HARDCODED FIX #1: Uncomment the specific import statements in App.jsx.
    
    This function uncomments the following import lines if they are commented:
    - Line 1: //import React, { useState, useEffect } from 'react'
            -> import React, { useState, useEffect } from 'react'
    - Line 2: //import TaskList from './components/TaskList'
            -> import TaskList from './components/TaskList'
    - Line 3: //import TaskForm from './components/TaskForm'
            -> import TaskForm from './components/TaskForm'
    
    Also handles commented lines with incorrect path:
    - //import TaskForm from './components/services/TaskForm'
            -> import TaskForm from './components/TaskForm'
    
    Args:
        file_path (str): Path to the App.jsx file
        
    Returns:
        bool: True if changes were made, False if no changes needed
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Check if file has at least 3 lines
    if len(lines) < 3:
        raise ValueError(f"File {file_path} has fewer than 3 lines")
    
    changes_made = False
    
    # Define the imports to uncomment with their exact commented forms
    # Note: Both correct and incorrect paths are handled
    imports_to_uncomment = [
        (0, r"^//import\s+React,\s+\{\s*useState,\s*useEffect\s*\}\s+from\s+['\"]react['\"]", "import React, { useState, useEffect } from 'react'"),
        (1, r"^//import\s+TaskList\s+from\s+['\"]\./components/TaskList['\"]", "import TaskList from './components/TaskList'"),
        (2, r"^//import\s+TaskForm\s+from\s+['\"]\./components/TaskForm['\"]", "import TaskForm from './components/TaskForm'"),
    ]
    
    # Also handle commented lines with incorrect path for TaskForm (using regex pattern)
    taskform_incorrect_pattern = r"^//import\s+TaskForm\s+from\s+['\"].*components.*services.*TaskForm['\"]"
    taskform_correct = "import TaskForm from './components/TaskForm'"
    
    # Process each import line
    for line_index, pattern, uncommented_version in imports_to_uncomment:
        # Check if line exists and is still commented
        if line_index < len(lines):
            current_line = lines[line_index].rstrip('\n\r')
            # Check if it matches the pattern (for commented imports)
            if re.match(pattern, current_line, re.IGNORECASE):
                # Uncomment the line (preserve newline character)
                print(f"DEBUG: Uncommenting line {line_index + 1}:")
                print(f"  Original: {current_line}")
                print(f"  Fixed:    {uncommented_version}")
                lines[line_index] = uncommented_version + '\n'
                changes_made = True
    
    # Special handling for TaskForm with incorrect path in commented line
    if 2 < len(lines):
        current_line = lines[2].rstrip('\n\r')
        if re.match(taskform_incorrect_pattern, current_line, re.IGNORECASE):
            print(f"DEBUG: Uncommenting and fixing line 3 (TaskForm with wrong path):")
            print(f"  Original: {current_line}")
            print(f"  Fixed:    {taskform_correct}")
            lines[2] = taskform_correct + '\n'
            changes_made = True
    
    # Write back only if changes were made
    if changes_made:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        print(f" Uncommented imports in {file_path}")
        return True
    
    return False


def execute_hardcoded_logic(llm_response, app_jsx_path=None, fix_type="all"):
    """
    Main execution function: Parse LLM response and apply hard-coded code changes.
    
    This function implements multiple hardcoded fixes:
    - Fix #1, #2, #3: Build/App.jsx related (uncomment imports, fix paths, fix div tags)
    - Fix #4: Automation/test file related (fix Create Taskss typo)
    
    Args:
        llm_response (str): The LLM response text
        app_jsx_path (str, optional): Path to App.jsx file. 
                                     Defaults to D:\\AgenticAI\\frontend\\src\\App.jsx
        fix_type (str): Type of fixes to run. Options:
                       - "all": Run all applicable fixes (default)
                       - "build": Only run build fixes (#1, #2, #3)
                       - "automation": Only run automation fixes (#4, #5, #6)
                       - "docker": Only run docker fixes (#7)
    
    Returns:
        dict: Result dictionary with keys:
            - executed (bool): Whether changes were applied
            - message (str): Human-readable message about what happened
            - file_path (str): Path to the file that was modified (if any)
    """
    print(f"\n{'='*60}")
    print(f"DEBUG execute_hardcoded_logic called")
    print(f"{'='*60}")
    print(f"llm_response type: {type(llm_response)}")
    print(f"llm_response length: {len(str(llm_response)) if llm_response else 0}")
    print(f"llm_response[:300]: {repr(str(llm_response)[:300])}")
    
    # Default file path
    if app_jsx_path is None:
        app_jsx_path = r"D:\AgenticAI\frontend\src\App.jsx"
    
    print(f"app_jsx_path: {app_jsx_path}")
    
    # Check condition based on fix_type
    response_lower = str(llm_response).lower() if llm_response else ""
    has_nosuchelement = "nosuchelementexception" in response_lower
    has_create_tasks = "create tasks" in response_lower or "create taskss" in response_lower
    has_automation_test = has_nosuchelement and has_create_tasks
    
    # Check for alert-related errors (triggers Fix #5)
    # Match if LLM response contains both "NoAlertPresentException" (or variations) AND "alert"
    has_alert = "alert" in response_lower
    has_no_alert_exception = (
        "noalertpresentexception" in response_lower or 
        "no alert present" in response_lower or 
        "no such alert" in response_lower or
        "noalert" in response_lower
    )
    # Require both keywords to be present
    has_alert_error = has_alert and has_no_alert_exception
    
    # Check for frame-related errors (triggers Fix #6)
    # Match if LLM response contains "switch_to_frame" or "frame" keywords
    # The user specifically requested: if "switch_to_frame()" and "frame" keywords present
    has_switch_to_frame = (
        "switch_to_frame" in response_lower or
        "switch_to.frame" in response_lower or
        "switch_to_frame()" in response_lower
    )
    has_frame = "frame" in response_lower
    has_frame_keyword = has_switch_to_frame or (has_frame and has_switch_to_frame) or has_frame
    
    # Check for Docker-related errors (triggers Fix #7)
    # Match if LLM response contains keywords about Docker engine or Docker Desktop not running
    has_docker_keywords = (
        "docker engine" in response_lower or
        "docker desktop" in response_lower or
        "docker daemon" in response_lower or
        "docker is not running" in response_lower or
        "docker not running" in response_lower or
        "cannot connect to docker" in response_lower or
        "docker desktop is not running" in response_lower or
        "docker engine is not running" in response_lower or
        "unable to get image" in response_lower and "docker" in response_lower or
        "error during connect" in response_lower and "docker" in response_lower or
        "pipe/dockerdesktoplinuxengine" in response_lower or
        "dockerdesktoplinuxengine" in response_lower or
        "system cannot find the file specified" in response_lower and "docker" in response_lower
    )
    
    # Check for version field issues in docker-compose.yml (triggers Fix #8)
    # Match if LLM response contains ANY of these keywords:
    # - "version field"
    # - "not a string"
    # - "version: 3.8" (or "version:3.8")
    has_version_field_keywords = (
        "version field" in response_lower or
        "not a string" in response_lower or
        "version: 3.8" in response_lower or
        "version:3.8" in response_lower
    )
    
    # Check for postgres healthcheck issues (triggers Fix #9)
    # Match if LLM response contains "task-manager-postgres"
    has_postgres_healthcheck_keywords = "task-manager-postgres" in response_lower
    if has_postgres_healthcheck_keywords:
        print(f"DEBUG: Found 'task-manager-postgres' in response (Fix #9 will be triggered)")
    else:
        print(f"DEBUG: 'task-manager-postgres' NOT found in response_lower (length: {len(response_lower)})")
        # Show a sample of the response for debugging
        if response_lower:
            print(f"DEBUG: Response sample (first 500 chars): {response_lower[:500]}")
    
    # Check for postgres image version issues (triggers Fix #10)
    # Match if LLM response contains "postgres:99-alpine" or "docker pull docker.io/library/postgres:99-alpine"
    has_postgres_image_keywords = (
        "postgres:99-alpine" in response_lower or
        "docker pull docker.io/library/postgres:99-alpine" in response_lower
    )
    
    # Check for invalid-network issues (triggers Fix #11)
    # Match if LLM response contains "invalid-network" or "'invalid-network'"
    has_invalid_network_keywords = (
        "invalid-network" in response_lower or
        "'invalid-network'" in response_lower or
        '"invalid-network"' in response_lower
    )
    
    # Check for backend context path issues (triggers Fix #12)
    # Match if LLM response contains "Check the path provided" or "backend-does-not-exist" or "The path provided does not exist"
    has_backend_path_keywords = (
        "check the path provided" in response_lower or
        "backend-does-not-exist" in response_lower or
        "the path provided does not exist" in response_lower
    )
    
    # Check for dockerfile name issues (triggers Fix #13)
    # Match if LLM response contains "Dockerfile" or "Docker image" or "Docker image is being built" or "Docker daemon" or "unable to find the Dockerfile"
    has_dockerfile_keywords = (
        "dockerfile" in response_lower or
        "docker image" in response_lower or
        "docker image is being built" in response_lower or
        "docker daemon" in response_lower or
        "unable to find the dockerfile" in response_lower
    )
    
    # Check for restart policy typo issues (triggers Fix #14)
    # Match if LLM response contains "restart policy" or "alwayss" or "'no', 'always', 'on-failure', or 'unless-stopped'" or "-restart=alwayss"
    has_restart_policy_keywords = (
        "restart policy" in response_lower or
        "alwayss" in response_lower or
        ("'no', 'always', 'on-failure', or 'unless-stopped'" in response_lower or "'no', 'always', 'on-failure' or 'unless-stopped'" in response_lower) or
        "-restart=alwayss" in response_lower or
        "--restart=alwayss" in response_lower
    )
    
    # Check for volume driver issues (triggers Fix #15)
    # Match if LLM response contains "volume" or "services.postgres.volumes.[1]" or "mount"
    has_volume_driver_keywords = (
        "volume" in response_lower or
        "services.postgres.volumes.[1]" in response_lower or
        "services.postgres.volumes" in response_lower or
        "mount" in response_lower
    )
    
    # For automation fixes, check automation condition (Fix #4, #5, or #6)
    if fix_type == "automation":
        condition_met = has_automation_test or has_alert_error or has_frame_keyword
        print(f"Automation condition met: {condition_met} (has_automation_test={has_automation_test}, has_alert_error={has_alert_error}, has_frame_keyword={has_frame_keyword})")
        print(f"  - has_nosuchelement={has_nosuchelement}, has_create_tasks={has_create_tasks}")
        print(f"  - has_alert={has_alert}, has_no_alert_exception={has_no_alert_exception}")
        print(f"  - has_frame_keyword={has_frame_keyword}")
        if not condition_met:
            return {
                "executed": False,
                "message": "Automation condition not met: LLM response does not contain NoSuchElementException+Create Tasks, Alert+NoAlertPresentException, or frame-related keywords",
                "file_path": None
            }
    # For build fixes, check build condition
    elif fix_type == "build":
        condition_met = should_execute_taskform_tasklist_changes(llm_response)
        print(f"Build condition met: {condition_met}")
        if not condition_met:
            return {
                "executed": False,
                "message": "Build condition not met: LLM response does not contain TaskForm/TaskList keywords or App.jsx file path",
                "file_path": None
            }
    # For docker fixes, check docker condition (Fix #7, #8, #9, #10, #11, #12, #13, #14, #15)
    elif fix_type == "docker":
        condition_met = (
            has_docker_keywords or 
            has_version_field_keywords or 
            has_postgres_healthcheck_keywords or
            has_postgres_image_keywords or
            has_invalid_network_keywords or
            has_backend_path_keywords or
            has_dockerfile_keywords or
            has_restart_policy_keywords or
            has_volume_driver_keywords
        )
        print(f"Docker condition met: {condition_met} (has_docker_keywords={has_docker_keywords}, has_version_field_keywords={has_version_field_keywords}, has_postgres_healthcheck_keywords={has_postgres_healthcheck_keywords}, has_postgres_image_keywords={has_postgres_image_keywords}, has_invalid_network_keywords={has_invalid_network_keywords}, has_backend_path_keywords={has_backend_path_keywords}, has_dockerfile_keywords={has_dockerfile_keywords}, has_restart_policy_keywords={has_restart_policy_keywords}, has_volume_driver_keywords={has_volume_driver_keywords})")
        if not condition_met:
            return {
                "executed": False,
                "message": "Docker condition not met: LLM response does not contain Docker engine, Docker Desktop, version field, postgres healthcheck, postgres image, invalid-network, backend path, dockerfile, restart policy, or volume driver related keywords",
                "file_path": None
            }
    # For "all", check if any condition is met
    else:  # fix_type == "all"
        build_condition = should_execute_taskform_tasklist_changes(llm_response)
        automation_condition = has_automation_test
        alert_condition = has_alert_error
        frame_condition = has_frame_keyword
        docker_condition = (
            has_docker_keywords or 
            has_version_field_keywords or 
            has_postgres_healthcheck_keywords or
            has_postgres_image_keywords or
            has_invalid_network_keywords or
            has_backend_path_keywords or
            has_dockerfile_keywords or
            has_restart_policy_keywords or
            has_volume_driver_keywords
        )
        condition_met = build_condition or automation_condition or alert_condition or frame_condition or docker_condition
        print(f"Condition met (all): {condition_met} (build={build_condition}, automation={automation_condition}, alert={alert_condition}, frame={frame_condition}, docker={docker_condition}, version_field={has_version_field_keywords}, postgres_healthcheck={has_postgres_healthcheck_keywords}, postgres_image={has_postgres_image_keywords}, invalid_network={has_invalid_network_keywords}, backend_path={has_backend_path_keywords}, dockerfile={has_dockerfile_keywords}, restart_policy={has_restart_policy_keywords}, volume_driver={has_volume_driver_keywords})")
        if not condition_met:
            return {
                "executed": False,
                "message": "No conditions met: LLM response does not match any hardcoded fix patterns",
                "file_path": None
            }
    
    # Condition matched - apply relevant hardcoded fixes
    try:
        changes_made = False
        messages = []
        
        # HARDCODED FIX #1, #2, #3: Build fixes (only if fix_type is "all" or "build")
        if fix_type == "all" or fix_type == "build":
            # Check build condition specifically for these fixes
            build_condition_met = should_execute_taskform_tasklist_changes(llm_response)
            if build_condition_met:
                # HARDCODED FIX #1: Uncomment imports if they are commented
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #1: Uncomment imports")
                print(f"{'='*60}")
                imports_uncommented = uncomment_imports_in_app_jsx(app_jsx_path)
                if imports_uncommented:
                    changes_made = True
                    messages.append("HARDCODED FIX #1: Uncommented TaskForm and TaskList imports")
                
                # HARDCODED FIX #2: Fix incorrect import path (remove '/services/' from path)
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #2: Fix incorrect import path")
                print(f"{'='*60}")
                import_fixed = fix_incorrect_import_path(app_jsx_path)
                if import_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #2: Fixed incorrect TaskForm import path (removed '/services/')")
                
                # HARDCODED FIX #3: Fix </div to </div> (if curly brace mentioned)
                has_curly_brace_or_gt = "curly brace" in response_lower or ">" in str(llm_response)
                if has_curly_brace_or_gt:
                    print(f"\n{'='*60}")
                    print(f"APPLYING HARDCODED FIX #3: Fix </div to </div>")
                    print(f"{'='*60}")
                    div_fixed = fix_div_closing_tag(app_jsx_path)
                    if div_fixed:
                        changes_made = True
                        messages.append("HARDCODED FIX #3: Fixed </div to </div>")
        
        # HARDCODED FIX #4: Fix Create Taskss typo in test files (only for automation fixes)
        if fix_type == "all" or fix_type == "automation":
            if has_automation_test:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #4: Fix Create Taskss typo in test files")
                print(f"{'='*60}")
                test_file_path = r"D:\AgenticAI\automation\tests\test_tasks_ui.py"
                typo_fixed = fix_create_task_typo_in_test_file(test_file_path)
                if typo_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #4: Fixed Create Taskss typo in test file")
        
        # HARDCODED FIX #5: Remove Alert(driver).accept() lines (only for automation fixes)
        if fix_type == "all" or fix_type == "automation":
            if has_alert_error:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #5: Remove Alert(driver).accept() lines")
                print(f"{'='*60}")
                test_file_path = r"D:\AgenticAI\automation\tests\test_tasks_ui.py"
                alert_fixed = fix_alert_accept_in_test_file(test_file_path)
                if alert_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #5: Removed Alert(driver).accept() lines from test file")
        
        # HARDCODED FIX #6: Remove driver.switch_to.frame() lines (only for automation fixes)
        if fix_type == "all" or fix_type == "automation":
            if has_frame_keyword:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #6: Remove driver.switch_to.frame() lines")
                print(f"{'='*60}")
                test_file_path = r"D:\AgenticAI\automation\tests\test_tasks_ui.py"
                frame_fixed = fix_frame_switch_in_test_file(test_file_path)
                if frame_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #6: Removed driver.switch_to.frame() lines from test file")
        
        # HARDCODED FIX #7: Start Docker Desktop when Docker engine is not running (for docker/deployment fixes)
        if fix_type == "all" or fix_type == "docker":
            if has_docker_keywords:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #7: Start Docker Desktop")
                print(f"{'='*60}")
                # Note: start_docker_desktop function needs to be defined or this will fail
                try:
                    docker_started = start_docker_desktop()
                    if docker_started:
                        changes_made = True
                        messages.append("HARDCODED FIX #7: Started Docker Desktop (waited 20 seconds for initialization)")
                    else:
                        messages.append("HARDCODED FIX #7: Attempted to start Docker Desktop but may have failed")
                        # Still mark as changes_made to return a message
                        changes_made = True
                except NameError:
                    print("WARNING: start_docker_desktop function not defined, skipping Fix #7")
                    messages.append("HARDCODED FIX #7: start_docker_desktop function not defined")
        
        # HARDCODED FIX #8: Fix version field in docker-compose.yml (for docker/deployment fixes)
        if fix_type == "all" or fix_type == "docker":
            if has_version_field_keywords:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #8: Remove version field from docker-compose.yml")
                print(f"{'='*60}")
                docker_compose_path = r"D:\AgenticAI\docker-deploy\docker-compose.yml"
                version_fixed = fix_docker_compose_version(docker_compose_path)
                if version_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #8: Removed version field from docker-compose.yml")
        
        # HARDCODED FIX #9: Fix postgres healthcheck and restart configuration (for docker/deployment fixes)
        if fix_type == "all" or fix_type == "docker":
            if has_postgres_healthcheck_keywords:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #9: Fix postgres healthcheck and restart configuration")
                print(f"{'='*60}")
                docker_compose_path = r"D:\AgenticAI\docker-deploy\docker-compose.yml"
                healthcheck_fixed = fix_postgres_healthcheck(docker_compose_path)
                if healthcheck_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #9: Fixed postgres healthcheck and restart configuration in docker-compose.yml")
        
        # HARDCODED FIX #10: Fix postgres image version (for docker/deployment fixes)
        if fix_type == "all" or fix_type == "docker":
            if has_postgres_image_keywords:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #10: Fix postgres image version")
                print(f"{'='*60}")
                docker_compose_path = r"D:\AgenticAI\docker-deploy\docker-compose.yml"
                image_fixed = fix_postgres_image(docker_compose_path)
                if image_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #10: Fixed postgres image version (99-alpine -> 15-alpine) in docker-compose.yml")
        
        # HARDCODED FIX #11: Fix invalid-network to task-manager-network (for docker/deployment fixes)
        if fix_type == "all" or fix_type == "docker":
            if has_invalid_network_keywords:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #11: Fix invalid-network to task-manager-network")
                print(f"{'='*60}")
                docker_compose_path = r"D:\AgenticAI\docker-deploy\docker-compose.yml"
                network_fixed = fix_invalid_network(docker_compose_path)
                if network_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #11: Fixed invalid-network to task-manager-network in docker-compose.yml")
        
        # HARDCODED FIX #12: Fix backend context path (for docker/deployment fixes)
        if fix_type == "all" or fix_type == "docker":
            if has_backend_path_keywords:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #12: Fix backend context path")
                print(f"{'='*60}")
                docker_compose_path = r"D:\AgenticAI\docker-deploy\docker-compose.yml"
                backend_path_fixed = fix_backend_context_path(docker_compose_path)
                if backend_path_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #12: Fixed backend context path (backend-does-not-exist -> backend) in docker-compose.yml")
        
        # HARDCODED FIX #13: Fix dockerfile name (for docker/deployment fixes)
        if fix_type == "all" or fix_type == "docker":
            if has_dockerfile_keywords:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #13: Fix dockerfile name")
                print(f"{'='*60}")
                docker_compose_path = r"D:\AgenticAI\docker-deploy\docker-compose.yml"
                dockerfile_fixed = fix_dockerfile_name(docker_compose_path)
                if dockerfile_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #13: Fixed dockerfile name (DockerfileX -> Dockerfile) in docker-compose.yml")
        
        # HARDCODED FIX #14: Fix restart policy typo (for docker/deployment fixes)
        if fix_type == "all" or fix_type == "docker":
            if has_restart_policy_keywords:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #14: Fix restart policy typo")
                print(f"{'='*60}")
                docker_compose_path = r"D:\AgenticAI\docker-deploy\docker-compose.yml"
                restart_policy_fixed = fix_restart_policy_typo(docker_compose_path)
                if restart_policy_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #14: Fixed restart policy (alwayss -> unless-stopped) in docker-compose.yml")
        
        # HARDCODED FIX #15: Remove invalid volume driver entries (for docker/deployment fixes)
        if fix_type == "all" or fix_type == "docker":
            if has_volume_driver_keywords:
                print(f"\n{'='*60}")
                print(f"APPLYING HARDCODED FIX #15: Remove invalid volume driver entries")
                print(f"{'='*60}")
                docker_compose_path = r"D:\AgenticAI\docker-deploy\docker-compose.yml"
                volume_driver_fixed = fix_volume_driver_issue(docker_compose_path)
                if volume_driver_fixed:
                    changes_made = True
                    messages.append("HARDCODED FIX #15: Removed invalid volume driver entries from docker-compose.yml")
        
        if changes_made:
            combined_message = "Successfully applied hardcoded fixes: " + "; ".join(messages)
            file_paths_modified = []
            if app_jsx_path and (fix_type == "all" or fix_type == "build"):
                file_paths_modified.append(app_jsx_path)
            if fix_type == "all" or fix_type == "automation":
                file_paths_modified.append(r"D:\AgenticAI\automation\tests\test_tasks_ui.py")
            
            return {
                "executed": True,
                "message": f"{combined_message}",
                "file_path": file_paths_modified[0] if file_paths_modified else None
            }
        else:
            return {
                "executed": False,
                "message": f"Condition met but no changes needed",
                "file_path": None
            }
            
    except FileNotFoundError as e:
        return {
            "executed": False,
            "message": f"Error: {str(e)}",
            "file_path": app_jsx_path
        }
    except Exception as e:
        return {
            "executed": False,
            "message": f"Unexpected error: {str(e)}",
            "file_path": app_jsx_path
        }


if __name__ == "__main__":
    """
    Example usage and testing
    """
    # Test case 1: Response with "task form" keyword
    test_response_1 = "You should enable the task form component in App.jsx"
    result_1 = execute_hardcoded_logic(test_response_1)
    print(f"Test 1: {result_1['message']}")
    
    # Test case 2: Response with "task list" keyword
    test_response_2 = "The task list needs to be imported"
    result_2 = execute_hardcoded_logic(test_response_2)
    print(f"Test 2: {result_2['message']}")
    
    # Test case 3: Response with file path
    test_response_3 = "Modify D:\\AgenticAI\\frontend\\src\\App.jsx to enable components"
    result_3 = execute_hardcoded_logic(test_response_3)
    print(f"Test 3: {result_3['message']}")
    
    # Test case 4: Response that doesn't match condition
    test_response_4 = "This is about something else entirely"
    result_4 = execute_hardcoded_logic(test_response_4)
    print(f"Test 4: {result_4['message']}")

