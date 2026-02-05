"""
Feedback Template Manager for FeedbackFuzz

Provides structured, actionable feedback templates based on error categories
to improve LLM constraint-solving efficiency.
"""

from typing import Dict, List, Optional
import sys
from pathlib import Path

# Handle relative imports
if __name__ != "__main__":
    from feedbackfuzz.core.error_classifier import ErrorCategory, ErrorInfo
else:
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from core.error_classifier import ErrorCategory, ErrorInfo


class FeedbackTemplateManager:
    """
    Manages feedback templates for different error categories.
    Provides actionable hints to guide LLM toward correct solutions.
    """
    
    def __init__(self):
        self.templates = self._initialize_templates()
    
    def _initialize_templates(self) -> Dict[ErrorCategory, Dict[str, str]]:
        """Initialize feedback templates for each error category"""
        return {
            ErrorCategory.SYNTAX: {
                "analysis": "The test case contains **syntax errors** that prevent parsing.",
                "hints": """
**Common Syntax Issues:**
- Missing or extra punctuation (semicolons, braces, parentheses)
- Incorrect statement structure
- Malformed expressions
- Unterminated strings or comments

**Action Required:**
1. Review the error location carefully
2. Check for missing/extra punctuation around the error line
3. Ensure all statements follow the language syntax rules
4. Verify string literals and comments are properly closed
""",
                "template": """
⚠️ **SYNTAX ERROR DETECTED**

**Error Details:**
{error_details}

**Analysis:**
The test case contains syntax errors that prevent the program from being parsed correctly.

**Specific Issue:**
At {location}, the parser encountered: {error_message}

**Actionable Hints:**
1. Check for missing or extra punctuation (semicolons, braces, parentheses) near line {line}
2. Verify that all statements follow proper {language} syntax
3. Ensure strings are properly quoted and terminated
4. Look for unmatched brackets or parentheses

**What to do next:**
Please provide a corrected test case that:
- Fixes the syntax error at the indicated location
- Still attempts to reach the target uncovered source location
- Maintains the overall structure needed to satisfy the constraint
"""
            },
            
            ErrorCategory.TYPE: {
                "analysis": "The test case has **type-related errors** (type mismatches, undeclared variables, etc.).",
                "hints": """
**Common Type Issues:**
- Using undeclared variables or functions
- Type mismatches in assignments or function calls
- Missing function/variable declarations
- Incorrect function signatures

**Action Required:**
1. Verify all variables and functions are declared before use
2. Check type compatibility in assignments and function calls
3. Ensure function signatures match their usage
4. Review variable scopes and visibility
""",
                "template": """
⚠️ **TYPE ERROR DETECTED**

**Error Details:**
{error_details}

**Analysis:**
The test case has type-related issues that prevent compilation.

**Specific Issue:**
At {location}: {error_message}

**Actionable Hints:**
1. Verify that '{symbol}' is declared before use (if undeclared)
2. Check type compatibility - ensure types match in assignments/calls
3. Review function signatures and ensure arguments match parameters
4. Consider variable scope - is '{symbol}' accessible at this location?

**What to do next:**
Please provide a corrected test case that:
- Resolves the type error (add declarations, fix type mismatches)
- Uses correct types consistent with the target function's requirements
- Still aims to reach the target uncovered source location
"""
            },
            
            ErrorCategory.SEMANTIC: {
                "analysis": "The test case has **semantic/logical errors** (constraint violations, runtime issues).",
                "hints": """
**Common Semantic Issues:**
- Constraint violations (preconditions not met)
- Logical inconsistencies
- Runtime errors (division by zero, null pointers)
- Unreachable code patterns

**Action Required:**
1. Review the constraints and preconditions for the target function
2. Ensure logical consistency in the test case
3. Avoid patterns that lead to runtime errors
4. Consider the execution flow and reachability
""",
                "template": """
⚠️ **SEMANTIC ERROR DETECTED**

**Error Details:**
{error_details}

**Analysis:**
The test case has semantic/logical issues that violate constraints or cause runtime problems.

**Specific Issue:**
At {location}: {error_message}

**Actionable Hints:**
1. Review the function's **preconditions** - what constraints must be satisfied?
2. Check for logical inconsistencies (e.g., contradictory conditions)
3. Ensure the test case doesn't trigger runtime errors (div by zero, null deref)
4. Verify that the execution path can actually reach the target location

**Constraint Checklist:**
- Are all preconditions for the target function satisfied?
- Do variable values make logical sense in the context?
- Is the execution path actually reachable?

**What to do next:**
Please provide a corrected test case that:
- Satisfies all necessary constraints and preconditions
- Maintains logical consistency throughout execution
- Can successfully reach the target uncovered source location
"""
            },
            
            ErrorCategory.UNKNOWN: {
                "analysis": "An error occurred, but the category could not be determined.",
                "hints": "Please review the full error message and adjust your test case accordingly.",
                "template": """
⚠️ **ERROR DETECTED**

**Error Details:**
{error_details}

**Analysis:**
The test case produced an error. Please carefully review the error message below.

**Error Message:**
{error_message}

**What to do next:**
Please analyze the error message and provide a corrected test case that:
- Addresses the issue described in the error
- Still attempts to reach the target uncovered source location
"""
            }
        }
    
    def generate_feedback(
        self,
        error_info: ErrorInfo,
        additional_context: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Generate structured feedback based on error category
        
        Args:
            error_info: Classified error information
            additional_context: Optional context (language, target location, etc.)
            
        Returns:
            Formatted feedback string with actionable hints
        """
        category = error_info.category
        template = self.templates[category]["template"]
        
        # Prepare context variables
        context = additional_context or {}
        
        # Extract symbol name from error message if possible
        symbol = self._extract_symbol(error_info.raw_message)
        
        # Format location string
        location = "unknown location"
        if error_info.file_path and error_info.line_number:
            location = f"{error_info.file_path}:{error_info.line_number}"
            if error_info.column_number:
                location += f":{error_info.column_number}"
        
        # Prepare format variables
        format_vars = {
            "error_details": error_info.raw_message,
            "location": location,
            "error_message": error_info.raw_message,
            "line": error_info.line_number or "N/A",
            "symbol": symbol or "[unknown symbol]",
            "language": context.get("language", "the target language"),
        }
        
        # Add context variables that don't conflict
        for key, value in context.items():
            if key not in format_vars:
                format_vars[key] = value
        
        # Fill template
        feedback = template.format(**format_vars)
        
        return feedback
    
    def generate_batch_feedback(
        self,
        error_infos: List[ErrorInfo],
        additional_context: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Generate feedback for multiple errors, grouped by category
        
        Args:
            error_infos: List of classified errors
            additional_context: Optional context
            
        Returns:
            Combined feedback addressing all error categories
        """
        if not error_infos:
            return "No errors detected. The test case compiled successfully but did not reach the target location."
        
        # Group errors by category
        errors_by_category: Dict[ErrorCategory, List[ErrorInfo]] = {}
        for error_info in error_infos:
            if error_info.category not in errors_by_category:
                errors_by_category[error_info.category] = []
            errors_by_category[error_info.category].append(error_info)
        
        # Generate feedback for each category
        feedbacks = []
        for category in [ErrorCategory.SYNTAX, ErrorCategory.TYPE, ErrorCategory.SEMANTIC, ErrorCategory.UNKNOWN]:
            if category in errors_by_category:
                errors = errors_by_category[category]
                feedbacks.append(f"## {category.value.upper()} ERRORS ({len(errors)} found)\n")
                
                # For multiple errors, show first 3 with full detail
                for i, error_info in enumerate(errors[:3]):
                    feedback = self.generate_feedback(error_info, additional_context)
                    feedbacks.append(feedback)
                    if i < len(errors[:3]) - 1:
                        feedbacks.append("\n---\n")
                
                if len(errors) > 3:
                    feedbacks.append(f"\n*... and {len(errors) - 3} more {category.value} errors*\n")
        
        return "\n\n".join(feedbacks)
    
    def _extract_symbol(self, error_message: str) -> Optional[str]:
        """Extract symbol name from error message"""
        import re
        
        # Common patterns for symbol extraction
        patterns = [
            r"'([^']+)'",  # Single quotes
            r'"([^"]+)"',  # Double quotes
            r'`([^`]+)`',  # Backticks
        ]
        
        for pattern in patterns:
            match = re.search(pattern, error_message)
            if match:
                return match.group(1)
        
        return None
    
    def get_category_hints(self, category: ErrorCategory) -> str:
        """Get general hints for a specific error category"""
        return self.templates[category]["hints"]


# Example usage
if __name__ == "__main__":
    from core.error_classifier import ErrorClassifier
    
    classifier = ErrorClassifier()
    template_mgr = FeedbackTemplateManager()
    
    test_error = "test.php:10:5: syntax error, unexpected ';', expecting ')'"
    error_info = classifier.classify(test_error)
    
    print("Testing Feedback Template Manager:\n")
    print("=" * 70)
    feedback = template_mgr.generate_feedback(
        error_info,
        {"language": "PHP", "target": "line 15"}
    )
    print(feedback)
    print("=" * 70)
