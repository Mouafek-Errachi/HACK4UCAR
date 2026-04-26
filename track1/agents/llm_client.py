"""
LLM Client abstraction layer supporting multiple backends.
Primary: Ollama (local, free)
Fallback: OpenAI, Anthropic
"""
import json
import os
import re
from typing import Any

from loguru import logger

# Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()  # ollama, openai, anthropic
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")  # or llama2, neural-chat, etc
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")


def _call_ollama(prompt: str, max_tokens: int = 2048, system: str = "") -> str:
    """Call local Ollama instance."""
    try:
        import requests
        
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
            },
            timeout=60,
        )
        response.raise_for_status()
        return response.json()["message"]["content"]
    except Exception as e:
        logger.warning(f"[LLM] Ollama call failed: {e}")
        raise


def _call_openai(prompt: str, max_tokens: int = 2048, system: str = "") -> str:
    """Call OpenAI API."""
    try:
        import openai
        
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.warning(f"[LLM] OpenAI call failed: {e}")
        raise


def _call_anthropic(prompt: str, max_tokens: int = 2048, system: str = "") -> str:
    """Call Anthropic Claude API."""
    try:
        import anthropic
        
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        msg = client.messages.create(
            model="claude-3-5-haiku-latest",
            max_tokens=max_tokens,
            system=system if system else None,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text
    except Exception as e:
        logger.warning(f"[LLM] Anthropic call failed: {e}")
        raise


def call_llm(
    prompt: str,
    max_tokens: int = 2048,
    system: str = "",
    parse_json: bool = False,
) -> str | dict:
    """
    Unified LLM call interface.
    Tries configured provider first, then falls back to others.
    If parse_json=True, parses response as JSON and removes markdown fences.
    """
    response = None
    last_error = None
    
    # Try configured provider first
    if LLM_PROVIDER == "ollama":
        try:
            logger.debug(f"[LLM] Using Ollama ({OLLAMA_MODEL})")
            response = _call_ollama(prompt, max_tokens, system)
        except Exception as e:
            last_error = e
            logger.debug(f"[LLM] Ollama unavailable: {e}")
    
    elif LLM_PROVIDER == "openai":
        try:
            logger.debug("[LLM] Using OpenAI")
            response = _call_openai(prompt, max_tokens, system)
        except Exception as e:
            last_error = e
            logger.debug(f"[LLM] OpenAI unavailable: {e}")
    
    elif LLM_PROVIDER == "anthropic":
        try:
            logger.debug("[LLM] Using Anthropic")
            response = _call_anthropic(prompt, max_tokens, system)
        except Exception as e:
            last_error = e
            logger.debug(f"[LLM] Anthropic unavailable: {e}")
    
    # Fallback chain if primary fails
    if response is None:
        fallbacks = ["openai", "anthropic", "ollama"]
        for fallback in fallbacks:
            if fallback == LLM_PROVIDER:
                continue
            try:
                if fallback == "openai":
                    logger.debug("[LLM] Trying fallback: OpenAI")
                    response = _call_openai(prompt, max_tokens, system)
                elif fallback == "anthropic":
                    logger.debug("[LLM] Trying fallback: Anthropic")
                    response = _call_anthropic(prompt, max_tokens, system)
                elif fallback == "ollama":
                    logger.debug("[LLM] Trying fallback: Ollama")
                    response = _call_ollama(prompt, max_tokens, system)
                if response:
                    break
            except Exception as e:
                logger.debug(f"[LLM] Fallback {fallback} failed: {e}")
    
    if response is None:
        raise RuntimeError(
            f"All LLM providers failed. Last error: {last_error}. "
            "Ensure LLM_PROVIDER is set and the service is available."
        )
    
    # Parse JSON if requested
    if parse_json:
        raw = response.strip()
        # Look for the first { or [ and the last } or ]
        match = re.search(r'(\{.*\}|\[.*\])', raw, re.DOTALL)
        if match:
            json_str = match.group(0)
        else:
            # Fallback to fence removal if no brackets found
            json_str = re.sub(r"^```(?:json)?\s*", "", raw)
            json_str = re.sub(r"\s*```$", "", json_str)
            
        if not json_str.strip():
            logger.warning("[LLM] Empty response after extraction. Returning raw.")
            return response

        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"[LLM] JSON parse failed: {e}. Raw extracted: {json_str[:100]}...")
            return response
    
    return response

