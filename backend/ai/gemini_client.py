import asyncio
import os
import re
from typing import Dict, Any, Optional, Tuple
from curl_cffi.requests import Cookies
from gemini_webapi import GeminiClient
from gemini_webapi.constants import GRPC
from gemini_webapi.exceptions import AuthError, GeminiError
from gemini_webapi.types import RPCData
from backend.ai.base_client import BaseAIClient
from backend.settings import SettingsManager
from backend.utils.logger import get_logger

logger = get_logger("ai_client")

# --- Upstream Reverse-Engineering Hotfix (Gemini-API #381 & boq_gemini-web-uiserver) ---
# 1. Patch GET_USER_STATUS (otAQ7b): Google Web UI now expects payload "[1]" instead of "[]"
# 2. Guard against identityfrontend auth redirection (Google login page returning 400s)
_orig_batch_execute = GeminiClient._batch_execute

async def _patched_batch_execute(self, payloads, *args, **kwargs):
    if "identityfrontend" in (getattr(self, "build_label", "") or ""):
        raise AuthError(
            "Bị chuyển hướng về trang đăng nhập Google (identityfrontend): "
            "Cookie của bạn bị thiếu hoặc đã hết hạn. Hãy copy toàn bộ Cookie từ gemini.google.com."
        )
    patched_payloads = []
    for p in payloads:
        if getattr(p, "rpcid", None) == GRPC.GET_USER_STATUS and getattr(p, "payload", None) in ("[]", None):
            patched_payloads.append(RPCData(rpcid=p.rpcid, payload="[1]", identifier=p.identifier))
        else:
            patched_payloads.append(p)
    return await _orig_batch_execute(self, patched_payloads, *args, **kwargs)

GeminiClient._batch_execute = _patched_batch_execute

def build_cookie_jar(raw_cookie_str: str) -> Tuple[Cookies, str, str]:
    """
    Parse full raw Cookie header string into a domain-preserving curl_cffi Cookies jar.
    - OSID / __Secure-OSID -> host-only for 'gemini.google.com'
    - SID, HSID, SSID, APISID, SAPISID, __Secure-* -> domain '.google.com'
    Returns: (jar, psid, psidts)
    """
    jar = Cookies()
    psid = ""
    psidts = ""

    if not raw_cookie_str or not raw_cookie_str.strip():
        return jar, "", ""

    # Split by semicolon
    tokens = [c.strip() for c in raw_cookie_str.split(";") if c.strip()]
    for token in tokens:
        if "=" in token:
            name, val = token.split("=", 1)
            name = name.strip()
            val = val.strip()
        else:
            name = "__Secure-1PSID"
            val = token.strip()

        if not name or not val:
            continue

        if name == "__Secure-1PSID":
            psid = val
        elif name == "__Secure-1PSIDTS":
            psidts = val

        # Domain preservation (vital for image downloads & authorization hops)
        if name in ("OSID", "__Secure-OSID"):
            domain = "gemini.google.com"
        else:
            domain = ".google.com"

        jar.set(name, val, domain=domain, path="/", secure=True)

    # If raw input was just a bare token without key=value
    if not psid and "=" not in raw_cookie_str and ";" not in raw_cookie_str:
        psid = raw_cookie_str.strip()
        jar.set("__Secure-1PSID", psid, domain=".google.com", path="/", secure=True)

    return jar, psid, psidts

class GeminiWebAPIClient(BaseAIClient):
    """Adapter for HanaokaYuzu/Gemini-API with domain-preserving cookie jar & deadlock mitigation."""
    def __init__(self, raw_cookie: str):
        self.raw_cookie = raw_cookie

    def _create_client(self) -> Tuple[GeminiClient, Cookies]:
        jar, psid, psidts = build_cookie_jar(self.raw_cookie)
        if not psid:
            raise ValueError("Không tìm thấy Cookie hợp lệ. Hãy dán chuỗi Cookie từ trình duyệt.")
        client = GeminiClient(
            secure_1psid=psid,
            secure_1psidts=psidts or None
        )
        # Assign domain-aware curl_cffi cookie jar to both private and public props
        client._cookies = jar
        client.cookies = jar
        return client, jar

    async def _init_client(self, client: GeminiClient):
        # Timeout at 45s to avoid deadlock on issue #381
        await asyncio.wait_for(client.init(), timeout=45.0)
        build_label = getattr(client, "build_label", "") or ""
        if "identityfrontend" in build_label:
            raise AuthError(
                "Đăng nhập thất bại (Redirected to Google identityfrontend). "
                "Cookie __Secure-1PSID đơn lẻ không còn đủ. Hãy copy toàn bộ dòng Cookie đầy đủ từ DevTools."
            )

    def test_connection(self) -> Dict[str, Any]:
        try:
            async def _test():
                client, _ = self._create_client()
                await self._init_client(client)
                res = await client.generate_content("Ping. Reply 'Pong' only.")
                return res.text
            text = asyncio.run(_test())
            return {"success": True, "message": f"Kết nối Gemini-WebAPI thành công: {text[:50]}"}
        except asyncio.TimeoutError:
            return {"success": False, "error": "Quá thời gian khởi tạo (Deadlock timeout 45s). Vui lòng kiểm tra lại Cookie."}
        except Exception as e:
            logger.error(f"Gemini-WebAPI test failed: {e}")
            return {"success": False, "error": f"Lỗi Gemini-WebAPI: {str(e)}"}

    def generate_text(self, prompt: str, temperature: float = 0.7, max_tokens: int = 2048) -> str:
        async def _gen():
            client, _ = self._create_client()
            await self._init_client(client)
            res = await client.generate_content(prompt)
            return res.text
        return asyncio.run(_gen())

class GoogleGenAIClient(BaseAIClient):
    """Adapter for official Google GenAI SDK (google-genai) using API Key."""
    def __init__(self, api_key: str, model_name: str = "gemini-2.5-flash"):
        self.api_key = api_key
        self.model_name = model_name

    def test_connection(self) -> Dict[str, Any]:
        try:
            from google import genai
            if not self.api_key:
                return {"success": False, "error": "Chưa nhập Google Gemini API Key."}
            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(
                model=self.model_name,
                contents="Ping. Reply with 'PONG'."
            )
            return {"success": True, "message": f"Kết nối Google GenAI thành công: {response.text.strip()[:50]}"}
        except Exception as e:
            logger.error(f"Google GenAI test connection error: {e}")
            return {"success": False, "error": str(e)}

    def generate_text(self, prompt: str, temperature: float = 0.7, max_tokens: int = 2048) -> str:
        from google import genai
        from google.genai import types
        if not self.api_key:
            raise ValueError("Chưa nhập Google Gemini API Key.")
        client = genai.Client(api_key=self.api_key)
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens
        )
        response = client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=config
        )
        return response.text

def get_ai_client() -> BaseAIClient:
    """Factory creating appropriate AI adapter based on app settings."""
    provider = SettingsManager.get("ai_provider", "google_genai")
    api_key = SettingsManager.get("gemini_api_key", "")
    
    if not api_key:
        api_key = os.environ.get("GEMINI_API_KEY", "")

    if provider == "gemini_webapi":
        raw_cookie = SettingsManager.get("gemini_secure_1psid", "")
        if not raw_cookie:
            # Fallback to official genai if api_key is present
            if api_key:
                model = SettingsManager.get("ai_model", "gemini-2.5-flash")
                return GoogleGenAIClient(api_key=api_key, model_name=model)
            raise ValueError("Chưa thiết lập Cookie Gemini trong Cài đặt.")
        return GeminiWebAPIClient(raw_cookie=raw_cookie)
    else:
        model = SettingsManager.get("ai_model", "gemini-2.5-flash")
        if not api_key:
            raise ValueError("Vui lòng cấu hình Gemini API Key trong mục Cài đặt trước khi tạo kịch bản.")
        return GoogleGenAIClient(api_key=api_key, model_name=model)
