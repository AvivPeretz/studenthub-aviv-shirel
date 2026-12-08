# StudentHub — Course Search CLI

Exercise 4, Software Systems Development Engineering (Ariel University, 2026–27) · Aviv & Shirel
Based on the code we finished the lab with: STU-201 (crash fix) and STU-202 (price per course).

![CI](https://github.com/AvivPeretz/studenthub-aviv-shirel-4/actions/workflows/ci.yml/badge.svg)

## Getting Started
```bash
uv venv
.venv\Scripts\activate        # Windows  (Linux/Mac: source .venv/bin/activate)
uv pip install -r requirements.txt
python main.py
pytest -v
```
The GitHub Actions CI runs `pytest` automatically on every push and every Pull Request (`.github/workflows/ci.yml`).

## Project Structure
| File | Responsibility |
|---|---|
| `data.py` | Data (courses, prices, prerequisites) |
| `services.py` | `CourseService`: the course catalog |
| `strategies.py` | Pricing strategies (Strategy Pattern) |
| `exporters.py` | CSV/HTML export (Template Method Pattern) |
| `student.py` | The `Student` class |
| `main.py` | Command-line interface |
| `test_*.py` | PyTest tests |

## Working Agreement
- No working directly on `main`. Each ticket gets its own `feature/<KEY>-...` or `ci/<KEY>-...` branch
- Every commit follows the Conventional Commits format and includes the Jira key, e.g. `feat(cart): add ShoppingService [SCRUM-2]`
- Every change goes through a Pull Request, with a review by the partner (at least one substantive comment) followed by an approval
- Merge only when CI is green
- Daily standup on Slack (`#team-aviv-shirel-1`), in a thread: yesterday · today · blockers
- Technical decisions are finalized in a Slack thread and linked from the PR
- Code written with the help of an AI agent goes through the same review, and the PR description includes the prompt and what was fixed

## Definition of Done
1. Every acceptance criterion is covered by a PyTest test
2. `pytest` passes locally and in CI (GitHub Actions)
3. No existing test was deleted or disabled
4. The code was reviewed and approved by the partner
5. The PR is merged into `main` and the Jira ticket is in Done
