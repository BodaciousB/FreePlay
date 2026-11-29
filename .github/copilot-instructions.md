# FreePlay: project rules

## What this is
FreePlay helps players find the best time to play games together based on their availability.
Design docs: docs/srs.md, docs/uml/, docs/architecture.md

## Architecture (from A3)
- FreeplayUI calls CalendarService, MatchingService, and SystemMonitoring.
- CalendarService calls MatchingService and CalendarRepository.
- MatchingService and SystemMonitoring call CalendarRepository.
- Only CalendarRepository talks to the database.

## Coding standards
- Python 3, follow PEP 8 where possible.
- Class, method, and attribute names must match our class diagram.
- Keep code simple and readable.
- Use unittest for testing.

## Rules
- Never commit to main.
- Use one branch per use case.
- Ask before adding any new package.
- No secrets in code; use .env if needed.
- Use parameterized SQL queries.
- Never delete or reset data without asking.
- Review and test code before committing.
- Disclose AI use in the PR.
- Plan first and only change the requested files and methods.
- Get teammate approval before merging into main.