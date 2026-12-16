"""Shared response parsing for APIs backed by DSHost."""

import base64
import binascii
import json
import os
from pathlib import Path
import re
import time

import DSHost_Curl as DSHostApis
from utils import (
    DSHOST_EDID_CONFIG,
    EVENT_TIMEOUT,
    log_info,
    log_warning,
    send_curl_command,
    send_vcomponent_command,
)


UNKNOWN_EDID = b"unknown"
SUPPORTED_MS12_CONFIGS = {
    "CONFIG_Z",
    "CONFIG_X",
    "CONFIG_Y",
    "CONFIG_NONE",
}


class CaseFailure(AssertionError):
    pass


class Unavailable(RuntimeError):
    pass


def jsonrpc_envelope(response, expected_id=42):
    try:
        body = json.loads(response)
    except (TypeError, ValueError):
        return None
    if (
        not isinstance(body, dict)
        or body.get("jsonrpc") != "2.0"
        or type(body.get("id")) is not type(expected_id)
        or body.get("id") != expected_id
        or ("result" in body) == ("error" in body)
    ):
        return None
    return body


def successful_result(response, expected_id=42):
    body = jsonrpc_envelope(response, expected_id)
    if body is None:
        return None
    result = body.get("result")
    if not isinstance(result, dict) or result.get("success") is not True:
        return None
    return result


def parse_host_edid(response, expected_id=42):
    result = successful_result(response, expected_id)
    value = result.get("EDID") if result is not None else None
    if not isinstance(value, str):
        return None
    try:
        return base64.b64decode(value + "=" * (-len(value) % 4), validate=True)
    except (binascii.Error, ValueError, TypeError):
        return None


def parse_avinput_edid(response, expected_id=42):
    result = successful_result(response, expected_id)
    value = result.get("EDID") if result is not None else None
    if not isinstance(value, str) or not value:
        return None
    try:
        decoded = base64.b64decode(value + "=" * (-len(value) % 4), validate=True)
    except (binascii.Error, ValueError, TypeError):
        return None
    return value, decoded


def parse_ms12_config(response, expected_id=42):
    result = successful_result(response, expected_id)
    value = result.get("ms12config") if result is not None else None
    return value if isinstance(value, str) else None


def load_approved_edid_configuration():
    return load_edid_configuration(Path(DSHOST_EDID_CONFIG), "approved")


def load_edid_configuration(path, description):
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise CaseFailure(
            f"Cannot read {description} EDID configuration {path}: {exc}"
        ) from exc

    source = "\n".join(
        line.split("#", 1)[0].rstrip()
        for line in source.splitlines()
        if line.split("#", 1)[0].strip()
    )
    match = re.fullmatch(
        r"hdmioutput:\n"
        r"  command: *edid_read\n"
        r"(?:  description: *[^\n]*\n)?"
        r"  params:\n"
        r"    port: *([0-9]+)\n"
        r"    data: *\[([^\[\]]*)\]\s*",
        source,
    )
    if match is None:
        raise CaseFailure(
            f"{path}: expected the hdmioutput/edid_read configuration layout"
        )
    values = match.group(2).strip()
    if re.fullmatch(
        r"(?:0[xX][0-9a-fA-F]+|[0-9]+)"
        r"(?:\s*,\s*(?:0[xX][0-9a-fA-F]+|[0-9]+))*\s*,?",
        values,
    ) is None:
        raise CaseFailure(f"{path}: EDID data must be a nonempty integer byte list")
    data = bytes(
        int(value.strip(), 16 if value.strip().lower().startswith("0x") else 10)
        for value in values.rstrip(",").split(",")
    )
    port = int(match.group(1))
    if port != 0:
        raise CaseFailure(f"{path}: only the approved HDMI Output port 0 is supported")
    return path, data


def read_host_edid(expected_id=42):
    response = send_curl_command(DSHostApis.read_host_edid(request_id=expected_id))
    log_info(f"readHostEDID response: {response}")
    data = parse_host_edid(response, expected_id)
    if data is None:
        raise CaseFailure("readHostEDID returned an invalid or unsuccessful response")
    return data


def read_ms12_config(expected_id=42):
    response = send_curl_command(
        DSHostApis.get_supported_ms12_config(request_id=expected_id)
    )
    log_info(f"getSupportedMS12Config response: {response}")
    config = parse_ms12_config(response, expected_id)
    if config is None:
        raise CaseFailure("getSupportedMS12Config returned an invalid response")
    if config not in SUPPORTED_MS12_CONFIGS:
        raise CaseFailure(f"Unsupported MS12 configuration value: {config!r}")
    return config


def response_rejected(response, expected_id=42):
    body = jsonrpc_envelope(response, expected_id)
    if body is None:
        return False
    if "error" in body:
        error = body["error"]
        return (
            isinstance(error, dict)
            and type(error.get("code")) is int
            and isinstance(error.get("message"), str)
        )
    result = body.get("result")
    return isinstance(result, dict) and result.get("success") is False


def establish_approved_edid():
    from utils import PORT0_HOTPLUG_YAML

    log_info(f"Sending connected hotplug stimulus: {PORT0_HOTPLUG_YAML}")
    delivered, detail = send_vcomponent_command(PORT0_HOTPLUG_YAML)
    if not delivered:
        raise CaseFailure(f"HDMI Output connected hotplug stimulus failed: {detail}")

    path, expected = load_approved_edid_configuration()
    log_info(f"Sending approved DSDisplay EDID configuration unchanged: {path}")
    delivered, detail = send_vcomponent_command(path)
    if not delivered:
        raise CaseFailure(f"HDMI Output EDID stimulus failed: {detail}")

    return wait_for_host_edid(expected, "exact approved EDID")


def wait_for_host_edid(expected, description):
    deadline = time.monotonic() + EVENT_TIMEOUT
    while True:
        actual = read_host_edid()
        if actual == expected:
            return expected
        if time.monotonic() >= deadline:
            raise CaseFailure(
                f"DSHost did not expose {description} before timeout; "
                f"expected {len(expected)} bytes, received {len(actual)} bytes"
            )
        time.sleep(0.5)


def unavailable_scenario(reason):
    raise Unavailable(
        f"{reason}; do not synthesize or modify EDID values outside the approved "
        "DSDisplay configuration"
    )
