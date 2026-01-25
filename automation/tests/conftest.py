import os
import time
import pytest
import requests
import traceback
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoAlertPresentException, UnexpectedAlertPresentException


@pytest.fixture(scope="session")
def base_url() -> str:
  """
  Frontend URL under test.
  Defaults to http://localhost:3000 if FRONTEND_URL is not set.
  """
  return os.getenv("FRONTEND_URL", "http://localhost:3002")


@pytest.fixture(scope="function")
def driver():
  """
  Creates and manages the Selenium WebDriver (browser).
  Opens browser before each test and closes it after each test.
  """
  options = Options()
  if os.getenv("CI") == "true":
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
  else:
    options.add_argument("--start-maximized")

  driver = webdriver.Chrome(options=options)
  driver.implicitly_wait(5)

  yield driver

  # Close browser after test completes
  driver.quit()


# Global list to collect test failures during the test run
_collected_failures = []
_sent_failures = set()  # Track which failures we've already sent


def _send_error_to_ai_immediately(failure_info):
    """
    Send error to AI service immediately when a test fails.
    This ensures errors are sent even if sessionfinish hook doesn't fire.
    """
    import sys
    import requests
    
    # Force output immediately
    sys.stdout.write("\n" + "=" * 80 + "\n")
    sys.stdout.write(" _send_error_to_ai_immediately() CALLED \n")
    sys.stdout.write("=" * 80 + "\n")
    sys.stdout.flush()
    
    test_name = failure_info["test_name"]
    
    # Avoid sending duplicate errors
    if test_name in _sent_failures:
        sys.stdout.write(f"  Skipping - already sent error for {test_name}\n")
        sys.stdout.flush()
        return
    
    _sent_failures.add(test_name)
    
    sys.stdout.write(f"   Test: {test_name}\n")
    sys.stdout.write(f"   Error: {failure_info['error_message'][:100]}...\n")
    sys.stdout.write(f"   Type: {failure_info['error_type']}\n")
    sys.stdout.flush()
    
    print(f"\n _send_error_to_ai_immediately() CALLED ")
    print(f"   Test: {test_name}")
    print(f"   Error: {failure_info['error_message'][:100]}...")
    print(f"   Type: {failure_info['error_type']}")
    
    ai_service_url = os.getenv("AI_SERVICE_URL", "http://localhost:8002")
    error_data = {
        "error_message": failure_info["error_message"],
        "test_name": failure_info["test_name"],
        "error_type": failure_info["error_type"]
    }
    
    try:
        sys.stdout.write(f"\n    Preparing POST request...\n")
        sys.stdout.write(f"   URL: {ai_service_url}/api/automation/suggestions/get\n")
        sys.stdout.write(f"   Data keys: {list(error_data.keys())}\n")
        sys.stdout.flush()
        
        print(f"\n    Preparing POST request...")
        print(f"   URL: {ai_service_url}/api/automation/suggestions/get")
        print(f"   Data: {error_data}")
        
        # Make the actual request
        sys.stdout.write(f"    Sending request now...\n")
        sys.stdout.flush()
        
        response = requests.post(
            f"{ai_service_url}/api/automation/suggestions/get",
            json=error_data,
            timeout=120,
            headers={'Content-Type': 'application/json'}
        )
        
        sys.stdout.write(f"    REQUEST COMPLETED! Status: {response.status_code} \n")
        sys.stdout.flush()
        
        print(f"\n    REQUEST COMPLETED! Status: {response.status_code} ")
        
        if response.status_code == 200:
            suggestion_data = response.json()
            suggestion = suggestion_data.get("suggestion", "No suggestion available")
            
            sys.stdout.write(f"\n    SUGGESTION RECEIVED ({len(suggestion)} chars) \n")
            sys.stdout.write(f"   Preview: {suggestion[:200]}...\n")
            sys.stdout.flush()
            
            print(f"\n    SUGGESTION RECEIVED ({len(suggestion)} chars) ")
            print(f"   Preview: {suggestion[:200]}...")
        else:
            sys.stdout.write(f"    Error: HTTP {response.status_code}\n")
            sys.stdout.write(f"   Response: {response.text[:500]}\n")
            sys.stdout.flush()
            
            print(f"    Error: HTTP {response.status_code}")
            print(f"   Response: {response.text[:500]}")
            
    except requests.exceptions.ConnectionError as e:
        sys.stdout.write(f"\n    CONNECTION ERROR \n")
        sys.stdout.write(f"   Error: {str(e)}\n")
        sys.stdout.write(f"   URL attempted: {ai_service_url}/api/automation/suggestions/get\n")
        sys.stdout.flush()
        
        print(f"\n    CONNECTION ERROR ")
        print(f"   Error: {str(e)}")
        print(f"   URL attempted: {ai_service_url}/api/automation/suggestions/get")
        print(f"    Make sure central-agent-ai is running: cd central-agent-ai && python main.py")
    except requests.exceptions.RequestException as e:
        sys.stdout.write(f"\n    REQUEST EXCEPTION \n")
        sys.stdout.write(f"   Error: {str(e)}\n")
        sys.stdout.write(f"   Type: {type(e).__name__}\n")
        sys.stdout.flush()
        
        print(f"\n    REQUEST EXCEPTION ")
        print(f"   Error: {str(e)}")
        print(f"   Type: {type(e).__name__}")
    except Exception as e:
        sys.stdout.write(f"\n    UNEXPECTED EXCEPTION \n")
        sys.stdout.write(f"   Error: {str(e)}\n")
        sys.stdout.write(f"   Type: {type(e).__name__}\n")
        import traceback
        tb = traceback.format_exc()
        sys.stdout.write(f"   Traceback:\n{tb}\n")
        sys.stdout.flush()
        
        print(f"\n    UNEXPECTED EXCEPTION ")
        print(f"   Error: {str(e)}")
        print(f"   Type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
    
    sys.stdout.write("=" * 80 + "\n\n")
    sys.stdout.flush()

# Debug: Print when conftest is loaded
import sys
sys.stdout.write("\n" + "=" * 80 + "\n")
sys.stdout.write(" CONFTEST.PY LOADED - Automation error handling ready\n")
sys.stdout.write("=" * 80 + "\n")
sys.stdout.write(f" Global _collected_failures initialized: {_collected_failures}\n")
sys.stdout.write(f" Pytest hooks registered:\n")
sys.stdout.write(f"   - pytest_runtest_makereport (hookwrapper)\n")
sys.stdout.write(f"   - pytest_sessionfinish\n")
sys.stdout.write("=" * 80 + "\n\n")
sys.stdout.flush()

print("\n" + "=" * 80)
print(" CONFTEST.PY LOADED - Automation error handling ready")
print("=" * 80)
print(f" Global _collected_failures initialized: {_collected_failures}")
print(f" Pytest hooks registered:")
print(f"   - pytest_runtest_makereport (hookwrapper)")
print(f"   - pytest_sessionfinish")
print("=" * 80 + "\n")


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    Hook to capture test results and collect failures for batch processing
    """
    # Debug: Print immediately when hook is called
    test_name = item.name if hasattr(item, 'name') else str(item)
    
    import sys
    sys.stdout.write(f"\n{'='*80}\n")
    sys.stdout.write(f" HOOK CALLED: {test_name}, when: {call.when} \n")
    sys.stdout.write(f"{'='*80}\n")
    sys.stdout.flush()
    
    print(f"\n HOOK CALLED: {test_name}, when: {call.when} ")
    
    # Execute all other hooks to obtain the report object
    outcome = yield
    rep = outcome.get_result()
    
    # Debug: Print for every test (to verify hook is working)
    sys.stdout.write(f"   Report: when={rep.when}, failed={rep.failed}, outcome={rep.outcome}\n")
    sys.stdout.flush()
    
    if rep.when == "call":
        print(f" Hook processed test: {test_name}, when: {rep.when}, failed: {rep.failed}, outcome: {rep.outcome}")
        sys.stdout.write(f"    This is a 'call' phase test\n")
        sys.stdout.write(f"   Failed status: {rep.failed}\n")
        sys.stdout.flush()
    
    # Only collect failures and errors (not skipped tests)
    # CRITICAL FIX: Capture failures in both 'call' AND 'setup' phases
    # Setup failures (like fixture errors) should also be sent to AI
    sys.stdout.write(f"\n   Checking conditions:\n")
    sys.stdout.write(f"   - rep.when: {rep.when}\n")
    sys.stdout.write(f"   - rep.when == 'call': {rep.when == 'call'}\n")
    sys.stdout.write(f"   - rep.when == 'setup': {rep.when == 'setup'}\n")
    sys.stdout.write(f"   - rep.failed: {rep.failed}\n")
    sys.stdout.write(f"   - Should capture: {(rep.when == 'call' or rep.when == 'setup') and rep.failed}\n")
    sys.stdout.flush()
    
    # Capture failures in both 'call' (test execution) and 'setup' (fixture errors) phases
    # Ignore warnings - only capture actual failures (rep.failed = True)
    # Warnings have rep.outcome = "passed" or "skipped", so they won't be captured
    if (rep.when == "call" or rep.when == "setup") and rep.failed and rep.outcome == "failed":
        # Get test name
        test_name = item.name if hasattr(item, 'name') else str(item)
        
        import sys
        sys.stdout.write(f"\n{'='*80}\n")
        sys.stdout.write(f" FAILURE DETECTED - ENTERING FAILURE HANDLING \n")
        sys.stdout.write(f"{'='*80}\n")
        sys.stdout.write(f"   Test: {test_name}\n")
        sys.stdout.write(f"   Phase: {rep.when} (setup=fixture error, call=test execution)\n")
        sys.stdout.write(f"   Failed: {rep.failed}, Outcome: {rep.outcome}\n")
        sys.stdout.flush()
        
        print(f"\n{'='*80}")
        print(f" FAILURE DETECTED - ENTERING FAILURE HANDLING ")
        print(f"{'='*80}")
        print(f"   Test: {test_name}")
        print(f"   Phase: {rep.when} (setup=fixture error, call=test execution)")
        print(f"   Failed: {rep.failed}, Outcome: {rep.outcome}")
        
        # Get error information - Extract ACTUAL error message, not just type
        error_message = ""
        error_type = ""
        
        if call.excinfo is not None:
            excinfo = call.excinfo
            error_type = excinfo.typename if hasattr(excinfo, 'typename') else str(type(excinfo.value).__name__)
            
            sys.stdout.write(f"   excinfo found, error_type: {error_type}\n")
            sys.stdout.flush()
            print(f"   excinfo found, error_type: {error_type}")
            
            # Get the ACTUAL error message from the exception
            if excinfo.value:
                # Try to get the actual message from the exception
                try:
                    # For exceptions with args, get the first argument (usually the message)
                    if hasattr(excinfo.value, 'args') and excinfo.value.args:
                        error_message = str(excinfo.value.args[0]) if excinfo.value.args else ""
                    # If no args, try str() representation
                    if not error_message:
                        error_str = str(excinfo.value)
                        # For Selenium TimeoutException, extract the actual message
                        if "Message:" in error_str:
                            # For Selenium errors, extract the message part
                            parts = error_str.split("Stacktrace:")
                            error_message = parts[0].replace("Message:", "").strip()
                            sys.stdout.write(f"   Extracted from Selenium error format\n")
                            sys.stdout.flush()
                            print(f"   Extracted from Selenium error format")
                        elif ":" in error_str:
                            # Try to extract message after the exception type
                            parts = error_str.split(":", 1)
                            if len(parts) > 1:
                                error_message = parts[1].strip()
                                # Remove stacktrace if present
                                if "\n" in error_message:
                                    error_message = error_message.split("\n")[0].strip()
                            else:
                                error_message = error_str.split('\n')[0].strip()
                        else:
                            # Take first line
                            error_message = error_str.split('\n')[0].strip()
                except Exception as e:
                    sys.stdout.write(f"   Error extracting message: {e}\n")
                    sys.stdout.flush()
                    # Fallback to string representation
                    error_message = str(excinfo.value).split('\n')[0].strip()
                
                # Limit length but keep the actual message
                if len(error_message) > 500:
                    error_message = error_message[:500] + "..."
                
                sys.stdout.write(f"   Extracted error message: {error_message[:100]}...\n")
                sys.stdout.flush()
                print(f"   Extracted error message: {error_message[:100]}...")
        
        # If no error message extracted, use a more descriptive fallback
        if not error_message or error_message.strip() == "":
            if error_type:
                error_message = f"Test {test_name} failed with {error_type}"
            else:
                error_message = f"Test {test_name} failed during {rep.when} phase"
            sys.stdout.write(f"   Using fallback error message: {error_message}\n")
            sys.stdout.flush()
            print(f"   Using fallback error message: {error_message}")
        
        # Collect failure info (minimal data - only error message)
        failure_info = {
            "error_message": error_message,
            "test_name": test_name,
            "error_type": error_type or "TestFailure"
        }
        
        _collected_failures.append(failure_info)
        
        import sys
        sys.stdout.write(f"\n TEST FAILED - ADDED TO COLLECTION \n")
        sys.stdout.write(f"   Test: {test_name}\n")
        sys.stdout.write(f"   Error: {error_message[:150]}...\n")
        sys.stdout.write(f"   Error Type: {error_type}\n")
        sys.stdout.write(f"   Total failures collected: {len(_collected_failures)}\n")
        sys.stdout.flush()
        
        print(f"\n TEST FAILED - ADDED TO COLLECTION ")
        print(f"   Test: {test_name}")
        print(f"   Error: {error_message[:150]}...")
        print(f"   Error Type: {error_type}")
        print(f"   Total failures collected: {len(_collected_failures)}")
        print(f"   Will send all failures to AI after all tests complete...")
    else:
        sys.stdout.write(f"   Skipping - conditions not met (when={rep.when}, failed={rep.failed})\n")
        sys.stdout.flush()
    
    # IMPORTANT: For hookwrapper, we don't return - the yield handles it
    # The report is already yielded, so we just need to ensure it's processed


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    """
    Hook called after all tests complete - send all collected failures to AI
    """
    import sys
    sys.stdout.write("\n" + "=" * 80 + "\n")
    sys.stdout.write(" DEBUG: pytest_sessionfinish HOOK CALLED\n")
    sys.stdout.write("=" * 80 + "\n")
    sys.stdout.write(f"   Collected failures count: {len(_collected_failures)}\n")
    sys.stdout.write(f"   Exit status: {exitstatus}\n")
    sys.stdout.write(f"   Session items: {len(session.items) if hasattr(session, 'items') else 'N/A'}\n")
    sys.stdout.write("=" * 80 + "\n\n")
    sys.stdout.flush()  # Force immediate output
    
    print("\n" + "=" * 80)
    print(" DEBUG: pytest_sessionfinish HOOK CALLED")
    print("=" * 80)
    print(f"   Collected failures count: {len(_collected_failures)}")
    print(f"   Exit status: {exitstatus}")
    print(f"   Session items: {len(session.items) if hasattr(session, 'items') else 'N/A'}")
    print("=" * 80 + "\n")
    
    if not _collected_failures:
        import sys
        sys.stdout.write("\n All tests passed! No errors to send to AI.\n")
        sys.stdout.write(f"   (Collected failures list was empty: {_collected_failures})\n")
        sys.stdout.flush()
        print("\n All tests passed! No errors to send to AI.")
        print(f"   (Collected failures list was empty: {_collected_failures})")
        return
    
    # CRITICAL: Verify we have failures before proceeding
    import sys
    sys.stdout.write(f"\n VERIFICATION: About to send {len(_collected_failures)} failure(s)\n")
    sys.stdout.write(f"   Failure list: {_collected_failures}\n")
    sys.stdout.flush()
    print(f"\n VERIFICATION: About to send {len(_collected_failures)} failure(s)")
    print(f"   Failure list: {_collected_failures}")
    
    import sys
    sys.stdout.write("\n" + "=" * 80 + "\n")
    sys.stdout.write(f"SENDING {len(_collected_failures)} TEST FAILURE(S) TO AI SERVICE\n")
    sys.stdout.write("=" * 80 + "\n")
    sys.stdout.flush()
    
    print("\n" + "=" * 80)
    print(f"SENDING {len(_collected_failures)} TEST FAILURE(S) TO AI SERVICE")
    print("=" * 80)
    
    # Show summary of all failures before sending
    if _collected_failures:
        print(f"\n SUMMARY OF ALL FAILURES ({len(_collected_failures)} total):")
        print("-" * 80)
        for idx, failure in enumerate(_collected_failures, 1):
            print(f"  {idx}. {failure['test_name']}: {failure['error_type']}")
            print(f"     Error: {failure['error_message'][:100]}...")
        print("-" * 80)
        print(f"\n Now sending all {len(_collected_failures)} failure(s) to AI for fixes...\n")
    
    ai_service_url = os.getenv("AI_SERVICE_URL", "http://localhost:8002")
    sys.stdout.write(f" DEBUG: AI Service URL: {ai_service_url}\n")
    sys.stdout.flush()
    print(f" DEBUG: AI Service URL: {ai_service_url}")
    
    # Test connection first - CRITICAL: Don't skip sending if health check fails
    import requests
    health_check_passed = False
    
    try:
        sys.stdout.write(f"\n Testing connection to AI service: {ai_service_url}\n")
        sys.stdout.flush()
        print(f"\n Testing connection to AI service: {ai_service_url}")
        
        # Test health endpoint
        try:
            health_check = requests.get(f"{ai_service_url}/health", timeout=5)
            sys.stdout.write(f"    Health check: {health_check.status_code}\n")
            sys.stdout.flush()
            print(f"    Health check: {health_check.status_code}")
            if health_check.status_code == 200:
                health_check_passed = True
                sys.stdout.write(f"      Response: {health_check.json()}\n")
                sys.stdout.flush()
                print(f"      Response: {health_check.json()}")
        except Exception as health_err:
            sys.stdout.write(f"    Health check failed: {str(health_err)}\n")
            sys.stdout.write(f"     Will still attempt to send errors to AI service\n")
            sys.stdout.flush()
            print(f"    Health check failed: {str(health_err)}")
            print(f"     Will still attempt to send errors to AI service")
        
        # Test automation test endpoint
        try:
            test_check = requests.get(f"{ai_service_url}/api/automation/suggestions/test", timeout=5)
            sys.stdout.write(f"    Test endpoint: {test_check.status_code}\n")
            sys.stdout.flush()
            print(f"    Test endpoint: {test_check.status_code}")
            if test_check.status_code == 200:
                sys.stdout.write(f"      Response: {test_check.json()}\n")
                sys.stdout.flush()
                print(f"      Response: {test_check.json()}")
        except Exception as test_err:
            sys.stdout.write(f"    Test endpoint failed: {str(test_err)}\n")
            sys.stdout.write(f"      Error type: {type(test_err).__name__}\n")
            sys.stdout.write(f"     Will still attempt to send errors to AI service\n")
            sys.stdout.flush()
            print(f"    Test endpoint failed: {str(test_err)}")
            print(f"      Error type: {type(test_err).__name__}")
            print(f"     Will still attempt to send errors to AI service")
            
    except Exception as e:
        sys.stdout.write(f"\n  WARNING: Cannot reach AI service at {ai_service_url}\n")
        sys.stdout.write(f"   Error: {str(e)}\n")
        sys.stdout.write(f"   Error type: {type(e).__name__}\n")
        sys.stdout.write(f"     Will still attempt to send errors to AI service\n")
        sys.stdout.flush()
        print(f"\n  WARNING: Cannot reach AI service at {ai_service_url}")
        print(f"   Error: {str(e)}")
        print(f"   Error type: {type(e).__name__}")
        print(f"     Will still attempt to send errors to AI service")
    
    # Combine all failures into a single error message and send together
    if _collected_failures:
        # Build combined error message with all failures
        combined_error_message = f"Multiple test failures detected ({len(_collected_failures)} total):\n\n"
        
        # Also prepare error_messages list for the API
        error_messages_list = []
        
        for idx, failure_info in enumerate(_collected_failures, 1):
            test_name = failure_info["test_name"]
            error_message = failure_info["error_message"]
            error_type = failure_info["error_type"]
            
            # Add to combined message
            combined_error_message += f"FAILURE #{idx}:\n"
            combined_error_message += f"  Test Name: {test_name}\n"
            combined_error_message += f"  Error Type: {error_type}\n"
            combined_error_message += f"  Error Message: {error_message}\n"
            combined_error_message += "\n" + "-" * 80 + "\n\n"
            
            # Add to error_messages list
            error_messages_list.append({
                "test_name": test_name,
                "error_type": error_type,
                "error_message": error_message
            })
        
        # Prepare combined error data with all failures
        combined_error_data = {
            "error_message": combined_error_message,
            "test_name": f"Multiple Test Failures ({len(_collected_failures)} tests failed)",
            "error_type": "MultipleFailures",
            "error_messages": error_messages_list
        }
        
        import sys
        sys.stdout.write(f"\n SENDING ALL {len(_collected_failures)} FAILURE(S) TOGETHER TO AI SERVICE\n")
        sys.stdout.write(f"   Combined error message length: {len(combined_error_message)} characters\n")
        sys.stdout.write(f"   Number of failures: {len(_collected_failures)}\n")
        sys.stdout.flush()
        
        print(f"\n SENDING ALL {len(_collected_failures)} FAILURE(S) TOGETHER TO AI SERVICE")
        print(f"   Combined error message length: {len(combined_error_message)} characters")
        print(f"   Number of failures: {len(_collected_failures)}")
        
        # Send all failures together to AI service
        try:
            sys.stdout.write(f"\n    Sending POST request to: {ai_service_url}/api/automation/suggestions/get\n")
            sys.stdout.write(f"    Request contains {len(_collected_failures)} failure(s)\n")
            sys.stdout.flush()
            
            print(f"\n    Sending POST request to: {ai_service_url}/api/automation/suggestions/get")
            print(f"    Request contains {len(_collected_failures)} failure(s)")
            
            # CRITICAL: Send all failures together in one request
            sys.stdout.write(f"    SENDING ALL FAILURES TOGETHER NOW...\n")
            sys.stdout.flush()
            
            response = requests.post(
                f"{ai_service_url}/api/automation/suggestions/get",
                json=combined_error_data,
                timeout=180,  # Increased timeout for processing multiple failures
                headers={'Content-Type': 'application/json'}
            )
            
            sys.stdout.write(f"    REQUEST SENT! Response status: {response.status_code}\n")
            sys.stdout.flush()
            
            print(f"    REQUEST SENT! Response status: {response.status_code}")
            
            if response.status_code == 200:
                suggestion_data = response.json()
                suggestion = suggestion_data.get("suggestion", "No suggestion available")
                
                sys.stdout.write("\n" + "=" * 80 + "\n")
                sys.stdout.write(f" AI SUGGESTION RECEIVED FOR ALL {len(_collected_failures)} FAILURE(S)\n")
                sys.stdout.write("=" * 80 + "\n")
                sys.stdout.write(suggestion + "\n")
                sys.stdout.write("=" * 80 + "\n\n")
                sys.stdout.flush()
                
                print("\n" + "=" * 80)
                print(f" AI SUGGESTION RECEIVED FOR ALL {len(_collected_failures)} FAILURE(S)")
                print("=" * 80)
                print(suggestion)
                print("=" * 80 + "\n")
            else:
                sys.stdout.write(f"    Failed to get AI suggestion: HTTP {response.status_code}\n")
                sys.stdout.write(f"   Response text: {response.text[:500]}\n")
                sys.stdout.flush()
                
                print(f"    Failed to get AI suggestion: HTTP {response.status_code}")
                print(f"   Response text: {response.text[:500]}")
                
        except requests.exceptions.RequestException as e:
            sys.stdout.write(f"\n    CRITICAL ERROR: Could not connect to AI service \n")
            sys.stdout.write(f"   Error: {str(e)}\n")
            sys.stdout.write(f"   Error type: {type(e).__name__}\n")
            sys.stdout.write(f"   URL attempted: {ai_service_url}/api/automation/suggestions/get\n")
            sys.stdout.flush()
            
            print(f"\n    CRITICAL ERROR: Could not connect to AI service ")
            print(f"   Error: {str(e)}")
            print(f"   Error type: {type(e).__name__}")
            print(f"   URL attempted: {ai_service_url}/api/automation/suggestions/get")
            print("\n    TROUBLESHOOTING:")
            print("   1. Make sure central-agent-ai is running: cd central-agent-ai && python main.py")
            print("   2. Check if service is accessible: curl http://localhost:8002/health")
            print("   3. Verify port 8002 is not blocked by firewall")
        except Exception as e:
            sys.stdout.write(f"\n    CRITICAL ERROR: Exception sending to AI service \n")
            sys.stdout.write(f"   Error: {str(e)}\n")
            sys.stdout.write(f"   Error type: {type(e).__name__}\n")
            sys.stdout.flush()
            
            print(f"\n    CRITICAL ERROR: Exception sending to AI service ")
            print(f"   Error: {str(e)}")
            print(f"   Error type: {type(e).__name__}")
            import traceback
            full_traceback = traceback.format_exc()
            sys.stdout.write(f"   Traceback:\n{full_traceback}\n")
            sys.stdout.flush()
            traceback.print_exc()
    
    print("\n" + "=" * 80)
    print(f" Finished processing {len(_collected_failures)} failure(s)")
    print("=" * 80 + "\n")
    
    # Clear collected failures for next run
    _collected_failures.clear()


