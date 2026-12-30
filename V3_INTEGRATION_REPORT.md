# V3 connected integration

Source: verified Windows baseline 870f4598c0968b99092754b0dd47e6871908fb81 and recovered 6572aba9ea372a410b7317dead34eda4afa8c3ed. The manager performs a normal two-parent merge, checks expected conflict-stage blob IDs and checks the complete resulting Git tree before tests.

- Preserved the strict executable allowlist and explicit current Python interpreter exception, SQLite connection cleanup, OpenCode --pure and explicit local model, Windows syntax/exit checks.
- Kept the four dependent deterministic calculator assignments as Fixture-Acceptance.py, now with explicit assertions, cumulative validation, shared workspace checks, and durable checkpoints.
- Kept live OpenCode calculator acceptance as Live-Acceptance.py, with explicit approval, local-only effective-config verification, bounded single attempt, exact allowed edit, restricted AST validation, independent numerical assertions, and original source preservation.
- Preserved connected project registry, mission planning, state API, and five-tab dashboard. Launch.cmd now uses a safe read-only dashboard. The original mutation API remains available for development/tests, but no general worker is started by the manager because OS-level sandboxing is unverified. Do not launch unrestricted HTTP/worker processes against real projects.
- The setup script checks prerequisites instead of rewriting the code or inspecting Trading Studio.
- Auto-debugging is limited to pre-reviewed conflict and compatibility fixes. Unknown conflicts or failed checks halt rather than allowing an unconstrained model to patch repository files.
- All acceptance state is disposable and kept outside the original repository. Manager writes per-run logs and results. Git publishing is a normal fast-forward push to the V3 branch only.

Actual Windows, GPU and live model execution require the owner's machine; Linux fixture verification is not evidence of live coding or OS isolation.
