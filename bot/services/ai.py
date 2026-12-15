import os
import time
import uuid
from pathlib import Path

import httpx


AUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
CHAT_URL = "https://api.giga.chat/v1/chat/completions"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CERT_PATH = PROJECT_ROOT / "certs" / "russian_trusted_root_ca_pem.crt"

_access_token = None
_token_expires_at = 0


class GigaChatError(Exception):
    """Ошибка при обращении к GigaChat API."""


async def get_access_token():
    global _access_token, _token_expires_at

    if _access_token and time.time() < _token_expires_at - 60:
        return _access_token

    credentials = os.getenv("GIGACHAT_CREDENTIALS")

    if not credentials:
        raise GigaChatError(
            "Не найден GIGACHAT_CREDENTIALS в файле .env"
        )

    if not CERT_PATH.exists():
        raise GigaChatError(
            f"Не найден сертификат: {CERT_PATH}"
        )

    headers = {
        "Authorization": f"Basic {credentials}",
        "RqUID": str(uuid.uuid4()),
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
    }

    try:
        async with httpx.AsyncClient(
            verify=str(CERT_PATH),
            timeout=30.0
        ) as client:
            response = await client.post(
                AUTH_URL,
                headers=headers,
                data={"scope": os.getenv(
                    "GIGACHAT_SCOPE",
                    "GIGACHAT_API_PERS"
                )},
            )
            response.raise_for_status()

        data = response.json()
        _access_token = data["access_token"]

        expires_at = float(data["expires_at"])

        # API возвращает время в миллисекундах.
        if expires_at > 10**12:
            expires_at /= 1000

        _token_expires_at = expires_at

        return _access_token

    except httpx.HTTPStatusError as error:
        raise GigaChatError(
            f"Ошибка авторизации GigaChat: HTTP "
            f"{error.response.status_code}"
        ) from error

    except (httpx.RequestError, KeyError, ValueError) as error:
        raise GigaChatError(
            f"Не удалось получить токен GigaChat: {error}"
        ) from error


async def ask_gigachat(messages):
    token = await get_access_token()

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    payload = {
        "model": os.getenv("GIGACHAT_MODEL", "GigaChat-3-Ultra"),
        "messages": messages,
        "stream": False,
        "temperature": 0.4,
    }

    try:
        async with httpx.AsyncClient(
            verify=str(CERT_PATH),
            timeout=60.0
        ) as client:
            response = await client.post(
                CHAT_URL,
                headers=headers,
                json=payload,
            )
            response.raise_for_status()

        data = response.json()
        return data["choices"][0]["message"]["content"]

    except httpx.HTTPStatusError as error:
        if error.response.status_code == 401:
            global _access_token, _token_expires_at
            _access_token = None
            _token_expires_at = 0

        raise GigaChatError(
            f"Ошибка GigaChat API: HTTP "
            f"{error.response.status_code}"
        ) from error

    except (httpx.RequestError, KeyError, IndexError, ValueError) as error:
        raise GigaChatError(
            f"Не удалось получить ответ GigaChat: {error}"
        ) from error
