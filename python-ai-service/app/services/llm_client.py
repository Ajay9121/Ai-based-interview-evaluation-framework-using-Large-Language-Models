import json
import logging
import re
import time
from typing import List, Dict, Any, Optional

import httpx

from app.config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GROQ_API_KEY,
)

logger = logging.getLogger(__name__)


def clean_json_string(raw: str) -> str:
    """Strip markdown fences, leading/trailing non-json characters, and return clean JSON string."""
    raw = raw.strip()
    # Remove markdown ```json ... ``` blocks if present
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw)
    raw = raw.strip()

    # If surrounded by text, find outer brackets { ... } or [ ... ]
    match_obj = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", raw)
    if match_obj:
        return match_obj.group(1).strip()
    return raw


def call_deepseek(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 1500,
    json_mode: bool = False,
    timeout: float = 45.0,
) -> str:
    """Call DeepSeek Chat Completions API."""
    if not DEEPSEEK_API_KEY:
        raise ValueError("DEEPSEEK_API_KEY is not configured")

    url = f"{DEEPSEEK_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    payload: Dict[str, Any] = {
        "model": DEEPSEEK_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    last_err = None
    for attempt in range(2):
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.post(url, headers=headers, json=payload)
                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    return content
                else:
                    err_text = response.text
                    logger.warning(
                        f"[DeepSeek] HTTP {response.status_code} (attempt {attempt+1}): {err_text}"
                    )
                    last_err = RuntimeError(f"DeepSeek API HTTP {response.status_code}: {err_text}")
        except Exception as e:
            logger.warning(f"[DeepSeek] Connection error (attempt {attempt+1}): {e}")
            last_err = e
        time.sleep(0.5)

    raise last_err or RuntimeError("DeepSeek call failed")


def call_groq_fallback(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 800,
) -> str:
    """Fallback to Groq if key is present."""
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is not configured")
    from groq import Groq

    client = Groq(api_key=GROQ_API_KEY)
    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=temperature,
        max_completion_tokens=max_tokens,
        stream=False,
    )
    return completion.choices[0].message.content


def call_gemini_fallback(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 1500,
) -> str:
    """Fallback to Google Gemini if key is present."""
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not configured")
    from google import genai

    client = genai.Client(api_key=GEMINI_API_KEY)
    # Combine messages into prompt text
    prompt = "\n\n".join(f"{m.get('role', 'user')}: {m.get('content', '')}" for m in messages)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
    )
    return response.text.strip()


def call_llm(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 1500,
    json_mode: bool = False,
) -> str:
    """
    Primary: DeepSeek
    Fallback 1: Groq
    Fallback 2: Gemini
    """
    # 1. Primary: DeepSeek
    try:
        content = call_deepseek(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=json_mode,
        )
        return content
    except Exception as e:
        logger.warning(f"DeepSeek call failed: {e} — checking fallbacks")

    # 2. Fallback: Groq
    if GROQ_API_KEY:
        try:
            logger.info("Attempting Groq fallback...")
            return call_groq_fallback(messages, temperature=temperature, max_tokens=max_tokens)
        except Exception as e:
            logger.warning(f"Groq fallback failed: {e}")

    # 3. Fallback: Gemini
    if GEMINI_API_KEY:
        try:
            logger.info("Attempting Gemini fallback...")
            return call_gemini_fallback(messages, temperature=temperature, max_tokens=max_tokens)
        except Exception as e:
            logger.warning(f"Gemini fallback failed: {e}")

    raise RuntimeError("All LLM providers failed or are unconfigured")


def call_llm_json(
    messages: List[Dict[str, str]],
    temperature: float = 0.5,
    max_tokens: int = 1500,
) -> Any:
    """Calls LLM and returns parsed JSON (dict or list)."""
    raw = call_llm(messages, temperature=temperature, max_tokens=max_tokens, json_mode=True)
    clean_str = clean_json_string(raw)
    try:
        return json.loads(clean_str)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON from LLM: {e}\nRaw output:\n{raw}")
        # Try finding json object or array
        match_obj = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", raw)
        if match_obj:
            return json.loads(match_obj.group(1))
        raise
