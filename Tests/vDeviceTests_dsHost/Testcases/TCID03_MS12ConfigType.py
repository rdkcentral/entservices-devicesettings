"""
TCID03 - Verify retrieval of the persisted MS12 configuration.

Client API:
    org.rdk.DisplaySettings.1.getSupportedMS12Config

Server API path:
    DisplaySettings::getSupportedMS12Config()
      -> IDeviceSettingsHost::GetMS12ConfigType()
      -> dHostAIDLImpl::GetMS12ConfigType()
      -> HostPersistence::getDefaultProperty("MS12.Config.Type")

Pass criteria:
    The JSON-RPC call succeeds and returns CONFIG_Z, CONFIG_X, CONFIG_Y, or
    CONFIG_NONE. When DSHOST_EXPECTED_MS12_CONFIG is set, the returned value
    must exactly equal that configured expectation.

Fail criteria:
    The response is malformed or unsuccessful, ms12config is missing or not a
    string, the value is outside the supported set, or it differs from the
    explicitly configured expected value.
"""

import os
import time

from DSHost_Helpers import CaseFailure, read_ms12_config
from utils import log_error, log_info, log_success, log_with_timing


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID03_MS12ConfigType")
    try:
        config = read_ms12_config()
        expected = os.environ.get("DSHOST_EXPECTED_MS12_CONFIG", "").strip()
        if expected and config != expected:
            raise CaseFailure(
                f"expected persisted MS12 value {expected!r}, received {config!r}"
            )
        if expected:
            log_info(f"Verified exact persisted MS12 configuration: {config}")
        else:
            log_info(
                f"Verified supported persisted MS12 configuration: {config}; "
                "set DSHOST_EXPECTED_MS12_CONFIG for exact target validation"
            )
    except CaseFailure as exc:
        log_error(f"TCID03_MS12ConfigType Failed: {exc}")
        return False

    log_success(log_with_timing(
        "TCID03_MS12ConfigType Passed",
        time.perf_counter() - start_time,
    ))
    return True
