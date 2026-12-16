"""Verify hotplug disconnect makes the STB AIDL EDID cache unavailable."""

import time

from DSHost_Helpers import (
    CaseFailure,
    UNKNOWN_EDID,
    establish_approved_edid,
    wait_for_host_edid,
)
from utils import (
    PORT0_DISCONNECT_YAML,
    log_error,
    log_info,
    log_success,
    log_with_timing,
    send_vcomponent_command,
)


REQUIRED_PROFILE = "STB"


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID02_STBHostEDIDDisconnect")
    failure = None
    try:
        establish_approved_edid()
        delivered, detail = send_vcomponent_command(PORT0_DISCONNECT_YAML)
        if not delivered:
            raise CaseFailure(f"HDMI Output disconnect stimulus failed: {detail}")
        wait_for_host_edid(
            UNKNOWN_EDID,
            "the DisplaySettings 'unknown' fallback after hotplug disconnect",
        )
        log_info(
            "Verified dHostAIDLImpl returns an unavailable EDID result after "
            "the HDMI Output cache is cleared"
        )
    except CaseFailure as exc:
        failure = str(exc)
    finally:
        try:
            establish_approved_edid()
        except CaseFailure as exc:
            recovery = f"approved EDID recovery failed: {exc}"
            failure = f"{failure}; {recovery}" if failure else recovery

    if failure:
        log_error(f"TCID02_STBHostEDIDDisconnect Failed: {failure}")
        return False
    log_success(log_with_timing(
        "TCID02_STBHostEDIDDisconnect Passed",
        time.perf_counter() - start_time,
    ))
    return True
