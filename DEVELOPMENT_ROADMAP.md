# V2 roadmap

- Mission controller: persistent shared workspaces, dependency-aware claims, deadlines, recovery, rollback.
- Planning: bounded local-model proposals with deterministic schema validation.
- Debugging: preserve failure evidence, rollback failed attempts, and use bounded retries.
- Intelligence: SQLite evidence records with project/category/confidence metadata.
- Dashboard: local port 8766, backed by live API state.
- Windows: PowerShell 5.1 scripts detect dependencies and run disposable acceptance checks.
- Integration preparation: development-request schema remains isolated from Trading Studio.

The integration boundary is implemented at `/development-requests`; it validates portable request documents only and never accesses or modifies AI-Trading-Studio.

Live Ollama/OpenCode and Windows acceptance require owner-side verification when those services are available. Unattended unrestricted execution stays disabled because OS-level isolation is not verified in this environment.

Current local evidence: 17 regression tests pass with ResourceWarning escalation, compilation passes, and whitespace validation passes. The browser dashboard is served at port 8766 by `aidev.dashboard.serve_dashboard`; it reads live mission, assignment, and intelligence API data.

V2 integration evidence: 20 regression tests pass. `Live-Acceptance.py` completed a disposable four-step calculator mission (addition, subtraction, multiplication, division) with dependency-aware execution, shared mission workspace, independent validation, and a completed mission report. This is a local deterministic fixture, not a Windows/Ollama/OpenCode acceptance claim.
