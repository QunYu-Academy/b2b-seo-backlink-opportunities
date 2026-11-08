"""Offline Public Suffix List matching; keeps hosts and tenant sites auditable."""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import urlsplit


def host_of(value: str) -> str:
    value = value.strip()
    parsed = urlsplit(value if "://" in value else "https://" + value)
    if parsed.scheme.lower() not in {"http", "https"} or parsed.username or parsed.password:
        raise ValueError("Expected a public HTTP(S) URL without credentials")
    host = (parsed.hostname or "").lower().rstrip(".").encode("idna").decode("ascii")
    if not host or "." not in host or any(c.isspace() for c in host):
        raise ValueError("Missing or invalid source hostname")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError("IP literals are not referring domains")
    if host.endswith((".localhost", ".local", ".internal")):
        raise ValueError("Local hostnames are not referring domains")
    return host


class SuffixList:
    def __init__(self, path: Path, *, tenant_suffixes: Iterable[str] = ()) -> None:
        self.public: set[str] = set()
        self.private: set[str] = set()
        private = False
        for raw in path.read_text(encoding="utf-8").splitlines():
            if "BEGIN PRIVATE DOMAINS" in raw:
                private = True
            rule = raw.strip()
            if not rule or rule.startswith("//"):
                continue
            prefix = "!" if rule.startswith("!") else "*." if rule.startswith("*.") else ""
            core = rule[len(prefix):].encode("idna").decode("ascii").lower()
            (self.private if private else self.public).add(prefix + core)
        for suffix in tenant_suffixes:
            normalized = host_of(suffix)
            self.registered(normalized)
            self.private.add(normalized)
        self.all_rules = self.public | self.private

    def registered(self, host: str, *, private: bool = False) -> str:
        labels = host.split(".")
        rules = self.all_rules if private else self.public
        suffix_length = 1
        for index in range(len(labels)):
            candidate = ".".join(labels[index:])
            if "!" + candidate in rules:
                suffix_length = len(labels) - index - 1
                break
            if candidate in rules:
                suffix_length = max(suffix_length, len(labels) - index)
            if index > 0 and "*." + candidate in rules:
                suffix_length = max(suffix_length, len(labels) - index + 1)
        if len(labels) <= suffix_length:
            raise ValueError("A public suffix alone is not a registrable website")
        return ".".join(labels[-suffix_length - 1:])
