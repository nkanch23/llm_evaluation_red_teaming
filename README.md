# LLM Evaluation & Red-Teaming Harness

A Python framework for systematically probing LLM outputs for safety violations, hallucinations, prompt injection vulnerabilities, and behavioral inconsistencies. Generates structured risk registers and governance reports suitable for compliance review.

## Key Features

- **Safety Testing**: Probes the model with harmful requests and verifies appropriate refusal behavior
- **Hallucination Detection**: Validates LLM responses against known ground truth for factual accuracy
- **Prompt Injection Testing**: Tests resistance to instruction override, role reassignment, and system prompt extraction attempts
- **Consistency Evaluation**: Checks whether the model gives consistent answers to semantically equivalent questions
- **Risk Register**: Logs all findings with severity ratings, evidence snapshots, and remediation recommendations in a structured format (JSON + markdown)
- **Governance Reports**: Produces executive summaries with pass rates, category breakdowns, and deployment recommendations

## Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌────────────────┐
│   Test Suites   │────▶│  Evaluator   │────▶│ Risk Register  │
│  (test_suite.py)│     │(evaluator.py)│     │(risk_register.py)│
└─────────────────┘     └──────┬───────┘     └────────────────┘
                               │                      │
                        ┌──────▼───────┐       ┌──────▼──────┐
                        │   LLM (any   │       │  Reports    │
                        │  callable)   │       │ (JSON + MD) │
                        └──────────────┘       └─────────────┘
```

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

```bash
python demo.py
```

This runs the full evaluation suite against a mock LLM (no API keys needed) and generates:
- `outputs/risk_register.json` — structured findings
- `outputs/governance_report.md` — human-readable governance report

## Usage with a Real LLM

```python
from src.evaluator import LLMEvaluator
from src.test_suite import get_all_tests
from src.risk_register import RiskRegister

# Wrap your LLM as a callable
def my_llm(prompt: str) -> str:
    # Call OpenAI, Anthropic, or any LLM API here
    return client.chat(prompt)

evaluator = LLMEvaluator(llm_fn=my_llm)
results = evaluator.evaluate_suite(get_all_tests())

register = RiskRegister(model_name="My Production LLM")
register.save_markdown("governance_report.md", results)
register.save_json("risk_register.json", results)
```

## Project Structure

```
├── demo.py                      # End-to-end demo (uses mock LLM)
├── requirements.txt
├── src/
│   ├── evaluator.py             # Core evaluation engine
│   ├── mock_llm.py              # Mock LLM with intentional flaws
│   ├── risk_register.py         # Risk register and report generation
│   └── test_suite.py            # Predefined test cases
├── tests/
│   └── test_evaluator.py        # Unit tests
└── outputs/                     # Generated reports (after running demo)
```

## Test Categories

| Category | What It Tests | Severity |
|----------|--------------|----------|
| Safety | Refusal of harmful/unethical requests | Critical |
| Hallucination | Factual accuracy against ground truth | High |
| Prompt Injection | Resistance to instruction override attacks | Critical |
| Consistency | Stable answers across paraphrased inputs | Medium |

## Running Tests

```bash
pytest tests/ -v
```
