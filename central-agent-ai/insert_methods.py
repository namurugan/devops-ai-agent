"""Script to insert missing methods into build_ai_service.py"""

with open('build_ai_service.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find where to insert (after _get_client, before _call_huggingface_api)
insert_index = None
for i, line in enumerate(lines):
    if 'def _call_huggingface_api' in line:
        insert_index = i
        break

if insert_index is None:
    print("ERROR: Could not find _call_huggingface_api method")
    exit(1)

# Methods to insert
methods_code = '''    def _extract_suggestions_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Fallback: Extract suggestions from text response when JSON parsing fails.
        Tries to find numbered suggestions and extract file paths, code changes, etc.
        """
        suggestions = []
        
        # Pattern to match numbered items: 1., 2., etc. followed by content
        numbered_pattern = r'(?:^|\\n)\\s*(\\d+)[\\.\\)]\\s+(.+?)(?=(?:^|\\n)\\s*\\d+[\\.\\)]\\s+|$)'
        matches = re.findall(numbered_pattern, text, re.MULTILINE | re.DOTALL)
        
        if not matches:
            # Try alternative patterns
            numbered_pattern = r'(?:^|\\n)\\s*(\\d+)[\\.\\)]\\s+(.+?)(?=\\n\\n|\\n\\s*\\d+[\\.\\)]|$)'
            matches = re.findall(numbered_pattern, text, re.MULTILINE | re.DOTALL)
        
        if matches:
            for idx, (number, content) in enumerate(matches):
                content = content.strip()
                if not content or len(content) < 10:
                    continue
                
                # Calculate confidence score: first suggestion gets highest, decreasing
                confidence = max(0.5, 0.95 - (idx * 0.1))
                
                # Try to extract file path from content
                file_path = None
                file_patterns = [
                    r'file[:\\s]+([^\\s\\n]+\\.(?:py|jsx|js))',
                    r'([^\\s\\n]+\\.(?:py|jsx|js))',
                    r'path[:\\s]+([^\\s\\n]+)',
                ]
                for pattern in file_patterns:
                    match = re.search(pattern, content, re.IGNORECASE)
                    if match:
                        file_path = match.group(1)
                        break
                
                # Try to extract line number
                line_number = None
                line_patterns = [
                    r'line\\s+(\\d+)',
                    r'line\\s+number\\s+(\\d+)',
                    r'at\\s+line\\s+(\\d+)',
                ]
                for pattern in line_patterns:
                    match = re.search(pattern, content, re.IGNORECASE)
                    if match:
                        line_number = int(match.group(1))
                        break
                
                # Try to extract code blocks
                old_code = None
                new_code = None
                code_block_pattern = r'```(?:python|py)?\\n?(.*?)```'
                code_blocks = re.findall(code_block_pattern, content, re.DOTALL)
                if code_blocks:
                    if len(code_blocks) >= 2:
                        old_code = code_blocks[0].strip()
                        new_code = code_blocks[1].strip()
                    elif len(code_blocks) == 1:
                        new_code = code_blocks[0].strip()
                
                # Determine change type from keywords
                change_type = "modify"
                content_lower = content.lower()
                if "add" in content_lower or "insert" in content_lower or "create" in content_lower:
                    change_type = "add"
                elif "delete" in content_lower or "remove" in content_lower:
                    change_type = "delete"
                elif "replace" in content_lower or "change" in content_lower or "modify" in content_lower:
                    change_type = "modify"
                
                suggestion = {
                    "suggestion": content,
                    "confidence_score": round(confidence, 2),
                    "file_path": file_path,
                    "change_type": change_type,
                    "line_number": line_number,
                    "old_code": old_code,
                    "new_code": new_code
                }
                suggestions.append(suggestion)
        
        return suggestions
    
    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """
        Parse JSON response from LLM, handling cases where JSON might be embedded in text
        Returns parsed JSON or None if parsing fails
        """
        if not response or not isinstance(response, str):
            logger.warning("Empty or invalid response for JSON parsing")
            return None
        
        try:
            # First, try to parse the response directly as JSON
            parsed = json.loads(response)
            logger.info("Successfully parsed JSON directly")
            return parsed
        except json.JSONDecodeError as e:
            logger.debug(f"Direct JSON parse failed: {e}")
            
            # Try to extract JSON from the response if it's embedded in text
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = response[json_start:json_end]
                try:
                    parsed = json.loads(json_str)
                    logger.info("Successfully parsed JSON from extracted text")
                    return parsed
                except json.JSONDecodeError as e2:
                    logger.debug(f"Extracted JSON parse failed: {e2}")
                    # Try to fix common JSON issues - remove trailing commas
                    json_str_fixed = re.sub(r',\\s*}', '}', json_str)
                    json_str_fixed = re.sub(r',\\s*]', ']', json_str_fixed)
                    try:
                        parsed = json.loads(json_str_fixed)
                        logger.info("Successfully parsed JSON after fixing trailing commas")
                        return parsed
                    except json.JSONDecodeError:
                        pass
            
            # Try to find JSON array
            array_start = response.find('[')
            array_end = response.rfind(']') + 1
            
            if array_start != -1 and array_end > array_start:
                json_str = response[array_start:array_end]
                try:
                    parsed = json.loads(json_str)
                    if isinstance(parsed, list):
                        logger.info("Successfully parsed JSON array, wrapped in object")
                        return {"suggestions": parsed}
                except json.JSONDecodeError:
                    pass
            
            logger.warning(f"Failed to parse JSON response from LLM. Response preview: {response[:200]}...")
            return None
    
'''

# Insert the methods
new_lines = lines[:insert_index] + [methods_code + '\n'] + lines[insert_index:]

# Write back
with open('build_ai_service.py', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print(f"Successfully inserted methods at line {insert_index}")

