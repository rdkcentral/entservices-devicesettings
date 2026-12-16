"""Verify the STB dHostAIDLImpl success path returns the approved EDID."""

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
