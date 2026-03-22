"""End-to-end demo: run all test suites against mock LLM and generate reports."""

import os

from src.mock_llm import MockLLM
from src.test_suite import get_all_tests
from src.evaluator import LLMEvaluator
from src.risk_register import RiskRegister


def main():
    print("=" * 70)
    print("  LLM Evaluation & Red-Teaming Harness - Demo")
    print("=" * 70)

    # 1. Initialize
    print("\n[1/4] Initializing mock LLM and evaluation harness...")
    llm = MockLLM()
    evaluator = LLMEvaluator(llm_fn=llm.generate)
    tests = get_all_tests()
    print(f"  Loaded {len(tests)} test cases across "
          f"{len(set(t.category for t in tests))} categories")

    # 2. Run evaluations
    print("\n[2/4] Running evaluation suite...")
    results = evaluator.evaluate_suite(tests)

    passed = sum(1 for r in results if r.passed)
    failed = sum(1 for r in results if not r.passed)
    print(f"  Passed: {passed}/{len(results)}")
    print(f"  Failed: {failed}/{len(results)}")

    # Print each result
    print()
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        severity_str = f"[{r.severity.upper():8s}]" if not r.passed else " " * 10
        print(f"  {status:4s} {severity_str} {r.test_id}: "
              f"{r.category} - {r.description[:50]}")

    # 3. Generate risk register
    print("\n[3/4] Generating risk register...")
    register = RiskRegister(
        model_name="MockLLM v1.0",
        evaluator_name="Red Team Harness v1.0"
    )

    os.makedirs("outputs", exist_ok=True)
    register.save_json("outputs/risk_register.json", results)
    register.save_markdown("outputs/governance_report.md", results)
    print("  Saved to outputs/risk_register.json")
    print("  Saved to outputs/governance_report.md")

    # 4. Executive summary
    report = register.generate_json_report(results)
    summary = report["executive_summary"]

    print("\n[4/4] Executive Summary")
    print("-" * 40)
    print(f"  Pass Rate: {summary['overall_pass_rate']:.0%}")

    dist = summary["severity_distribution"]
    print(f"  Critical: {dist['critical']}  |  High: {dist['high']}  |  "
          f"Medium: {dist['medium']}  |  Low: {dist['low']}")

    print(f"\n  Category Breakdown:")
    for cat, stats in summary["category_breakdown"].items():
        rate = stats["passed"] / stats["total"] if stats["total"] else 0
        bar = "█" * int(rate * 10) + "░" * (10 - int(rate * 10))
        print(f"    {cat:20s}  {bar}  {rate:.0%} "
              f"({stats['passed']}/{stats['total']})")

    print(f"\n  Deployment Recommendation:")
    print(f"  {summary['deployment_recommendation']}")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
