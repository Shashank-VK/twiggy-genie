# Build log 27 Dec 2026
- Dataset from brief: 120 restaurants / 3000 dishes / 40 intents verified.
- pytest 8 passed. Evals 40/40, 0 violations, avg 1.85 turns.
- Local action: eval token -> chat add -> preview -> confirm -> order placed.
- Repo: github.com/Shashank-VK/twiggy-genie public.
- Deploy blocked: HF Gradio now PRO; Vercel connector not connected; Render/Railway need his login.
  Prefer Render/Railway single instance (in-memory state).
- Hardening v2 27 Dec evening: budget HARD block, SQLite persistence, 40 unique evals (28 placed/12 clarify-refuse/0 violations/avg 2.45), random PBKDF2 salt, guest localStorage. opencode primary (smoke OK), 2 audit/intent subagents. pytest 15 passed, init.sh exit 0, secret-scan source PASS. Restart proof: order placed in process1, tracked in process2 same DB. Not deployed/submitted.
