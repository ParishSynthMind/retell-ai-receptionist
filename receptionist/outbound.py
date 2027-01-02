"""Inbound only by default. Starting a phone call TO someone is refused unless ALLOW_OUTBOUND_CALLS=1.

Nothing in this repo dials out. This guard is here so that no script or later change can, by accident:
RetellAPI passes every request through it.
"""
from __future__ import annotations

import os
from typing import Optional


class OutboundDisabled(RuntimeError):
    pass


def outbound_enabled(env: Optional[dict] = None) -> bool:
    return (env if env is not None else os.environ).get("ALLOW_OUTBOUND_CALLS", "") == "1"


def is_outbound_request(method: str, path: str) -> bool:
    """Creating a phone call (or a batch of them) is how Retell is told to dial a number. Web calls are inbound."""
    return method.upper() == "POST" and path.rstrip("/").split("?")[0] in (
        "/create-phone-call", "/v2/create-phone-call", "/create-batch-call", "/v2/create-batch-call")


def check_request(method: str, path: str, env: Optional[dict] = None) -> None:
    if is_outbound_request(method, path) and not outbound_enabled(env):
        raise OutboundDisabled(f"{method} {path} would place an outbound call. This receptionist is inbound "
                               "only; set ALLOW_OUTBOUND_CALLS=1 to allow it on purpose.")
