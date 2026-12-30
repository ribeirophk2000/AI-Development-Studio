# V3.1 reviewed recovery

Source: recovered bcc106e1d4e59f0d98b071cb08d89c1cb271f179 (parent 6572aba, NOT the verified V3).
Base: published b0e55c20699d8994ccc062ee760a86fd4c4846d5, tree 342971b3dca74c18b0871a4839418741e7599254.

Integrated local model discovery and interactive dashboard functionality while preserving V3 Windows executable validation, SQLite closure, restricted live coding acceptance, existing independent tests, and original read-only acceptance mode. The recovered generic API/worker launcher is NOT activated: model-generated commands and arbitrary POST execution are unsafe without OS isolation. The recovered bundle is preserved separately. The new localhost-only dashboard allows project metadata registration, durable mission drafts, explicit trusted deterministic calculator acceptance and evidence reports. It rejects generic execution endpoints and requires same-origin session token for mutations. Real-project start is intentionally disabled. No worker is started on a production database.

23 regression tests passed on Linux with ResourceWarning escalation, including the actual HTTP fixture and safety test. Chromium browser automation was attempted but the executable was missing in the environment. Windows execution and current live Ollama/OpenCode remain owner-side verification; V3's earlier live acceptance script is preserved unchanged. No paid APIs. No Trading Studio or main changes.
