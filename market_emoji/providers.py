"""供應商 REST 轉接；不保存 key、不記錄原始錯誤或自動重試。"""
import json
import re
import requests
from .model_format import parse_json_object


class ProviderError(RuntimeError):
    pass


def call_json(provider, key, model, system, data, timeout=90):
    if not key or not key.strip():
        raise ProviderError("請輸入所選供應商的 API key；尚未呼叫模型。")
    if not re.fullmatch(r"[A-Za-z0-9._:/-]{1,120}", model or ""):
        raise ProviderError("請填寫有效的模型名稱。")
    prompt = json.dumps(data, ensure_ascii=False)
    if provider == "Groq":
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": "Bearer " + key.strip()}
        body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                "temperature": 0.3, "max_completion_tokens": 8192, "response_format": {"type": "json_object"}}
        if "gpt-oss" in model:
            body["reasoning_effort"] = "low"
    elif provider == "Gemini":
        if "/" in model or ":" in model:
            raise ProviderError("Gemini 請填模型短名，例如 gemini-3.5-flash-lite。")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"x-goog-api-key": key.strip()}
        body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.3, "maxOutputTokens": 8192, "responseMimeType": "application/json"}}
    else:
        raise ProviderError("不支援的供應商。")
    try:
        response = requests.post(url, headers=headers, json=body, timeout=(10, timeout))
    except requests.RequestException:
        raise ProviderError("模型連線失敗或逾時；未自動重試，請稍後手動再試。") from None
    if not response.ok:
        messages = {400: "模型或請求格式不支援，請確認模型名稱。", 401: "API key 驗證失敗。", 403: "權限不足，請確認 key、地區與專案設定。", 404: "模型不存在或已停用，請更換模型名稱。", 429: "額度不足或呼叫過於頻繁，請稍後再試。"}
        raise ProviderError(f"{provider} HTTP {response.status_code}：" + messages.get(response.status_code, "供應商暫時無法完成請求。"))
    try:
        payload = response.json()
        if provider == "Groq":
            if payload["choices"][0].get("finish_reason") == "length":
                raise ProviderError("模型回覆達到長度上限，內容尚未完成；本次未載入題目，請縮短素材或更換模型。")
            text = payload["choices"][0]["message"]["content"]
        else:
            if payload["candidates"][0].get("finishReason") == "MAX_TOKENS":
                raise ProviderError("模型回覆達到長度上限，內容尚未完成；本次未載入題目，請縮短素材或更換模型。")
            parts = payload["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        return parse_json_object(text)
    except (ValueError, TypeError, KeyError, IndexError):
        raise ProviderError("模型未回傳完整 JSON；本次不出題，也不自動重試。") from None
