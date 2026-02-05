"""
Error Classifier for FeedbackFuzz

Categorizes compiler/interpreter errors into:
- Syntax errors (malformed code structure)
- Type errors (type mismatches, undeclared variables)
- Semantic errors (logical inconsistencies, constraint violations)
"""

from enum import Enum
from typing import Optional, Dict, List
import re
from dataclasses import dataclass


class ErrorCategory(Enum):
    """Error categories for structured feedback"""
    SYNTAX = "syntax"
    TYPE = "type"
    SEMANTIC = "semantic"
    UNKNOWN = "unknown"


@dataclass
class ErrorInfo:
    """Structured error information"""
    category: ErrorCategory
    raw_message: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    column_number: Optional[int] = None
    error_code: Optional[str] = None
    
    def __str__(self) -> str:
        location = ""
        if self.file_path and self.line_number:
            location = f"{self.file_path}:{self.line_number}"
            if self.column_number:
                location += f":{self.column_number}"
        
        return f"[{self.category.value.upper()}] {location}: {self.raw_message}"


class ErrorClassifier:
    """
    Classifies compiler/interpreter errors into categories for structured feedback
    """
    
    def __init__(self):
        # Syntax error patterns
        self.syntax_patterns = [
            r"syntax error",
            r"parse error",
            r"unexpected token",
            r"expected.*before",
            r"missing.*before",
            r"unterminated",
            r"unmatched",
            r"invalid syntax",
            r"ParseError",
        ]
        
        # Type error patterns
        self.type_patterns = [
            r"type error",
            r"type mismatch",
            r"incompatible types",
            r"cannot convert",
            r"undeclared",
            r"undefined reference",
            r"no matching function",
            r"not declared in this scope",
            r"use of undeclared identifier",
            r"TypeError",
        ]
        
        # Semantic error patterns
        self.semantic_patterns = [
            r"constraint.*violated",
            r"assertion failed",
            r"semantic error",
            r"unreachable code",
            r"division by zero",
            r"null pointer",
            r"out of bounds",
            r"overflow",
            r"redefinition",
        ]
        
        # Compile regex patterns
        self.syntax_regex = [re.compile(p, re.IGNORECASE) for p in self.syntax_patterns]
        self.type_regex = [re.compile(p, re.IGNORECASE) for p in self.type_patterns]
        self.semantic_regex = [re.compile(p, re.IGNORECASE) for p in self.semantic_patterns]
    
    def classify(self, error_message: str) -> ErrorInfo:
        """
        Classify an error message into a category
        
        Args:
            error_message: Raw error message from compiler/interpreter
            
        Returns:
            ErrorInfo object with categorization and extracted information
        """
        # Extract location information
        file_path, line_num, col_num, error_code = self._extract_location(error_message)
        
        # Classify error category
        category = self._classify_category(error_message)
        
        return ErrorInfo(
            category=category,
            raw_message=error_message,
            file_path=file_path,
            line_number=line_num,
            column_number=col_num,
            error_code=error_code
        )
    
    def _classify_category(self, error_message: str) -> ErrorCategory:
        """Determine error category based on patterns"""
        # Check syntax errors first (most common)
        for pattern in self.syntax_regex:
            if pattern.search(error_message):
                return ErrorCategory.SYNTAX
        
        # Check type errors
        for pattern in self.type_regex:
            if pattern.search(error_message):
                return ErrorCategory.TYPE
        
        # Check semantic errors
        for pattern in self.semantic_regex:
            if pattern.search(error_message):
                return ErrorCategory.SEMANTIC
        
        return ErrorCategory.UNKNOWN
    
    def _extract_location(self, error_message: str) -> tuple:
        """
        Extract file path, line number, column number, and error code from error message
        
        Supports formats like:
        - file.php:10:5: error: ...
        - file.php(10): ...
        - /path/to/file.c:42: error ...
        """
        file_path = None
        line_num = None
        col_num = None
        error_code = None
        
        # Pattern: file:line:col: or file:line:
        match = re.search(r'([^\s:]+\.(?:php|c|cpp|cc|h|hpp|py)):(\d+)(?::(\d+))?', error_message)
        if match:
            file_path = match.group(1)
            line_num = int(match.group(2))
            if match.group(3):
                col_num = int(match.group(3))
        
        # Pattern: file(line)
        if not file_path:
            match = re.search(r'([^\s:]+\.(?:php|c|cpp|cc|h|hpp|py))\((\d+)\)', error_message)
            if match:
                file_path = match.group(1)
                line_num = int(match.group(2))
        
        # Extract error code (e.g., C2065, E0020)
        error_code_match = re.search(r'\b([A-Z]\d{4})\b', error_message)
        if error_code_match:
            error_code = error_code_match.group(1)
        
        return file_path, line_num, col_num, error_code
    
    def classify_batch(self, error_messages: List[str]) -> List[ErrorInfo]:
        """Classify multiple error messages"""
        return [self.classify(msg) for msg in error_messages]
    
    def get_category_stats(self, error_infos: List[ErrorInfo]) -> Dict[ErrorCategory, int]:
        """Get statistics on error categories"""
        stats = {cat: 0 for cat in ErrorCategory}
        for error_info in error_infos:
            stats[error_info.category] += 1
        return stats


# Example usage for testing
if __name__ == "__main__":
    classifier = ErrorClassifier()
    
    test_errors = [
        "test.php:10:5: syntax error, unexpected ';'",
        "main.c:42: error: 'foo' undeclared (first use in this function)",
        "program.cpp:100: error: constraint violation in function bar",
        "Parse error: syntax error, unexpected T_STRING in file.php on line 25",
    ]
    
    print("Testing Error Classifier:\n")
    for error in test_errors:
        info = classifier.classify(error)
        print(f"Input: {error}")
        print(f"Output: {info}\n")
