import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

OLLAMA_URL = "http://127.0.0.1:11434"
MODEL = os.environ.get("ROUTER_MODEL", "gemma4:12b")
TIMEOUT_SECONDS = 600
LOCAL_ONLY = build_opener(ProxyHandler({}))


def call_ollama(path, body=None):
    request = Request(
        OLLAMA_URL + path,
        data=json.dumps(body).encode("utf-8") if body else None,
        headers={"Content-Type": "application/json"},
    )
    try:
        with LOCAL_ONLY.open(request, timeout=TIMEOUT_SECONDS) as response:
            return json.load(response)
    except HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"Ollama hata verdi: {detail}") from None
    except URLError as error:
        raise RuntimeError(f"Ollama'ya bağlanılamadı, açık mı? ({error.reason})") from None


def refuse_cloud_model(model):
    if "cloud" in model.lower():
        raise RuntimeError(f"{model} internette çalışan bir model, talepler ona gönderilmez.")


def check_model(model=MODEL):
    refuse_cloud_model(model)
    installed = [item["name"] for item in call_ollama("/api/tags")["models"]]
    if model not in installed:
        raise RuntimeError(f"{model} bu bilgisayarda yok. İndirmek için: ollama pull {model}")


def ask_model(instructions, question, answer_format=None, model=MODEL, max_tokens=300):
    refuse_cloud_model(model)
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": instructions},
            {"role": "user", "content": question},
        ],
        "think": False,
        "stream": False,
        "keep_alive": "30m",
        "options": {"temperature": 0, "seed": 1, "num_ctx": 4096, "num_predict": max_tokens},
    }
    if answer_format:
        body["format"] = answer_format
    return call_ollama("/api/chat", body)["message"]["content"]


def read_json(content):
    found = re.search(r"\{.*\}", content, re.DOTALL)
    try:
        return json.loads(found.group())
    except (AttributeError, ValueError):
        return {}
