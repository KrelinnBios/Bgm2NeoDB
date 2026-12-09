import json
import secrets
import time
from functools import partial
from urllib.parse import urlencode, urlsplit

import keyring

from app.config import CALLBACK
from app.errors import AppError
from app.http import APIClient, response_json
from app.public_instance import public_addresses


async def validate_instance(value):
    value = value.strip().rstrip("/")
    if "://" not in value:
        value = "https://" + value
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.path
            or parsed.query
            or parsed.fragment
            or parsed.port not in (None, 443)
        ):
            raise ValueError()
        hostname = parsed.hostname.encode("idna").decode("ascii").lower()
        await public_addresses(hostname)
    except (ValueError, OSError):
        raise AppError("请输入可访问的 HTTPS NeoDB 公网实例地址，不包含路径或端口。") from None
    return f"https://{'[' + hostname + ']' if ':' in hostname else hostname}"


class CredentialStore:
    """Use the OS keyring. When unavailable keep credentials in memory only."""

    def __init__(self, namespace="Bgm2NeoDB", backend=keyring):
        self.namespace = namespace
        self.backend = backend
        self.memory = {}
        self._checked = set()
        self.warning = ""
        if backend is keyring:
            try:
                candidate = keyring.get_keyring()
                module = type(candidate).__module__
                if not module.startswith(
                    (
                        "keyring.backends.Windows",
                        "keyring.backends.macOS",
                        "keyring.backends.SecretService",
                        "keyring.backends.libsecret",
                        "keyring.backends.kwallet",
                    )
                ):
                    raise ValueError("Not an OS credential store")
                self.backend = candidate
            except Exception:
                self.backend = None
                self.warning = "系统凭证库不可用，连接信息仅在本次运行保留，重启后需要重新连接。"

    def get(self, key):
        if key in self.memory:
            return self.memory[key]
        if key in self._checked or self.backend is None:
            return None
        try:
            raw = self.backend.get_password(self.namespace, key)
            value = json.loads(raw) if raw else None
            self._checked.add(key)
            if value:
                self.memory[key] = value
            return value
        except Exception:
            self.warning = "系统凭证库不可用，连接信息仅在本次运行保留，重启后需要重新连接。"
            return None

    def put(self, key, value):
        self.memory[key] = value
        self._checked.add(key)
        if self.backend is None:
            return
        try:
            self.backend.set_password(self.namespace, key, json.dumps(value))
        except Exception:
            self.warning = "系统凭证库不可用，连接信息仅在本次运行保留，重启后需要重新连接。"

    def clear(self, key):
        self.memory.pop(key, None)
        if self.backend is None:
            self._checked.add(key)
            return
        try:
            if self.backend.get_password(self.namespace, key):
                self.backend.delete_password(self.namespace, key)
            self._checked.add(key)
        except Exception:
            raise AppError("系统凭证库暂时不可用，无法确认已移除保存的连接。") from None


class OAuth:
    def __init__(self, store, client_factory=partial(APIClient, public_instance=True)):
        self.store = store
        self.client_factory = client_factory
        self.pending = None

    async def begin(self, instance, session):
        async with self.client_factory(instance) as api:
            app = response_json(
                await api.request(
                    "POST",
                    "/api/v1/apps",
                    data={
                        "client_name": "Bgm2NeoDB",
                        "redirect_uris": CALLBACK,
                        "scopes": "read write",
                    },
                    retry=False,
                )
            )
        if not all(isinstance(app.get(k), str) and app[k] for k in ("client_id", "client_secret")):
            raise AppError("NeoDB 未返回有效的应用授权信息。")
        state = secrets.token_urlsafe(32)
        self.pending = {
            "state": state,
            "session": session,
            "instance": instance,
            "app": app,
            "expires": time.monotonic() + 600,
        }
        return (
            instance
            + "/oauth/authorize?"
            + urlencode(
                {
                    "response_type": "code",
                    "client_id": app["client_id"],
                    "redirect_uri": CALLBACK,
                    "scope": "read write",
                    "state": state,
                }
            )
        )

    async def finish(self, state, code, session):
        pending = self.pending
        if (
            not pending
            or not code
            or not secrets.compare_digest(state, pending["state"])
            or not secrets.compare_digest(session, pending["session"])
            or time.monotonic() > pending["expires"]
        ):
            raise AppError("授权回调无效或已过期，请重新连接 NeoDB。")
        self.pending = None
        async with self.client_factory(pending["instance"]) as api:
            token = response_json(
                await api.request(
                    "POST",
                    "/oauth/token",
                    data={
                        "client_id": pending["app"]["client_id"],
                        "client_secret": pending["app"]["client_secret"],
                        "code": code,
                        "redirect_uri": CALLBACK,
                        "grant_type": "authorization_code",
                    },
                    retry=False,
                )
            )
        if not isinstance(token.get("access_token"), str) or not token["access_token"]:
            raise AppError("NeoDB 未返回有效的连接凭证。")
        return {"instance": pending["instance"], "token": token["access_token"]}
