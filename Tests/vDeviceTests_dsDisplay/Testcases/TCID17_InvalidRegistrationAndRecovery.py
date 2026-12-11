"""
/**
 * @file TCID17_InvalidRegistrationAndRecovery.py
 * @testcase TCID17_InvalidRegistrationAndRecovery
 * @brief Check malformed registrations and verify a valid registration still succeeds.
 * @precondition Persistent event transport available; known valid event is
 *   `connectedVideoDisplaysUpdated`.
 * @details
 *   1. Attempt registration with an empty event name, missing event field, and null listener ID,
 *     separately.
 *   2. Require explicit rejection.
 *   3. Register a valid listener and verify no stale event is replayed.
 * @expected_result Every malformed request rejects and valid registration returns an ACK.
 * @dependencies DSDisplay_Curl.py, DSDisplay_Helpers.py, utils.py, SuiteManager.py
 */
"""

import time
from utils import (
    SKIPPED, StimulusUnavailable, log_error, log_info,
    log_success, log_warning, log_with_timing,
)
from DSDisplay_Helpers import (
    CaseFailure, DISPLAY, Unavailable, expect_quiet, expect_rejected, listener,
)


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID17_InvalidRegistrationAndRecovery")
    try:
        for params in (
            {"event": "", "id": "ID_invalid_empty"},
            {"id": "ID_invalid_missing"},
            {"event": "connectedVideoDisplaysUpdated", "id": None},
        ):
            expect_rejected(f"{DISPLAY}.register", params)
        connection = listener("TCID17")
        try:
            expect_quiet(connection, seconds=0.5)
        finally:
            connection.close()
    except (Unavailable, StimulusUnavailable) as exc:
        log_warning(f"TCID17_InvalidRegistrationAndRecovery Skipped: {exc}")
        return SKIPPED
    except CaseFailure as exc:
        log_error(f"TCID17_InvalidRegistrationAndRecovery Failed: {exc}")
        return False
    elapsed_time = time.perf_counter() - start_time
    log_success(log_with_timing("TCID17_InvalidRegistrationAndRecovery Passed", elapsed_time))
    return True
