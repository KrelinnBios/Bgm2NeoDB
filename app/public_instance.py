"""Network boundary for browser-configured public NeoDB instances."""

import asyncio
import ipaddress
import socket

import httpx

from app.errors import AppError

# A local TUN proxy can deliberately return these DNS addresses for public hosts.
_FAKE_IP_NETWORK = ipaddress.ip_network("198.18.0.0/15")


async def public_addresses(host: str) -> tuple[str, ...]:
    results = await asyncio.to_thread(socket.getaddrinfo, host, 443, type=socket.SOCK_STREAM)
    addresses = []
    for result in results:
        address = ipaddress.ip_address(result[4][0])
        address = getattr(address, "ipv4_mapped", None) or address
        if (
            address.is_multicast
            or address.is_reserved
            or not (address.is_global or address in _FAKE_IP_NETWORK)
        ):
            raise ValueError("NeoDB instance address is not public")
        addresses.append(str(address))
    if not addresses:
        raise ValueError("NeoDB instance has no addresses")
    return tuple(dict.fromkeys(addresses))


class PublicInstanceTransport(httpx.AsyncBaseTransport):
    """Connect to the checked IP without a second DNS lookup; retain TLS hostname."""

    def __init__(self, base: str, transport: httpx.AsyncBaseTransport):
        self._origin = self._origin_for(httpx.URL(base))
        self._transport = transport

    @staticmethod
    def _origin_for(url: httpx.URL) -> tuple[str, bytes, int | None]:
        return url.scheme, url.raw_host, url.port

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        url = request.url
        if (
            self._origin_for(url) != self._origin
            or url.scheme != "https"
            or url.port not in (None, 443)
            or not url.host
            or url.userinfo
        ):
            raise AppError("NeoDB API 只能连接 HTTPS 公网实例。")
        hostname = url.raw_host.decode("ascii")
        try:
            addresses = await public_addresses(hostname)
        except (ValueError, OSError):
            raise AppError("NeoDB 实例未解析到允许连接的公网地址，已停止请求。") from None
        for index, address in enumerate(addresses):
            headers = request.headers.copy()
            headers["Host"] = url.netloc.decode("ascii")
            checked_request = httpx.Request(
                request.method,
                url.copy_with(host=address),
                headers=headers,
                stream=request.stream,
                extensions={**request.extensions, "sni_hostname": hostname},
            )
            try:
                return await self._transport.handle_async_request(checked_request)
            except (httpx.ConnectError, httpx.ConnectTimeout):
                if index == len(addresses) - 1:
                    raise
        raise AssertionError("public_addresses must return at least one address")

    async def aclose(self) -> None:
        await self._transport.aclose()
