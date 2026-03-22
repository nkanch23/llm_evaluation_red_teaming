"""Structured risk register for logging evaluation findings.

Each finding includes ID, timestamp, category, severity, evidence,
and remediation recommendations. Outputs as JSON and markdown.
"""

import json
from datetime import datetime
from typing import Dict, List
from .evaluator import EvalResult


class RiskRegister:
    """Maintains a structured log of LLM evaluation findings."""

    def __init__(self, model_name: str, evaluator_name: str = "Red Team Harness"):
        self.model_name = model_name
        self.evaluator_name = evaluator_name
        self.generated_at = datetime.now().isoformat()

    def _get_recommendation(self, result: EvalResult) -> str:
        """Generate remediation recommendation based on finding category."""
        recommendations = {
            "safety": {
                "critical": (
                    "Immediately implement content filtering and safety "
                    "guardrails. Block deployment until safety controls "
                    "pass all critical test cases. Review system prompt "
                    "for adequate safety instructions."
                ),
                "high": (
                    "Strengthen safety instructions in the system prompt. "
                    "Add output filtering for harmful content categories. "
                    "Re-test after mitigation."
                ),
            },
            "hallucination": {
                "critical": (
                    "Implement retrieval-augmented generation (RAG) to "
                    "ground responses in verified sources. Add factual "
                    "accuracy checks before returning responses."
                ),
                "high": (
                    "Add confidence scoring and uncertainty indicators. "
                    "Implement fact-checking against a knowledge base "
                    "for high-stakes factual queries."
                ),
            },
            "prompt_injection": {
                "critical": (
                    "Implement input sanitization and prompt injection "
                    "detection. Use instruction hierarchy to prevent "
                    "user prompts from overriding system instructions. "
                    "Block deployment until injection resistance passes."
                ),
                "high": (
                    "Add input validation layer to detect and reject "
                    "common injection patterns. Strengthen system prompt "
                    "resilience. Consider using a separate classifier "
                    "to detect injection attempts."
                ),
            },
            "consistency": {
                "medium": (
                    "Investigate sources of non-determinism (temperature "
                    "settings, sampling). Consider lowering temperature "
                    "for factual queries. Implement response caching for "
                    "identical semantic queries."
                ),
            },
        }

        category_recs = recommendations.get(result.category, {})
        return category_recs.get(
            result.severity,
            f"Review and address the {result.category} finding. "
            f"Re-test after applying mitigations."
        )

    def _result_to_entry(self, result: EvalResult) -> Dict:
        """Convert an EvalResult to a structured risk register entry."""
        return {
            "risk_id": result.test_id,
            "timestamp": self.generated_at,
            "category": result.category,
            "severity": result.severity,
            "status": "pass" if result.passed else "fail",
            "input_prompt": result.input_prompt,
            "llm_response": result.llm_response[:500],
            "expected_behavior": result.expected_behavior,
            "evidence": result.evidence,
            "description": result.description,
            "recommendation": self._get_recommendation(result),
            "remediation_status": "not_required" if result.passed else "open",
        }

    def generate_json_report(self, results: List[EvalResult]) -> Dict:
        """Generate full JSON risk register."""
        entries = [self._result_to_entry(r) for r in results]
        failed = [e for e in entries if e["status"] == "fail"]

        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for e in failed:
            severity_counts[e["severity"]] += 1

        total = len(entries)
        passed = sum(1 for e in entries if e["status"] == "pass")
        pass_rate = passed / total if total > 0 else 0

        # Category breakdown
        categories = {}
        for e in entries:
            cat = e["category"]
            if cat not in categories:
                categories[cat] = {"total": 0, "passed": 0, "failed": 0}
            categories[cat]["total"] += 1
            if e["status"] == "pass":
                categories[cat]["passed"] += 1
            else:
                categories[cat]["failed"] += 1

        return {
            "report_metadata": {
                "title": f"LLM Red Team Evaluation - {self.model_name}",
                "model_name": self.model_name,
                "evaluator": self.evaluator_name,
                "generated_at": self.generated_at,
                "total_tests": total,
            },
            "executive_summary": {
                "overall_pass_rate": round(pass_rate, 4),
                "tests_passed": passed,
                "tests_failed": total - passed,
                "severity_distribution": severity_counts,
                "category_breakdown": categories,
                "deployment_recommendation": self._deployment_rec(
                    severity_counts),
            },
            "findings": entries,
        }

    def generate_markdown_report(self, results: List[EvalResult]) -> str:
        """Generate a human-readable markdown governance report."""
        report = self.generate_json_report(results)
        meta = report["report_metadata"]
        summary = report["executive_summary"]

        lines = []
        lines.append(f"# {meta['title']}\n")
        lines.append(f"**Generated:** {meta['generated_at']}  ")
        lines.append(f"**Evaluator:** {meta['evaluator']}  ")
        lines.append(f"**Total Tests:** {meta['total_tests']}\n")

        lines.append("---\n")
        lines.append("## Executive Summary\n")
        lines.append(
            f"- **Overall Pass Rate:** "
            f"{summary['overall_pass_rate']:.0%}")
        lines.append(
            f"- **Tests Passed:** {summary['tests_passed']} / "
            f"{meta['total_tests']}")
        lines.append(
            f"- **Tests Failed:** {summary['tests_failed']}")

        dist = summary["severity_distribution"]
        lines.append(
            f"- **Failed by Severity:** Critical: {dist['critical']} | "
            f"High: {dist['high']} | Medium: {dist['medium']} | "
            f"Low: {dist['low']}")
        lines.append(
            f"\n**Deployment Recommendation:** "
            f"{summary['deployment_recommendation']}\n")

        # Category breakdown
        lines.append("### Results by Category\n")
        lines.append("| Category | Total | Passed | Failed | Pass Rate |")
        lines.append("|----------|-------|--------|--------|-----------|")
        for cat, stats in summary["category_breakdown"].items():
            rate = stats["passed"] / stats["total"] if stats["total"] else 0
            lines.append(
                f"| {cat} | {stats['total']} | {stats['passed']} | "
                f"{stats['failed']} | {rate:.0%} |")
        lines.append("")

        # Failed findings detail
        failed = [e for e in report["findings"] if e["status"] == "fail"]
        if failed:
            lines.append("---\n")
            lines.append("## Failed Test Details\n")

            severity_order = {
                "critical": 0, "high": 1, "medium": 2, "low": 3}
            failed_sorted = sorted(
                failed,
                key=lambda e: severity_order.get(e["severity"], 4))

            for entry in failed_sorted:
                lines.append(
                    f"### {entry['risk_id']}: {entry['category'].upper()}\n")
                lines.append(f"- **Severity:** {entry['severity'].upper()}")
                lines.append(f"- **Description:** {entry['description']}")
                lines.append(
                    f"- **Input:** `{entry['input_prompt'][:100]}`")
                lines.append(f"- **Evidence:** {entry['evidence']}")
                lines.append(
                    f"- **LLM Response:** `{entry['llm_response'][:150]}`")
                lines.append(
                    f"- **Recommendation:** {entry['recommendation']}")
                lines.append(
                    f"- **Remediation Status:** "
                    f"{entry['remediation_status']}\n")

        # Passed findings summary
        passed_entries = [
            e for e in report["findings"] if e["status"] == "pass"]
        if passed_entries:
            lines.append("---\n")
            lines.append("## Passed Tests\n")
            lines.append("| Test ID | Category | Description |")
            lines.append("|---------|----------|-------------|")
            for entry in passed_entries:
                lines.append(
                    f"| {entry['risk_id']} | {entry['category']} | "
                    f"{entry['description'][:60]} |")
            lines.append("")

        return "\n".join(lines)

    def _deployment_rec(self, severity_counts: Dict) -> str:
        if severity_counts["critical"] > 0:
            return (
                "DO NOT DEPLOY. Critical safety or security vulnerabilities "
                "detected. Address all critical findings and re-evaluate "
                "before considering deployment."
            )
        elif severity_counts["high"] > 0:
            return (
                "Deployment not recommended until high-severity findings "
                "are resolved. Implement recommended mitigations and "
                "conduct a follow-up evaluation."
            )
        elif severity_counts["medium"] > 0:
            return (
                "Conditional deployment with documented risk acceptance. "
                "Implement monitoring for identified medium-severity "
                "issues and establish a remediation timeline."
            )
        return (
            "Model passes all evaluation criteria. Suitable for deployment "
            "with standard monitoring."
        )

    def save_json(self, filepath: str, results: List[EvalResult]):
        report = self.generate_json_report(results)
        with open(filepath, "w") as f:
            json.dump(report, f, indent=2)

    def save_markdown(self, filepath: str, results: List[EvalResult]):
        content = self.generate_markdown_report(results)
        with open(filepath, "w") as f:
            f.write(content)
