"""
Docker AI Service - DevOpsDeepSeek Model
AI service specifically for docker-deploy suggestions
Uses error messages as input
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

class DockerAIService:
    """AI Service for docker-deploy using DevOpsDeepSeek model via Hugging Face Space"""
    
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
You are a senior Docker deployment engineer.

Analyze the Docker error log and respond with ONLY valid JSON.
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
            
            # Clean NaN values from parsed JSON (handles confidence field that might be nan)
            import math
            def clean_nan(obj):
                if isinstance(obj, dict):
                    return {key: clean_nan(value) for key, value in obj.items()}
                elif isinstance(obj, list):
                    return [clean_nan(item) for item in obj]
                elif isinstance(obj, float):
                    if math.isnan(obj) or math.isinf(obj):
                        return None  # Replace NaN/Inf with None
                    return obj
                return obj
            
            parsed_json = clean_nan(parsed_json)
            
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
    
    def get_suggestion(self, error_message: str) -> Dict:
        """
        Get AI suggestion from error message (for docker-deploy)
        Uses Hugging Face Space API
    
        Args:
            error_message: Error message from docker deployment
        
        Returns:
            Dictionary with suggestion and interaction details
        """
        total_start = time.time()
        # Initialize prompt to None at the start (will be set below)
        prompt = None
        try:
            # Simple validation
            if not error_message or not isinstance(error_message, str):
                logger.error(" ERROR: error_message is empty or not a string!")
                return {
                    "suggestion": "Error: error_message is required and must be a non-empty string.",
                    "error": "Invalid error_message parameter",
                    "prompt_sent": ""
                }
            
            # Use LangChain PromptTemplate to format prompt with error_message (requests JSON output)
            # The template uses {error_log} placeholder which is replaced with error_message
            prompt = self.prompt_template.format(error_log=error_message)
            
            # Ensure prompt is not None or empty
            if not prompt or not prompt.strip():
                logger.error(" ERROR: Generated prompt is empty or None!")
                return {
                    "suggestion": "Error: Failed to generate prompt from template.",
                    "error": "Prompt generation failed",
                    "prompt_sent": ""
                }
            
            # Print ENTIRE PROMPT in terminal (console) - clearly visible
            print("\n" + "=" * 100)
            print(" DOCKER AI SERVICE - COMPLETE PROMPT SENT TO AI")
            print("=" * 100)
            print(prompt)
            print("=" * 100)
            print(f" Prompt Length: {len(prompt)} characters")
            print(f" Error Message Length: {len(error_message)} characters")
            print("=" * 100 + "\n")
            
            # Also log ENTIRE PROMPT to logger (visible in terminal logs)
            logger.info("\n" + "=" * 100)
            logger.info(" DOCKER AI SERVICE - COMPLETE PROMPT SENT TO AI")
            logger.info("=" * 100)
            # Log prompt in chunks to avoid truncation
            prompt_lines = prompt.split('\n')
            for line in prompt_lines:
                logger.info(line)
            logger.info("=" * 100)
            logger.info(f" Prompt Length: {len(prompt)} characters")
            logger.info(f" Error Message Length: {len(error_message)} characters")
            logger.info("=" * 100 + "\n")
            
            # Print API info
            print(f"\n Calling Hugging Face Space API:")
            print(f"   Space: {self.space_name}")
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
            # PRINT OUTPUT FOR DOCKER AI SERVICE
            # ============================================
            print("\n" + "=" * 80)
            print(" DOCKER AI SERVICE - REQUEST DETAILS")
            print("=" * 80)
            
            # Print ERROR MESSAGE
            print("\n ERROR MESSAGE (Sent to AI):")
            print("-" * 80)
            print(error_message[:500] + "..." if len(error_message) > 500 else error_message)
            print("-" * 80)
            
            # Print JSON RESPONSE from AI
            print("\n JSON RESPONSE (Raw):")
            print("-" * 80)
            print(json_response_str if json_response_str else "No JSON response")
            print("-" * 80)
            
            # Print SUGGESTION from AI (formatted text)
            print("\n SUGGESTION (Formatted Text):")
            print("-" * 80)
            print(suggestion)
            print("-" * 80)
            print(f"Length: {len(suggestion)} characters")
            print(f"Total processing time: {total_time:.2f} seconds")
            print("=" * 80 + "\n")
            
            # Log interaction
            logger.info("=" * 60)
            logger.info("DOCKER AI SERVICE - DevOpsDeepSeek (Hugging Face Space)")
            logger.info("=" * 60)
            logger.info(f"Error Message Length: {len(error_message)}")
            logger.info(f"Error Message (first 500 chars): {error_message[:500]}")
            logger.info(f"JSON Response Parsed: {json_data is not None}")
            logger.info(f"Suggestion Length: {len(suggestion)}")
            logger.info(f"Suggestion (first 500 chars): {suggestion[:500]}...")
            logger.info(f"Total processing time: {total_time:.2f} seconds")
            logger.info("=" * 60)
            
            # Ensure prompt is included in return (should always be set at this point)
            if prompt is None:
                logger.error(" CRITICAL: prompt is None when returning result!")
                # Try to regenerate prompt as fallback
                try:
                    prompt = self.prompt_template.format(error_log=error_message)
                except Exception as prompt_error:
                    logger.error(f" Failed to regenerate prompt: {prompt_error}")
                    prompt = ""
            
            return {
                "suggestion": suggestion.strip(),  # JSON response with "### Response:" header
                "prompt_sent": prompt if prompt else "",  # Ensure it's always a string
                "raw_response": json_response_str if json_response_str else raw_response,  # Store JSON response as string
                "json_response": json_data,  # Store parsed JSON object
                "model_used": self.space_name,
                "error_message": error_message,
                "source": "ai",
                "processing_time": total_time
            }
            
        except Exception as e:
            logger.error(f"Error generating suggestion: {e}")
            # Try to get prompt if it was created before exception
            prompt = None
            try:
                if error_message:
                    prompt = self.prompt_template.format(error_log=error_message)
            except:
                pass
            
            return {
                "suggestion": f"Error generating suggestion: {str(e)}",
                "error": str(e),
                "source": "ai",
                "prompt_sent": prompt if prompt else ""
            }
    


# Global instance
_docker_ai_service_instance = None

def get_docker_ai_service() -> DockerAIService:
    """Get or create docker AI service instance"""
    global _docker_ai_service_instance
    if _docker_ai_service_instance is None:
        _docker_ai_service_instance = DockerAIService()
    return _docker_ai_service_instance

def reset_docker_ai_service():
    """Reset the global docker AI service instance (useful for testing or after code changes)"""
    global _docker_ai_service_instance
    _docker_ai_service_instance = None