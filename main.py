import os
from typing import Any

import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="AYNOVIQ AI TEAM", version="0.2.0")


class TaskRequest(BaseModel):
    task: str = Field(min_length=3, max_length=12000)


# القائمة تطابق متغيرات Railway الظاهرة في صورة المستخدم.
# لا نفترض عنوان API أو اسم نموذج للخدمتين اللتين لم يتأكد توافقهما.
AGENTS = [
    {
        "id": "gemini", "name": "Gemini", "role": "التخطيط والتطوير",
        "env": "GEMINI_API_KEY",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "model_env": "GEMINI_MODEL", "default_model": "gemini-3.5-flash-lite",
    },
    {
        "id": "cohere", "name": "Cohere", "role": "تحليل المتطلبات وتوليد الحلول",
        "env": "COHERE_API_KEY",
        "url": "https://api.cohere.com/compatibility/v1/chat/completions",
        "model_env": "COHERE_MODEL", "default_model": "command-a-03-2025",
    },
    {
        "id": "mistral", "name": "Mistral", "role": "تحليل الكود وتحسين الحلول",
        "env": "MISTRAL_API_KEY",
        "url": "https://api.mistral.ai/v1/chat/completions",
        "model_env": "MISTRAL_MODEL", "default_model": "mistral-small-latest",
    },
    {
        "id": "openai", "name": "OpenAI", "role": "الهندسة المعمارية والمراجعة النهائية",
        "env": "OPENAI_API_KEY",
        "url": "https://api.openai.com/v1/chat/completions",
        "model_env": "OPENAI_MODEL", "default_model": "gpt-4.1-mini",
    },
    {
        "id": "sambanova", "name": "SambaNova", "role": "الاستدلال ومراجعة الحلول",
        "env": "SAMBANOVA_API_KEY",
        "url": "https://api.sambanova.ai/v1/chat/completions",
        "model_env": "SAMBANOVA_MODEL", "default_model": "Meta-Llama-3.3-70B-Instruct",
    },
    {
        "id": "zai", "name": "Z.AI", "role": "تحليل البرمجيات والمهام المعقدة",
        "env": "ZAI_API_KEY",
        "url": "https://api.z.ai/api/paas/v4/chat/completions",
        "model_env": "ZAI_MODEL", "default_model": "glm-4.5-flash",
    },
    {
        "id": "inpherio", "name": "Inpherio", "role": "مراجعة إضافية وتحسين الحلول",
        "env": "INPHERIO_API_KEY", "url_env": "INPHERIO_API_URL",
        "url": "", "model_env": "INPHERIO_MODEL", "default_model": "",
    },
    {
        "id": "freeinference", "name": "FreeInference", "role": "تحليل مستقل ومقارنة النتائج",
        "env": "FREEINFERENCE_API_KEY", "url_env": "FREEINFERENCE_API_URL",
        "url": "", "model_env": "FREEINFERENCE_MODEL", "default_model": "",
    },
]


def get_url(agent: dict[str, str]) -> str:
    return os.getenv(agent["url_env"], agent["url"]) if agent.get("url_env") else agent["url"]


def get_model(agent: dict[str, str]) -> str:
    return os.getenv(agent["model_env"], agent["default_model"])


@app.get("/health")
async def health():
    return {"status": "ok", "version": app.version}


@app.get("/api/status")
async def status():
    agents = []
    for agent in AGENTS:
        url_ready = bool(get_url(agent))
        model_ready = bool(get_model(agent))
        configured = bool(os.getenv(agent["env"]))
        agents.append({
            "id": agent["id"], "name": agent["name"], "role": agent["role"],
            "configured": configured,
            "ready": configured and url_ready and model_ready,
            "model": get_model(agent) or None,
            "needs_api_url": not url_ready,
            "needs_model": not model_ready,
        })
    return {"agents": agents}


async def ask_agent(
    client: httpx.AsyncClient,
    agent: dict[str, str],
    task: str,
    prior: list[dict[str, Any]],
) -> dict[str, Any]:
    key = os.getenv(agent["env"])
    url = get_url(agent)
    model = get_model(agent)

    if not key:
        return {"agent": agent["name"], "role": agent["role"],
                "status": "not_configured",
                "output": f"لم تتم إضافة {agent['env']} في Railway."}
    if not url or not model:
        missing = []
        if not url:
            missing.append(agent.get("url_env", "عنوان API"))
        if not model:
            missing.append(agent["model_env"])
        return {"agent": agent["name"], "role": agent["role"],
                "status": "needs_configuration",
                "output": "يلزم ضبط " + " و ".join(missing) +
                          " في Railway. لم نخمن عنوان الخدمة أو النموذج."}

    system = (
        f"أنت عضو في فريق AYNOVIQ التقني. دورك: {agent['role']}. "
        "حلل بدقة، اذكر الافتراضات، لا تدّع تنفيذ أو اختبار شيء لم تنفذه، "
        "وقدّم مخرجات عملية بالعربية. لا تدّع تعديل ملفات فعلية."
    )
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": "المهمة الأصلية:\n" + task},
    ]
    for item in prior:
        messages.append({
            "role": "user",
            "content": (
                f"مخرجات العضو السابق ({item['agent']}) "
                f"[الحالة: {item['status']}]:\n{item['output']}\n"
                "راجعها نقديًا وصحح ما يلزم وأكمل دورك."
            ),
        })

    try:
        response = await client.post(
            url,
            headers={"Authorization": f"Bearer {key}",
                     "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "temperature": 0.2},
            timeout=90,
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        if isinstance(content, list):
            content = "\n".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )
        return {"agent": agent["name"], "role": agent["role"],
                "status": "completed", "output": str(content)}
    except httpx.HTTPStatusError as exc:
        return {"agent": agent["name"], "role": agent["role"], "status": "error",
                "output": f"HTTP {exc.response.status_code}: {exc.response.text[:1000]}"}
    except httpx.TimeoutException:
        return {"agent": agent["name"], "role": agent["role"], "status": "error",
                "output": "انتهت مهلة الاتصال بالمزود."}
    except (KeyError, IndexError, TypeError, ValueError):
        return {"agent": agent["name"], "role": agent["role"], "status": "error",
                "output": "وصل رد غير متوقع من المزود."}
    except httpx.HTTPError as exc:
        return {"agent": agent["name"], "role": agent["role"], "status": "error",
                "output": f"تعذر الاتصال: {type(exc).__name__}"}


@app.post("/api/task")
async def run_task(req: TaskRequest):
    results: list[dict[str, Any]] = []
    async with httpx.AsyncClient() as client:
        # يعمل الوكلاء بالتتابع، ويراجع كل واحد مخرجات السابقين.
        for agent in AGENTS:
            results.append(await ask_agent(client, agent, req.task, results))
    return {
        "task": req.task,
        "results": results,
        "note": (
            "هذا الإصدار ينسّق التحليل النصي بين الوكلاء فقط؛ "
            "لا يقرأ ملفات المشروع ولا يعدّلها ولا يشغّل اختبارات تلقائيًا."
        ),
    }


@app.get("/", response_class=HTMLResponse)
async def home():
    with open("index.html", encoding="utf-8") as file:
        return file.read()
