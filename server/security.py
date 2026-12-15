import ipaddress
import socket
from urllib.parse import urlparse

from .config import ALLOW_PRIVATE_URLS


def check_url(url: str) -> None:
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError(f"Invalid URL: {url}")
    if ALLOW_PRIVATE_URLS:      # local PC-te localhost test korar jonne allowed
        return
    try:
        for info in socket.getaddrinfo(p.hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise ValueError("Blocked: private/internal address")
    except socket.gaierror:
        raise ValueError("Cannot resolve host")
