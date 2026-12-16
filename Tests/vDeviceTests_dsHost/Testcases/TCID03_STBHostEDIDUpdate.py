"""
TCID05 - Verify a second EDID stimulus is reflected by host EDID retrieval on an STB.

Client API:
    org.rdk.DisplaySettings.1.readHostEDID

Server API path:
    DisplaySettings::readHostEDID()
      -> IDeviceSettingsHost::GetEDID()
      -> dHostAIDLImpl::GetEDID()
      -> HdmiOutputHelper::GetEdid()

Pass criteria:
    After the approved EDID is established, sending a second edid_read command
    with different EDID data makes readHostEDID return exactly the new bytes.

Fail criteria:
    The alternate EDID is identical to the approved EDID, a stimulus cannot be
    delivered, the JSON-RPC response is invalid or unsuccessful, or the returned
    bytes do not match the alternate EDID before timeout. The approved EDID must
    also be restorable during cleanup.
"""

from pathlib import Path
import time

from DSHost_Helpers import (
    CaseFailure,
    establish_approved_edid,
    load_edid_configuration,
    wait_for_host_edid,
)
from utils import (
    DSHOST_ALT_EDID_CONFIG,
    log_error,
    log_info,
    log_success,
    log_with_timing,
    send_vcomponent_command,
)


REQUIRED_PROFILE = "STB"


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID03_STBHostEDIDUpdate")
    failure = None
    try:
        approved = establish_approved_edid()
        path, alternate = load_edid_configuration(
            Path(DSHOST_ALT_EDID_CONFIG), "alternate"
        )
        if alternate == approved:
            raise CaseFailure(
                f"{path}: alternate EDID must differ from the approved EDID"
            )

        log_info(f"Sending alternate EDID configuration unchanged: {path}")
        delivered, detail = send_vcomponent_command(path)
        if not delivered:
            raise CaseFailure(f"HDMI Output alternate EDID stimulus failed: {detail}")
        wait_for_host_edid(alternate, "exact alternate EDID")
        log_info(
            f"Verified {len(alternate)} alternate EDID bytes through "
            "dHostAIDLImpl::GetEDID"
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
        log_error(f"TCID05_STBHostEDIDUpdate Failed: {failure}")
        return False
    log_success(log_with_timing(
        "TCID05_STBHostEDIDUpdate Passed",
        time.perf_counter() - start_time,
    ))
    return True
