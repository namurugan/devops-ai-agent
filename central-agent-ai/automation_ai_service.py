"""
Automation AI Service - DevOpsDeepSeek Model
AI service specifically for automation test errors
Uses test error logs and failure details as input
Calls model via Hugging Face Space API using gradio_client
Uses LangChain PromptTemplate for prompt formatting (JSON output)
"""

import json
import logging
import re
import time
from typing import Dict, List, Optional
from gradio_client import Client
from langchain_core.prompts import PromptTemplate

# Configure logging to ensure messages are visible in terminal
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    force=True  # Force reconfiguration if already configured
)
logger = logging.getLogger(__name__)
# Ensure logger level is set
logger.setLevel(logging.INFO)

class AutomationAIService:
    """AI Service for automation test errors using DevOpsDeepSeek model via Hugging Face Space"""
    
    def __init__(self):
        self.space_name = "namurugan/DevOpsDeepSeek"
        self.hf_token = ""
        self.client = None
        self._client_initialized = False
        
        # Initialize LangChain PromptTemplate for JSON output (like POC)
        # Includes: Hard schema, Response anchor, DeepSeek instruct format
        self.prompt_template = PromptTemplate(
            input_variables=["error_log"],
            template="""### Instruction:
You are a senior automation test engineer.

Analyze the test error log and respond with ONLY valid JSON.
No markdown code blocks.
No extra text before or after.
No explanations.
Start directly with {{ and end with }}

REQUIRED JSON SCHEMA (must include all fields):
{{
  "root_cause": "short reason",
  "solution": "exact code or steps",
  "code": "sample code snippet",
  "confidence": 0.0
}}

### Input:
{error_log}

### Response:
{{
"""
        )
    
    def _get_client(self):
        """Initialize or get the Gradio client"""
        if not self._client_initialized or self.client is None:
            try:
                logger.info(f"Initializing Gradio client for Space: {self.space_name}")
                # For private Spaces, pass the token
                self.client = Client(
                    self.space_name,
                    hf_token=self.hf_token
                )
                self._client_initialized = True
                logger.info("Gradio client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Gradio client: {e}")
                raise
        return self.client
    
    def _call_huggingface_api(self, prompt: str, max_retries: int = 3) -> str:
        """Call Hugging Face Space API using gradio_client with retry logic"""
        for attempt in range(max_retries):
            try:
                logger.info(f"Calling Hugging Face Space API via gradio_client (attempt {attempt + 1}/{max_retries})...")
                client = self._get_client()
                
                # Call the /infer endpoint with generation parameters
                # Parameters: Low temperature (0.1), no sampling (deterministic), max tokens
                # Note: These parameters may not be supported by all Spaces
                try:
                    result = client.predict(
                        prompt,
                        api_name="/infer",
                        # Try to pass generation parameters for JSON-only output
                        # temperature=0.1,  # Low temperature for deterministic output
                        # do_sample=False,  # No sampling (greedy decoding)
                        # max_new_tokens=512,  # Maximum tokens for JSON response
                    )
                except TypeError:
                    # If additional parameters aren't supported, call without them
                    # The prompt structure (hard schema + response anchor) will guide JSON output
                    result = client.predict(
                        prompt,
                        api_name="/infer"
                    )
                
                # The API returns a string directly according to the documentation
                if isinstance(result, str):
                    return result
                else:
                    # Fallback: convert to string if it's not already
                    return str(result)
                    
            except Exception as e:
                error_msg = str(e)
                error_type = type(e).__name__
                logger.error(f"API call failed (attempt {attempt + 1}/{max_retries}): {error_type}: {error_msg}")
                print(f" API call failed (attempt {attempt + 1}/{max_retries}): {error_type}: {error_msg}")
                
                # Check if it's a loading error (Space might be starting)
                if "loading" in error_msg.lower() or "503" in error_msg or attempt < max_retries - 1:
                    wait_time = 10 * (attempt + 1)  # Exponential backoff
                    logger.warning(f"Space might be loading, waiting {wait_time} seconds before retry...")
                    print(f"⏳ Waiting {wait_time} seconds before retry...")
                    time.sleep(wait_time)
                    # Reset client to force reconnection
                    self.client = None
                    self._client_initialized = False
                    continue
                else:
                    # If it's the last attempt or not a loading error, raise
                    if attempt == max_retries - 1:
                        final_error = f"Failed to get response from Hugging Face Space API after {max_retries} attempts: {error_msg}"
                        logger.error(final_error)
                        print(f" {final_error}")
                        raise Exception(final_error)
                    time.sleep(5)
        
        final_error = "Failed to get response from Hugging Face Space API after all retries"
        logger.error(final_error)
        print(f" {final_error}")
        raise Exception(final_error)
    
    def _clean_test_log(self, test_log: str) -> str:
        """
        Clean test log by removing verbose output
        
        Removes:
        - Verbose pytest output
        - Dependency installation messages
        - Unnecessary stack trace details
        """
        if not test_log:
            return test_log
        
        lines = test_log.split('\n')
        cleaned_lines = []
        
        # Patterns to exclude (case-insensitive)
        exclude_patterns = [
            r'requirement already satisfied',
            r'downloading\s+',
            r'collecting\s+',
            r'installing\s+',
            r'platform\s+',
            r'using cached',
            r'^\s*$',  # Empty lines
        ]
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Skip empty lines
            if not line_lower:
                continue
            
            # Always keep error markers and important test info
            if any(marker in line_lower for marker in ['error', 'failed', 'assertion', 'exception', 'traceback', 'test_']):
                cleaned_lines.append(line)
                continue
            
            # Check if line matches any exclude pattern
            should_exclude = False
            for pattern in exclude_patterns:
                if re.search(pattern, line_lower):
                    should_exclude = True
                    break
            
            # If not excluded, keep the line
            if not should_exclude:
                cleaned_lines.append(line)
        
        cleaned_log = '\n'.join(cleaned_lines)
        
        # Log if we removed significant content
        original_length = len(test_log)
        cleaned_length = len(cleaned_log)
        if cleaned_length < original_length * 0.7:  # If we removed more than 30%
            logger.info(f"Cleaned test log: reduced from {original_length} to {cleaned_length} characters ({original_length - cleaned_length} removed)")
        
        return cleaned_log if cleaned_log.strip() else test_log  # Return original if cleaned is empty
    
    def _parse_json_response(self, response_text: str, prompt: str = None) -> Dict:
        """
        Parse JSON from LLM response text.
        Handles prompt echo, markdown wrapping, and extracts clean JSON.
        
        Args:
            response_text: Raw response from LLM
            prompt: Original prompt (optional, used to detect and remove prompt echo)
        """
        if not response_text:
            return None
        
        # Step 1: Remove prompt echo if present (handles return_full_text=True case)
        if prompt:
            # Remove the prompt if it appears at the start
            prompt_lines = prompt.strip().split('\n')
            response_lines = response_text.strip().split('\n')
            
            # Check if response starts with prompt
            if len(response_lines) > len(prompt_lines):
                response_start = '\n'.join(response_lines[:len(prompt_lines)])
                if prompt.strip() in response_start:
                    # Remove prompt from response
                    response_text = '\n'.join(response_lines[len(prompt_lines):])
                    logger.info("Removed prompt echo from response")
        
        # Step 2: Try to extract JSON from response
        response_text = response_text.strip()
        
        # Remove markdown code blocks if present
        if "```json" in response_text:
            response_text = re.sub(r'```json\s*', '', response_text, count=1)
            response_text = re.sub(r'```\s*$', '', response_text, flags=re.MULTILINE)
        elif "```" in response_text:
            response_text = re.sub(r'```[a-z]*\s*', '', response_text, count=1)
            response_text = re.sub(r'```\s*$', '', response_text, flags=re.MULTILINE)
        
        # Step 3: Find JSON object (handle response anchor - start with {)
        # Look for the first { that starts a JSON object
        json_start = response_text.find('{')
        if json_start != -1:
            response_text = response_text[json_start:]
            
            # Find matching closing brace (handle nested objects)
            brace_count = 0
            json_end = -1
            for i, char in enumerate(response_text):
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        json_end = i + 1
                        break
            
            if json_end != -1:
                response_text = response_text[:json_end]
        
        # Step 4: Clean up common issues
        # Remove trailing commas before closing brace
        response_text = re.sub(r',\s*}', '}', response_text)
        response_text = re.sub(r',\s*]', ']', response_text)
        
        # Step 5: Parse JSON
        try:
            parsed_json = json.loads(response_text)
            
            # Validate schema has required fields
            required_fields = ["root_cause", "solution", "code", "confidence"]
            missing_fields = [field for field in required_fields if field not in parsed_json]
            if missing_fields:
                logger.warning(f"JSON missing required fields: {missing_fields}")
            
            return parsed_json
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON response: {e}")
            logger.warning(f"Response text (first 500 chars): {response_text[:500]}")
            # Try one more time with more aggressive cleaning
            try:
                # Remove any text before first {
                json_start = response_text.find('{')
                if json_start > 0:
                    response_text = response_text[json_start:]
                # Try to extract just the JSON part more aggressively
                json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', response_text, re.DOTALL)
                if json_match:
                    response_text = json_match.group(0)
                    parsed_json = json.loads(response_text)
                    logger.info("Successfully parsed JSON after aggressive cleaning")
                    return parsed_json
            except:
                pass
            return None
    
    def get_suggestion(self, error_message: str, test_log: Optional[str] = None, 
                      test_name: Optional[str] = None, error_type: Optional[str] = None,
                      stack_trace: Optional[str] = None, error_messages: Optional[List] = None) -> Dict:
        """
        Get AI suggestion from automation test error
        
        Args:
            error_message: Main error message from test failure
            test_log: Full test execution log (optional)
            test_name: Name of the test that failed (optional)
            error_type: Type of error (e.g., AssertionError, TimeoutException) (optional)
            stack_trace: Stack trace from the error (optional)
            error_messages: List of error messages (optional)
        
        Returns:
            Dictionary with suggestion and interaction details
        """
        # Force output to stdout immediately
        import sys
        sys.stdout.write("\n" + "=" * 80 + "\n")
        sys.stdout.write(" AUTOMATION AI SERVICE - get_suggestion() called\n")
        sys.stdout.write("=" * 80 + "\n")
        sys.stdout.flush()
        
        total_start = time.time()
        try:
            # Simple validation
            if not error_message or not isinstance(error_message, str):
                logger.error(" ERROR: error_message is empty or not a string!")
                return {
                    "suggestion": "Error: error_message is required and must be a non-empty string.",
                    "error": "Invalid error_message parameter"
                }
            
            # Clean test_log if provided
            cleaned_test_log = ""
            if test_log:
                cleaned_test_log = self._clean_test_log(test_log)
            
            # Extract actual test details from error_messages if available (prioritize actual test details over wrapper)
            actual_test_name = test_name
            actual_error_type = error_type
            actual_error_message = error_message
            actual_file_path = None
            actual_error_line = None
            
            # If error_messages contains dictionaries with test details, extract the first one
            if error_messages and len(error_messages) > 0:
                for err in error_messages:
                    if isinstance(err, dict):
                        # Extract actual test details from the error dictionary
                        if 'test_name' in err:
                            actual_test_name = err.get('test_name') or actual_test_name
                        if 'error_type' in err:
                            actual_error_type = err.get('error_type') or actual_error_type
                        if 'error_message' in err:
                            # Use the actual error message from the error dictionary
                            err_msg = err.get('error_message', '')
                            if err_msg:
                                actual_error_message = err_msg
                        if 'file_path' in err:
                            actual_file_path = err.get('file_path') or actual_file_path
                        if 'error_line' in err:
                            actual_error_line = err.get('error_line') or actual_error_line
                        if 'filepath' in err:
                            actual_file_path = err.get('filepath') or actual_file_path
                        if 'errorline' in err:
                            actual_error_line = err.get('errorline') or actual_error_line
                        if actual_test_name and actual_error_type and actual_error_message:
                            break  # Use first error message with complete details
            
            # Combine all error information into a single error_log string
            # Send exact test_name, error_type, error_message, file_path, error_line (actual details, not wrapper)
            error_log_parts = []
            
            if actual_test_name:
                error_log_parts.append(f"TEST NAME: {actual_test_name}")
            
            if actual_error_type:
                error_log_parts.append(f"ERROR TYPE: {actual_error_type}")
            
            if actual_error_message:
                error_log_parts.append(f"ERROR MESSAGE: {actual_error_message}")
            
            if actual_file_path:
                error_log_parts.append(f"FILE PATH: {actual_file_path}")
            
            if actual_error_line:
                error_log_parts.append(f"ERROR LINE: {actual_error_line}")
            
            if stack_trace:
                error_log_parts.append(f"\nSTACK TRACE:\n{stack_trace[:2000]}")
            
            if cleaned_test_log:
                error_log_parts.append(f"\nTEST LOG:\n{cleaned_test_log[:2000]}")
            
            # Combine all parts into a single error_log string
            combined_error_log = "\n".join(error_log_parts)
            
            # Use LangChain PromptTemplate to format prompt with combined error_log (requests JSON output)
            # The template uses {error_log} placeholder which is replaced with combined_error_log
            prompt = self.prompt_template.format(error_log=combined_error_log)
            
            # Print ENTIRE PROMPT in terminal (console) - clearly visible
            print("\n" + "=" * 80)
            print(" AUTOMATION AI SERVICE - COMPLETE PROMPT SENT TO AI")
            print("=" * 80)
            print(prompt)
            print("=" * 80)
            print(f" Prompt Length: {len(prompt)} characters")
            print(f" Error Log Length: {len(combined_error_log)} characters")
            print("=" * 80 + "\n")
            
            # Also log ENTIRE PROMPT to logger (visible in terminal logs)
            logger.info("\n" + "=" * 80)
            logger.info(" AUTOMATION AI SERVICE - COMPLETE PROMPT SENT TO AI")
            logger.info("=" * 80)
            # Log prompt in chunks to avoid truncation
            prompt_lines = prompt.split('\n')
            for line in prompt_lines:
                logger.info(line)
            logger.info("=" * 80)
            logger.info(f" Prompt Length: {len(prompt)} characters")
            logger.info(f" Error Log Length: {len(combined_error_log)} characters")
            logger.info("=" * 80 + "\n")
            
            # Log API info
            logger.info(f"\n Calling Hugging Face Space API:")
            logger.info(f"   Space: {self.space_name}")
            logger.info(f"   Test Name: {test_name or 'N/A'}")
            logger.info(f"   Error Type: {error_type or 'N/A'}")
            logger.info(f"   Starting API call...\n")
            
            # Print API info
            print(f"\n Calling Hugging Face Space API:")
            print(f"   Space: {self.space_name}")
            print(f"   Test Name: {test_name or 'N/A'}")
            print(f"   Error Type: {error_type or 'N/A'}")
            print(f"   Starting API call...\n")
            
            generation_start = time.time()
            
            # Call Hugging Face Space API
            raw_response = self._call_huggingface_api(prompt)
            
            generation_time = time.time() - generation_start
            logger.info(f" API call completed in {generation_time:.2f} seconds\n")
            print(f" API call completed in {generation_time:.2f} seconds\n")
            
            # Parse JSON from response (pass prompt to handle prompt echo)
            json_data = self._parse_json_response(raw_response, prompt=prompt)
            json_response_str = json.dumps(json_data, indent=2) if json_data else None
            
            # Extract only JSON response part for UI display (from "### Response:" onwards)
            # This ensures UI shows only JSON, not the full prompt
            if json_response_str:
                # Show only the JSON part with "### Response:" header
                suggestion = f"### Response:\n{json_response_str}"
                logger.info("Successfully parsed JSON response - showing JSON only in suggestion")
            else:
                # Fallback: extract JSON part from raw response
                raw_response_trimmed = raw_response.strip()
                # Try to find "### Response:" marker
                response_marker = "### Response:"
                if response_marker in raw_response_trimmed:
                    response_start = raw_response_trimmed.find(response_marker)
                    suggestion = raw_response_trimmed[response_start:].strip()
                    logger.info("Extracted response part from raw response (marker found)")
                else:
                    # Last resort: use raw response
                    suggestion = raw_response_trimmed
                    logger.warning("JSON parsing failed, using raw response as fallback")
                    json_response_str = raw_response
            
            total_time = time.time() - total_start
            
            # ============================================
            # LOG OUTPUT FOR AUTOMATION AI SERVICE
            # ============================================
            logger.info("\n" + "=" * 80)
            logger.info(" AUTOMATION AI SERVICE - REQUEST DETAILS")
            logger.info("=" * 80)
            
            # Log ERROR MESSAGE
            logger.info("\n ERROR MESSAGE (Sent to AI):")
            logger.info("-" * 80)
            logger.info(error_message[:500] + "..." if len(error_message) > 500 else error_message)
            logger.info("-" * 80)
            
            if test_name:
                logger.info(f"\n TEST NAME: {test_name}")
            if error_type:
                logger.info(f" ERROR TYPE: {error_type}")
            
            # Force output to stdout immediately (unbuffered)
            import sys
            sys.stdout.write("\n" + "=" * 80 + "\n")
            sys.stdout.write(" AUTOMATION AI SERVICE - REQUEST DETAILS\n")
            sys.stdout.write("=" * 80 + "\n")
            sys.stdout.write("\n ERROR MESSAGE (Sent to AI):\n")
            sys.stdout.write("-" * 80 + "\n")
            sys.stdout.write(error_message[:500] + "..." if len(error_message) > 500 else error_message)
            sys.stdout.write("\n" + "-" * 80 + "\n")
            if test_name:
                sys.stdout.write(f"\n TEST NAME: {test_name}\n")
            if error_type:
                sys.stdout.write(f" ERROR TYPE: {error_type}\n")
            sys.stdout.write("\n SUGGESTION (Final):\n")
            sys.stdout.write("-" * 80 + "\n")
            sys.stdout.write(suggestion + "\n")
            sys.stdout.write("-" * 80 + "\n")
            sys.stdout.write(f"Length: {len(suggestion)} characters\n")
            sys.stdout.write(f"Total processing time: {total_time:.2f} seconds\n")
            sys.stdout.write("=" * 80 + "\n\n")
            sys.stdout.flush()
            
            # Log SUGGESTION from AI
            logger.info("\n SUGGESTION (Final):")
            logger.info("-" * 80)
            # Log suggestion in chunks to avoid truncation
            suggestion_lines = suggestion.split('\n')
            for line in suggestion_lines:
                logger.info(line)
            logger.info("-" * 80)
            logger.info(f"Length: {len(suggestion)} characters")
            logger.info(f"Total processing time: {total_time:.2f} seconds")
            logger.info("=" * 80 + "\n")
            
            # Log interaction
            logger.info("=" * 60)
            logger.info("AUTOMATION AI SERVICE - DevOpsDeepSeek (Hugging Face Space)")
            logger.info("=" * 60)
            logger.info(f"Test Name: {test_name or 'N/A'}")
            logger.info(f"Error Type: {error_type or 'N/A'}")
            logger.info(f"Error Message Length: {len(error_message)}")
            logger.info(f"Error Message (first 500 chars): {error_message[:500]}")
            logger.info(f"JSON Response Parsed: {json_data is not None}")
            logger.info(f"Suggestion Length: {len(suggestion)}")
            logger.info(f"Suggestion (first 500 chars): {suggestion[:500]}...")
            logger.info(f"Total processing time: {total_time:.2f} seconds")
            logger.info("=" * 60)
            
            return {
                "suggestion": suggestion.strip(),  # JSON response with "### Response:" header
                "prompt_sent": prompt,
                "raw_response": json_response_str if json_response_str else raw_response,  # Store JSON response as string
                "json_response": json_data,  # Store parsed JSON object
                "model_used": self.space_name,
                "error_message": error_message,
                "source": "ai",
                "processing_time": total_time
            }
            
        except Exception as e:
            logger.error(f"Error generating suggestion: {e}")
            return {
                "suggestion": f"Error generating suggestion: {str(e)}",
                "error": str(e),
                "source": "ai"
            }


# Global instance
_automation_ai_service_instance = None

def get_automation_ai_service() -> AutomationAIService:
    """Get or create automation AI service instance"""
    global _automation_ai_service_instance
    if _automation_ai_service_instance is None:
        _automation_ai_service_instance = AutomationAIService()
    return _automation_ai_service_instance

