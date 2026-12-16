"""Verify dHostAIDLImpl returns a supported persisted MS12 configuration."""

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
