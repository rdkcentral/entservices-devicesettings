"""
TCID01 - Verify successful host EDID retrieval on an STB.

Client API:
    org.rdk.DisplaySettings.1.readHostEDID

Server API path:
    DisplaySettings::readHostEDID()
      -> IDeviceSettingsHost::GetEDID()
      -> dHostAIDLImpl::GetEDID()
      -> HdmiOutputHelper::GetEdid()

Pass criteria:
    After connected-hotplug and approved EDID stimuli, readHostEDID succeeds and
    its decoded bytes exactly match the approved HDMI Output EDID.

Fail criteria:
    The stimulus cannot be delivered, the JSON-RPC response is invalid or
    unsuccessful, the EDID remains unavailable, or any returned byte differs
    from the approved EDID.
"""

import time

from DSHost_Helpers import CaseFailure, establish_approved_edid
from utils import log_error, log_info, log_success, log_with_timing


REQUIRED_PROFILE = "STB"


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID01_STBHostEDIDSuccess")
    try:
        expected = establish_approved_edid()
        log_info(
            f"Verified {len(expected)} approved EDID bytes through "
            "dHostAIDLImpl::GetEDID"
        )
    except CaseFailure as exc:
        log_error(f"TCID01_STBHostEDIDSuccess Failed: {exc}")
        return False

    log_success(log_with_timing(
        "TCID01_STBHostEDIDSuccess Passed",
        time.perf_counter() - start_time,
    ))
    return True
