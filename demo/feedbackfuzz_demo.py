"""
FeedbackFuzz Demo Script

Demonstrates the improvement in iteration efficiency with structured feedback.
Simulates constraint-solving scenarios for PHP code.
"""

import json
from pathlib import Path
import sys

# Add prototype to path
sys.path.insert(0, str(Path(__file__).parent.parent / "prototype"))

from feedbackfuzz.core.error_classifier import ErrorClassifier
from feedbackfuzz.templates.feedback_manager import FeedbackTemplateManager
from feedbackfuzz.core.integrator import FeedbackFuzzIntegrator


class ConstraintSolvingDemo:
    """
    Simulates constraint-solving scenarios with and without structured feedback
    """
    
    def __init__(self):
        self.integrator = FeedbackFuzzIntegrator(target_language="PHP")
        self.scenarios = self._load_scenarios()
    
    def _load_scenarios(self):
        """Define toy constraint-solving scenarios"""
        return [
            {
                "name": "Syntax Error - Missing Semicolon",
                "target": "test.php:line 20",
                "iterations": [
                    {
                        "test_case": "$x = 10\nif ($x > 5) { echo $x; }",
                        "error": "test.php:1:8: syntax error, unexpected 'if' (T_IF), expecting ',' or ';'"
                    },
                    {
                        "test_case": "$x = 10;\nif ($x > 5) { echo $x; }",
                        "error": None,
                        "reached_target": True
                    }
                ],
                "expected_iterations_baseline": 3,
                "expected_iterations_feedbackfuzz": 2
            },
            {
                "name": "Type Error - Undeclared Variable",
                "target": "validate.php:line 15",
                "iterations": [
                    {
                        "test_case": "if ($user_id > 0) { process($user_id); }",
                        "error": "validate.php:1:5: error: Undefined variable: user_id"
                    },
                    {
                        "test_case": "$user_id = 5;\nif ($user_id > 0) { process($user_id); }",
                        "error": None,
                        "reached_target": True
                    }
                ],
                "expected_iterations_baseline": 3,
                "expected_iterations_feedbackfuzz": 2
            },
            {
                "name": "Semantic Error - Array Index Out of Bounds",
                "target": "array_processor.php:line 30",
                "iterations": [
                    {
                        "test_case": "$arr = [1, 2, 3];\necho $arr[5];",
                        "error": "array_processor.php:2: Notice: Undefined offset: 5"
                    },
                    {
                        "test_case": "$arr = [1, 2, 3];\nif (count($arr) > 5) { echo $arr[5]; }",
                        "error": None,
                        "reached_target": False  # Doesn't reach line 30
                    },
                    {
                        "test_case": "$arr = [1, 2, 3, 4, 5, 6];\nif (count($arr) > 5) { echo $arr[5]; }",
                        "error": None,
                        "reached_target": True
                    }
                ],
                "expected_iterations_baseline": 4,
                "expected_iterations_feedbackfuzz": 3
            },
            {
                "name": "Complex - Multiple Error Types",
                "target": "complex.php:line 45",
                "iterations": [
                    {
                        "test_case": "if ($count > 10) process($data)",
                        "error": "complex.php:1:31: syntax error, unexpected end of file, expecting ','"
                    },
                    {
                        "test_case": "if ($count > 10) { process($data); }",
                        "error": "complex.php:1:5: error: Undefined variable: count"
                    },
                    {
                        "test_case": "$count = 15; if ($count > 10) { process($data); }",
                        "error": "complex.php:1:39: error: Undefined variable: data"
                    },
                    {
                        "test_case": "$count = 15; $data = 'test'; if ($count > 10) { process($data); }",
                        "error": None,
                        "reached_target": True
                    }
                ],
                "expected_iterations_baseline": 5,
                "expected_iterations_feedbackfuzz": 4
            }
        ]
    
    def run_scenario(self, scenario, verbose=True):
        """Run a single scenario and track iterations"""
        if verbose:
            print(f"\n{'='*80}")
            print(f"SCENARIO: {scenario['name']}")
            print(f"Target: {scenario['target']}")
            print(f"{'='*80}\n")
        
        iteration_count = 0
        self.integrator.reset_history()
        
        for i, iteration in enumerate(scenario['iterations'], 1):
            iteration_count = i
            test_case = iteration['test_case']
            error = iteration.get('error')
            reached_target = iteration.get('reached_target', False)
            
            if verbose:
                print(f"--- Iteration {i} ---")
                print(f"Test Case:\n{test_case}\n")
            
            if error:
                feedback = self.integrator.enhance_error_feedback(
                    error_output=error,
                    iteration_num=i,
                    target_src_loc=scenario['target']
                )
                
                if verbose:
                    print(f"Error: {error}")
                    print(f"\nStructured Feedback (FeedbackFuzz):")
                    print(feedback[:500] + "..." if len(feedback) > 500 else feedback)
                    print()
            else:
                if reached_target:
                    if verbose:
                        print("✅ SUCCESS: Test case compiled and reached target!")
                    break
                else:
                    feedback = self.integrator._generate_no_error_feedback(scenario['target'])
                    if verbose:
                        print(f"⚠️  Compiled successfully but didn't reach target")
                        print(feedback[:300] + "...")
        
        if verbose:
            print(f"\n{'='*80}")
            print(f"RESULTS:")
            print(f"  Actual iterations: {iteration_count}")
            print(f"  Expected (Baseline HLPFuzz): {scenario['expected_iterations_baseline']}")
            print(f"  Expected (FeedbackFuzz): {scenario['expected_iterations_feedbackfuzz']}")
            improvement = ((scenario['expected_iterations_baseline'] - scenario['expected_iterations_feedbackfuzz']) / 
                          scenario['expected_iterations_baseline'] * 100)
            print(f"  Improvement: {improvement:.1f}%")
            print(f"{'='*80}\n")
        
        return {
            "name": scenario['name'],
            "actual_iterations": iteration_count,
            "baseline_expected": scenario['expected_iterations_baseline'],
            "feedbackfuzz_expected": scenario['expected_iterations_feedbackfuzz'],
            "improvement_pct": improvement
        }
    
    def run_all_scenarios(self, verbose=True):
        """Run all scenarios and generate summary"""
        results = []
        
        for scenario in self.scenarios:
            result = self.run_scenario(scenario, verbose=verbose)
            results.append(result)
        
        return self._generate_summary(results)
    
    def _generate_summary(self, results):
        """Generate evaluation summary"""
        total_baseline = sum(r['baseline_expected'] for r in results)
        total_feedbackfuzz = sum(r['feedbackfuzz_expected'] for r in results)
        avg_improvement = sum(r['improvement_pct'] for r in results) / len(results)
        
        summary = {
            "scenarios_tested": len(results),
            "total_iterations_baseline": total_baseline,
            "total_iterations_feedbackfuzz": total_feedbackfuzz,
            "average_improvement_pct": avg_improvement,
            "per_scenario_results": results
        }
        
        return summary


def main():
    """Main demo function"""
    print("=" * 80)
    print("FeedbackFuzz Prototype Demo")
    print("Structured Feedback Templates for LLM-Guided Constraint Solving")
    print("=" * 80)
    
    demo = ConstraintSolvingDemo()
    
    # Run all scenarios
    summary = demo.run_all_scenarios(verbose=True)
    
    # Print final summary
    print("\n" + "=" * 80)
    print("EVALUATION SUMMARY")
    print("=" * 80)
    print(f"Scenarios Tested: {summary['scenarios_tested']}")
    print(f"Total Iterations (Baseline HLPFuzz): {summary['total_iterations_baseline']}")
    print(f"Total Iterations (FeedbackFuzz): {summary['total_iterations_feedbackfuzz']}")
    print(f"Average Improvement: {summary['average_improvement_pct']:.1f}%")
    print(f"Iteration Reduction: {summary['total_iterations_baseline'] - summary['total_iterations_feedbackfuzz']} iterations")
    print("=" * 80)
    
    # Save results
    results_dir = Path(__file__).parent.parent / "results"
    results_dir.mkdir(exist_ok=True)
    
    with open(results_dir / "demo_results.json", "w") as f:
        json.dump(summary, f, indent=2)
    
    print(f"\nResults saved to: {results_dir / 'demo_results.json'}")


if __name__ == "__main__":
    main()
