"""VCIO reserved management guest protection, independent of token privileges."""
from __future__ import annotations
import re
import os
from typing import Any


def enforce_protected_resources(arguments: dict[str, Any]) -> None:
    # Deployment identifiers are private runtime settings, never source constants.
    # Guest administration fails closed until the management-resource policy exists.
    raw_ids = os.getenv("VCIO_PROTECTED_GUEST_IDS", "")
    ids = {s.strip() for s in raw_ids.split(",") if s.strip()}
    names = {s.strip().casefold() for s in os.getenv("VCIO_PROTECTED_GUEST_NAMES", "").split(",") if s.strip()}
    if not ids or any(not re.fullmatch(r"[1-9][0-9]{0,8}", s) for s in ids) or not names:
        if any(k in arguments for k in ("vmid", "source_vmid", "target_vmid", "selector")):
            raise PermissionError("Protected management-guest policy is not configured")
    reserved = {int(s) for s in ids if re.fullmatch(r"[1-9][0-9]{0,8}", s)}
    for key in ("vmid", "source_vmid", "target_vmid"):
        value = str(arguments.get(key, ""))
        if re.fullmatch(r"[0-9]+", value) and int(value) in reserved:
            raise PermissionError("Management guest is protected from MCP administration")
    selector = arguments.get("selector")
    if isinstance(selector, str):
        for item in selector.split(","):
            item = item.strip().casefold()
            tail = re.split(r"[:/]", item)[-1]
            if tail in names | {"all", "*"} or (re.fullmatch(r"[0-9]+", tail) and int(tail) in reserved):
                raise PermissionError("Selector includes or may include a protected management guest")


def enforce_protected_job(job: dict[str, Any]) -> None:
    metadata = job.get("metadata")
    if isinstance(metadata, dict):
        enforce_protected_resources(metadata)
    recipe = job.get("retry_spec")
    if isinstance(recipe, dict) and isinstance(recipe.get("params"), dict):
        enforce_protected_resources(recipe["params"])
