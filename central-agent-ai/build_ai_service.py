"""
Build AI Service - DevOpsDeepSeek Model
AI service specifically for build-phase suggestions
Uses build_log as input
Calls model via Hugging Face Space API using gradio_client
Uses LangChain PromptTemplate for prompt formatting (JSON output)
"""

import json
import logging
import re
import time
from typing import Dict
from gradio_client import Client
from langchain_core.prompts import PromptTemplate

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BuildAIService:
    """AI Service for build-phase using DevOpsDeepSeek model via Hugging Face Space"""
    
    def __init__(self):
        self.space_name = "namurugan/DevOpsDeepSeek"
        self.hf_token = ""
        self.client = None
        self._client_initialized = False
        
        # Initialize LangChain PromptTemplate for JSON output (like POC)
        # Includes: Hard schema, Response anchor, DeepSeek instruct format
        self.prompt_template = PromptTemplate(
            input_variables=["build_log"],
            template="""### Instruction:
You are a senior frontend build engineer.

Analyze the build log and respond with ONLY valid JSON.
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
{build_log}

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
                logger.warning(f"API call failed (attempt {attempt + 1}/{max_retries}): {error_msg}")
                
                # Check if it's a loading error (Space might be starting)
                if "loading" in error_msg.lower() or "503" in error_msg or attempt < max_retries - 1:
                    wait_time = 10 * (attempt + 1)  # Exponential backoff
                    logger.warning(f"Space might be loading, waiting {wait_time} seconds before retry...")
                    time.sleep(wait_time)
                    # Reset client to force reconnection
                    self.client = None
                    self._client_initialized = False
                    continue
                else:
                    # If it's the last attempt or not a loading error, raise
                    if attempt == max_retries - 1:
                        raise Exception(f"Failed to get response from Hugging Face Space API after {max_retries} attempts: {error_msg}")
                    time.sleep(5)
        
        raise Exception("Failed to get response from Hugging Face Space API after all retries")
    
    def _clean_build_log(self, build_log: str) -> str:
        """
        Clean build log by removing verbose dependency installation messages
        
        Removes:
        - "Requirement already satisfied" lines
        - "Downloading" messages
        - "Installing" progress messages
        - "Collecting" messages
        - Other verbose pip/npm output
        """
        if not build_log:
            return build_log
        
        lines = build_log.split('\n')
        cleaned_lines = []
        
        # Patterns to exclude (case-insensitive) - more aggressive
        exclude_patterns = [
            r'requirement already satisfied',
            r'requirement.*already satisfied',
            r'downloading\s+',
            r'downloaded\s+',
            r'collecting\s+',
            r'already up-to-date',
            r'up to date',
            r'installing\s+[a-z]',  # "installing package" but not "=== Installing Dependencies ==="
            r'installed\s+',
            r'found existing installation',
            r'uninstalling\s+',
            r'successfully uninstalled',
            r'building wheel',
            r'created wheel',
            r'stored in',
            r'from\s+d:\\python\\lib\\site-packages',
            r'from\s+.*\\python\\lib\\site-packages',
            r'from\s+/.*/site-packages',
            r'\(from\s+.*requirements\.txt\)',
            r'\(line\s+\d+\)',
            r'^\s*$',  # Empty lines
        ]
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Skip empty lines
            if not line_lower:
                continue
            
            # Always keep section headers (=== markers)
            if line.strip().startswith('==='):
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
        original_length = len(build_log)
        cleaned_length = len(cleaned_log)
        if cleaned_length < original_length * 0.7:  # If we removed more than 30%
            logger.info(f"Cleaned build log: reduced from {original_length} to {cleaned_length} characters ({original_length - cleaned_length} removed)")
        
        return cleaned_log if cleaned_log.strip() else build_log  # Return original if cleaned is empty
    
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
    
    def _format_json_to_suggestion_text(self, json_data: Dict) -> str:
        """
        Format JSON response into readable text format for backward compatibility.
        This ensures UI and codeExecutor can still use the suggestion field.
        """
        if not json_data:
            return ""
        
        lines = []
        
        # Format root_cause
        root_cause = json_data.get("root_cause", "")
        if root_cause:
            if isinstance(root_cause, list):
                lines.append("Root Cause:")
                for item in root_cause:
                    if isinstance(item, dict):
                        reason = item.get("reason", str(item))
                        component = item.get("component", "")
                        if component:
                            lines.append(f"  - {component}: {reason}")
                        else:
                            lines.append(f"  - {reason}")
                    else:
                        lines.append(f"  - {item}")
                lines.append("")
            else:
                lines.append(f"Root Cause: {root_cause}")
                lines.append("")
        
        # Format solution
        solution = json_data.get("solution", "")
        if solution:
            lines.append(f"Solution: {solution}")
            lines.append("")
        
        # Format code
        code = json_data.get("code", "")
        if code:
            lines.append("Code:")
            lines.append(code)
            lines.append("")
        
        # Format confidence
        confidence = json_data.get("confidence", None)
        if confidence is not None:
            lines.append(f"Confidence: {confidence:.2f}")
        
        return "\n".join(lines).strip()
    
    def get_suggestion(self, build_log: str, build_type: str = "frontend", error_messages: list = None) -> Dict:
        """
        Get AI suggestion from build log (for build-phase)
        Uses Hugging Face Space API
        
        Args:
            build_log: Full build log from build_response['build_log']
            build_type: Type of build (frontend/backend/python)
            error_messages: List of error messages from build_response['errors'] (optional)
        
        Returns:
            Dictionary with suggestion and interaction details
        """
        total_start = time.time()
        try:
            # Simple validation
            if not build_log or not isinstance(build_log, str):
                logger.error("ERROR: build_log is empty or not a string!")
                return {
                    "suggestion": "Error: build_log is required and must be a non-empty string.",
                    "error": "Invalid build_log parameter"
                }
            
            # Clean build_log - remove verbose dependency installation messages
            cleaned_build_log = self._clean_build_log(build_log)
            
            # Format error messages if provided and include in build_log
            if error_messages and len(error_messages) > 0:
                error_lines = []
                for err in error_messages:
                    if isinstance(err, dict):
                        error_lines.append(f"- {err.get('message', str(err))}")
                    else:
                        error_lines.append(f"- {str(err)}")
                error_text = "\n".join(error_lines)
                # Combine build log with error messages for the prompt
                combined_build_log = f"{cleaned_build_log}\n\nERROR MESSAGES:\n{error_text}"
            else:
                combined_build_log = cleaned_build_log
            
            # Use LangChain PromptTemplate to format prompt (requests JSON output)
            prompt = self.prompt_template.format(build_log=combined_build_log)
            
            # Print ENTIRE PROMPT in terminal (central-agent-ai)
            print("\n" + "=" * 80)
            print("BUILD AI SERVICE - COMPLETE PROMPT SENT TO AI")
            print("=" * 80)
            print(prompt)
            print("=" * 80)
            print(f"Prompt Length: {len(prompt)} characters")
            print(f"Cleaned Build Log Length: {len(cleaned_build_log)} characters")
            if error_messages and len(error_messages) > 0:
                print(f"Error Messages Count: {len(error_messages)}")
            print("=" * 80 + "\n")
            
            # Print API info
            print(f"\nCalling Hugging Face Space API:")
            print(f"   Space: {self.space_name}")
            print(f"   Build Type: {build_type}")
            print(f"   Starting API call...\n")
            
            generation_start = time.time()
            
            # Call Hugging Face Space API
            raw_response = self._call_huggingface_api(prompt)
            
            generation_time = time.time() - generation_start
            print(f"API call completed in {generation_time:.2f} seconds\n")
            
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
            # PRINT OUTPUT FOR BUILD AI SERVICE
            # ============================================
            print("\n" + "=" * 80)
            print("BUILD AI SERVICE - REQUEST DETAILS")
            print("=" * 80)
            
            # Print BUILD LOG
            print("\nBUILD LOG (Sent to AI):")
            print("-" * 80)
            print(build_log[:500] + "..." if len(build_log) > 500 else build_log)
            print("-" * 80)
            
            # Print JSON RESPONSE from AI
            print("\nJSON RESPONSE (Raw):")
            print("-" * 80)
            print(json_response_str if json_response_str else "No JSON response")
            print("-" * 80)
            
            # Print SUGGESTION from AI (formatted text)
            print("\nSUGGESTION (Formatted Text):")
            print("-" * 80)
            print(suggestion)
            print("-" * 80)
            print(f"Length: {len(suggestion)} characters")
            print(f"Total processing time: {total_time:.2f} seconds")
            print("=" * 80 + "\n")
            
            # Log interaction
            logger.info("=" * 60)
            logger.info("BUILD AI SERVICE - DevOpsDeepSeek (Hugging Face Space)")
            logger.info("=" * 60)
            logger.info(f"Build Type: {build_type}")
            logger.info(f"Build Log Length: {len(build_log)}")
            logger.info(f"Build Log (first 500 chars): {build_log[:500]}")
            logger.info(f"JSON Response Parsed: {json_data is not None}")
            logger.info(f"Suggestion Length: {len(suggestion)}")
            logger.info(f"Suggestion (first 500 chars): {suggestion[:500]}...")
            logger.info(f"Total processing time: {total_time:.2f} seconds")
            logger.info("=" * 60)
            
            return {
                "suggestion": suggestion.strip(),  # Formatted text for backward compatibility
                "prompt_sent": prompt,
                "raw_response": json_response_str if json_response_str else raw_response,  # Store JSON response as string
                "json_response": json_data,  # Store parsed JSON object
                "model_used": self.space_name,
                "error_message": build_log,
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
_build_ai_service_instance = None

def get_build_ai_service() -> BuildAIService:
    """Get or create build AI service instance"""
    global _build_ai_service_instance
    if _build_ai_service_instance is None:
        _build_ai_service_instance = BuildAIService()
    return _build_ai_service_instance