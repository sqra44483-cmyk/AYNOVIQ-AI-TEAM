import os
import asyncio
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="AYNOVIQ AI TEAM", version="0.1.0")

class TaskRequest(BaseModel):
    task: str = Field(min_length=3, max_length=12000)

AGENTS = [
    {"id": "gemini", "name": "Gemini", "role": "التخطيط والتطوير", "env": "GEMINI_API_KEY", "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "model_env": "GEMINI_MODEL", "default_model": "gemini-2.5-flash"},
    {"id": "deepseek", "name": "DeepSeek", "role": "مراجعة الأخطاء والمخاطر", "env": "DEEPSEEK_API_KEY", "url": "https://api.deepseek.com/chat/completions", "model_env": "DEEPSEEK_MODEL", "default_model": "deepseek-chat"},
    {"id": "qwen", "name": "Qwen", "role": "تحسين الحل والكود", "env": "QWEN_API_KEY", "url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions", "model_env": "QWEN_MODEL", "default_model": "qwen-plus"},
    {"id": "openai", "name": "OpenAI", "role": "الهندسة المعمارية والمراجعة النهائية", "env": "OPENAI_API_KEY", "url": "https://api.openai.com/v1/chat/completions", "model_env": "OPENAI_MODEL", "default_model": "gpt-4.1-mini"},
]

@app.get("/health")
async def health():
    return {"status": "ok", "version": app.version}

@app.get("/api/status")
async def status():
    return {"agents": [{"id": a["id"], "name": a["name"], "role": a["role"], "configured": bool(os.getenv(a["env"]))} for a in AGENTS]}

async def ask_agent(client: httpx.AsyncClient, agent: dict[str, str], task: str, prior: list[dict[str, str]]) -> dict[str, Any]:
    key = os.getenv(agent["env"])
    if not key:
        return {"agent": agent["name"], "role": agent["role"], "status": "not_configured", "output": f"لم تتم إضافة {agent['env']} في إعدادات الخادم."}
    system = f"أنت عضو في فريق AYNOVIQ التقني. دورك: {agent['role']}. اعمل بدقة، اذكر الافتراضات، لا تدّع تنفيذ أو اختبار شيء لم تنفذه، وقدّم مخرجات عملية بالعربية."
    messages = [{"role": "system", "content": system}, {"role": "user", "content": "المهمة الأصلية:\n" + task}]
    for item in prior:
        messages.append({"role": "user", "content": f"مخرجات العضو السابق ({item['agent']}):\n{item['output']}\nراجعها وأكمل دورك."})
    model = os.getenv(agent["model_env"], agent["default_model"])
    try:
        response = await client.post(agent["url"], headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json={"model": model, "messages": messages, "temperature": 0.2}, timeout=90)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return {"agent": agent["name"], "role": agent["role"], "status": "completed", "output": content}
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:1200]
        return {"agent": agent["name"], "role": agent["role"], "status": "error", "output": f"استجابة المزود HTTP {exc.response.status_code}: {detail}"}
    except Exception as exc:
        return {"agent": agent["name"], "role": agent["role"], "status": "error", "output": f"تعذر الاتصال بالمزود: {type(exc).__name__}: {exc}"}

@app.post("/api/task")
async def run_task(req: TaskRequest):
    results = []
    async with httpx.AsyncClient() as client:
        for agent in AGENTS:
            result = await ask_agent(client, agent, req.task, results)
            results.append(result)
    return {"task": req.task, "results": results, "note": "هذا الإصدار ينسّق التحليل بين الوكلاء ولا يغيّر ملفات المشروع أو يشغّل اختبارات تلقائيًا."}

@app.get("/", response_class=HTMLResponse)
async def home():
    with open("index.html", encoding="utf-8") as f:
        return f.read()
