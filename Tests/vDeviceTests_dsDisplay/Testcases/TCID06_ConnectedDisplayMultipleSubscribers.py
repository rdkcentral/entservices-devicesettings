"""
/**
 * @file TCID06_ConnectedDisplayMultipleSubscribers.py
 * @testcase TCID06_ConnectedDisplayMultipleSubscribers
 * @brief Verify one hotplug notification is independently routed to two listeners.
 * @json_rpc_plugins org.rdk.DisplaySettings: register for connectedVideoDisplaysUpdated.
 * @precondition HDMI0 and persistent WebSocket subscriptions are available.
 * @details
 *   1. Register listeners A and B.
 *   2. Post the approved connected hotplug configuration once.
 *   3. Verify each listener receives its own correctly routed HDMI0 notification.
 * @expected_result Both listeners receive connectedVideoDisplays=["HDMI0"].
 * @pass_criteria Both event routes and payloads match independently.
 * @failure_criteria Either registration fails or either event is absent/malformed.
 * @cleanup Close both persistent listeners.
 * @dependencies DSDisplay_Curl.py, DSDisplay_Helpers.py, utils.py, SuiteManager.py
 */
"""

import time
from utils import (
    SKIPPED, StimulusUnavailable, log_error, log_info,
    log_success, log_warning, log_with_timing,
)
from DSDisplay_Helpers import CaseFailure, Unavailable, expect_event, hotplug, listener


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID06_ConnectedDisplayMultipleSubscribers")
    try:
        first = listener("TCID06_A")
        try:
            second = listener("TCID06_B")
            try:
                hotplug()
                expect_event(first, connected=True)
                expect_event(second, connected=True)
            finally:
                second.close()
        finally:
            first.close()
    except (Unavailable, StimulusUnavailable) as exc:
        log_warning(f"TCID06_ConnectedDisplayMultipleSubscribers Skipped: {exc}")
        return SKIPPED
    except CaseFailure as exc:
        log_error(f"TCID06_ConnectedDisplayMultipleSubscribers Failed: {exc}")
        return False
    elapsed_time = time.perf_counter() - start_time
    log_success(log_with_timing(
        "TCID06_ConnectedDisplayMultipleSubscribers Passed", elapsed_time,
    ))
    return True
