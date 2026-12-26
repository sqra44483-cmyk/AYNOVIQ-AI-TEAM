# AYNOVIQ AI TEAM

Private internal AI-team coordinator for AYNOVIQ Technology & Innovation Company.

## Features
- Arabic RTL web dashboard.
- Sequential task handoff: Gemini → DeepSeek → Qwen → OpenAI.
- API-key configuration through environment variables; keys are never entered in the browser UI.
- Health endpoint at `/health` and provider configuration status at `/api/status`.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000`.

## Environment variables

Set these in the hosting provider's secret/environment-variable settings:

- `GEMINI_API_KEY`
- `DEEPSEEK_API_KEY`
- `QWEN_API_KEY`
- `OPENAI_API_KEY`

Optional model overrides: `GEMINI_MODEL`, `DEEPSEEK_MODEL`, `QWEN_MODEL`, `OPENAI_MODEL`.

Never commit API keys to GitHub. Provider availability, account eligibility, model names, and API quotas must be verified in each provider account.

## Important scope

This initial version coordinates text analysis only. It does not edit AYNOVIQ OS files, run builds/tests, or execute shell commands. Automated repository changes require a separate sandboxed workflow with review, permissions, and test gates.
