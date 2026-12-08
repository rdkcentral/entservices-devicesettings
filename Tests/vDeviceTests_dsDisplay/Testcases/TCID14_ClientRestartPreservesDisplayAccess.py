"""
/**
 * @file TCID14_ClientRestartPreservesDisplayAccess.py
 * @testcase TCID14_ClientRestartPreservesDisplayAccess
 * @brief Verify event registration and EDID access recover after a DisplaySettings restart.
 * @details
 *   1. Establish EDID and restart only DisplaySettings.
 *   2. Register a fresh event listener and verify no stale event is replayed.
 *   3. Re-deliver and read the approved EDID.
 * @expected_result Registration succeeds and exact EDID remains accessible.
 * @dependencies DSDisplay_Curl.py, DSDisplay_Helpers.py, utils.py, SuiteManager.py
 */
"""

import time
from utils import (
    SKIPPED, StimulusUnavailable, log_error, log_info,
    log_success, log_warning, log_with_timing,
)
from DSDisplay_Helpers import (
    CaseFailure, Unavailable, capture_edid_baseline, expect_quiet, listener, read_edid,
    restart_display_settings_client, send_edid_configuration,
)


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID14_ClientRestartPreservesDisplayAccess")
    try:
        baseline = capture_edid_baseline()
        restart_display_settings_client()
        connection = listener("TCID14")
        try:
            expect_quiet(connection, seconds=0.5)
            repeated = send_edid_configuration()
            if repeated != baseline:
                raise CaseFailure("approved EDID changed across client restart")
            read_edid(baseline)
        finally:
            connection.close()
    except (Unavailable, StimulusUnavailable) as exc:
        log_warning(f"TCID14_ClientRestartPreservesDisplayAccess Skipped: {exc}")
        return SKIPPED
    except CaseFailure as exc:
        log_error(f"TCID14_ClientRestartPreservesDisplayAccess Failed: {exc}")
        return False
    elapsed_time = time.perf_counter() - start_time
    log_success(log_with_timing("TCID14_ClientRestartPreservesDisplayAccess Passed", elapsed_time))
    return True
