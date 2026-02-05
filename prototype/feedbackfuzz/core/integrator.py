"""
FeedbackFuzz Integration Module

Extends HLPFuzz's main.py to incorporate structured feedback templates.
This module patches the prompt generation and error feedback mechanisms.
"""

import sys
import re
from pathlib import Path
from typing import Optional, List

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from feedbackfuzz.core.error_classifier import ErrorClassifier, ErrorInfo
from feedbackfuzz.templates.feedback_manager import FeedbackTemplateManager


class FeedbackFuzzIntegrator:
    """
    Integrates FeedbackFuzz's structured feedback with HLPFuzz's constraint solving loop
    """
    
    def __init__(self, target_language: str = "PHP"):
        self.classifier = ErrorClassifier()
        self.template_mgr = FeedbackTemplateManager()
        self.target_language = target_language
        self.iteration_history = []
    
    def enhance_error_feedback(
        self,
        error_output: str,
        iteration_num: int,
        target_src_loc: str
    ) -> str:
        """
        Transform raw compiler/interpreter error into structured feedback
        
        Args:
            error_output: Raw error output from compilation/execution
            iteration_num: Current iteration number
            target_src_loc: Target source location to reach
            
        Returns:
            Enhanced feedback with structured templates
        """
        # Split error output into individual error messages
        error_lines = self._extract_error_messages(error_output)
        
        if not error_lines:
            return self._generate_no_error_feedback(target_src_loc)
        
        # Classify all errors
        error_infos = self.classifier.classify_batch(error_lines)
        
        # Track iteration
        self.iteration_history.append({
            "iteration": iteration_num,
            "errors": error_infos,
            "target": target_src_loc
        })
        
        # Generate structured feedback
        context = {
            "language": self.target_language,
            "target": target_src_loc,
            "iteration": iteration_num
        }
        
        feedback = self.template_mgr.generate_batch_feedback(error_infos, context)
        
        # Add iteration context if this is a retry
        if iteration_num > 1:
            previous_categories = set(e.category for e in self.iteration_history[-2]["errors"])
            current_categories = set(e.category for e in error_infos)
            
            if previous_categories == current_categories:
                feedback += "\n\n⚠️ **Note:** You're encountering similar error types as the previous iteration. Please carefully review the hints above and try a different approach."
        
        return feedback
    
    def _extract_error_messages(self, error_output: str) -> List[str]:
        """
        Extract individual error messages from compiler output
        
        Handles multi-line error outputs and separates distinct errors
        """
        if not error_output or error_output.strip() == "":
            return []
        
        # Common error line patterns
        error_patterns = [
            r'^.*?:\d+:\d+: (error|fatal error|parse error):.*$',
            r'^.*?:\d+: (error|fatal error):.*$',
            r'^Parse error:.*$',
            r'^Fatal error:.*$',
            r'^Error:.*$',
        ]
        
        error_lines = []
        for line in error_output.split('\n'):
            line = line.strip()
            if not line:
                continue
            
            # Check if line matches error pattern
            for pattern in error_patterns:
                if re.match(pattern, line, re.IGNORECASE):
                    error_lines.append(line)
                    break
        
        # If no structured errors found, treat entire output as one error
        if not error_lines and error_output.strip():
            error_lines = [error_output.strip()]
        
        return error_lines
    
    def _generate_no_error_feedback(self, target_src_loc: str) -> str:
        """
        Generate feedback when test case compiles but doesn't reach target
        """
        return f"""
✅ **COMPILATION SUCCESSFUL**

The test case compiled/executed without errors, but **did not reach the target source location**: `{target_src_loc}`

**Analysis:**
This means your test case is syntactically and semantically correct, but the execution path did not trigger the target uncovered line.

**Possible Reasons:**
1. The input doesn't satisfy the conditional branches leading to the target location
2. The program terminates or returns before reaching the target
3. The target is in a different code path than what your input exercises

**What to do next:**
- Review the control flow leading to `{target_src_loc}`
- Identify the conditions/branches that must be satisfied
- Modify your test case to satisfy those conditions
- Consider adding/changing input values to trigger different branches

Please provide a modified test case that will reach `{target_src_loc}`.
"""
    
    def get_iteration_stats(self) -> dict:
        """Get statistics on iterations and error types"""
        if not self.iteration_history:
            return {}
        
        total_iterations = len(self.iteration_history)
        total_errors = sum(len(item["errors"]) for item in self.iteration_history)
        
        # Count errors by category across all iterations
        category_counts = {}
        for item in self.iteration_history:
            for error_info in item["errors"]:
                cat = error_info.category.value
                category_counts[cat] = category_counts.get(cat, 0) + 1
        
        return {
            "total_iterations": total_iterations,
            "total_errors": total_errors,
            "errors_by_category": category_counts,
            "avg_errors_per_iteration": total_errors / total_iterations if total_iterations > 0 else 0
        }
    
    def reset_history(self):
        """Reset iteration history for new constraint"""
        self.iteration_history = []


def create_enhanced_feedback_prompt(
    original_prompt: str,
    error_output: str,
    integrator: FeedbackFuzzIntegrator,
    iteration_num: int,
    target_src_loc: str
) -> str:
    """
    Create an enhanced prompt that includes structured feedback
    
    Args:
        original_prompt: The original HLPFuzz prompt
        error_output: Raw error output from compilation
        integrator: FeedbackFuzz integrator instance
        iteration_num: Current iteration number
        target_src_loc: Target source location
        
    Returns:
        Enhanced prompt with structured feedback
    """
    # Generate structured feedback
    structured_feedback = integrator.enhance_error_feedback(
        error_output,
        iteration_num,
        target_src_loc
    )
    
    # Combine with original prompt
    if iteration_num == 1:
        # First iteration - no previous error
        return original_prompt
    else:
        # Subsequent iterations - add structured feedback
        enhanced_prompt = f"""
{original_prompt}

---

## Previous Attempt Feedback

Your previous test case resulted in the following:

{structured_feedback}

---

Please provide a corrected test case that addresses the issues above.
"""
        return enhanced_prompt


# Example usage for testing
if __name__ == "__main__":
    integrator = FeedbackFuzzIntegrator(target_language="PHP")
    
    # Simulate error output
    test_error_output = """
test.php:10:5: syntax error, unexpected ';', expecting ')'
test.php:15:1: error: undefined variable 'foo'
"""
    
    feedback = integrator.enhance_error_feedback(
        error_output=test_error_output,
        iteration_num=2,
        target_src_loc="test.php:20"
    )
    
    print("Testing FeedbackFuzz Integration:\n")
    print("=" * 80)
    print(feedback)
    print("=" * 80)
    
    print("\nIteration Stats:")
    print(integrator.get_iteration_stats())
