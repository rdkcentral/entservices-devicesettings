"""
/**
 * @file TCID13_PostHotplugDisplayApiHealth.py
 * @testcase TCID13_PostHotplugDisplayApiHealth
 * @brief Verify mapped Display APIs remain healthy immediately after hotplug.
 * @precondition HDMI0, the approved hotplug and EDID fixtures are available.
 * @details
 *   1. Establish EDID.
 *   2. Post connected hotplug.
 *   3. Verify raw EDID and repeater queries remain valid.
 * @expected_result Exact EDID bytes and a typed false repeater result.
 * @dependencies DSDisplay_Curl.py, DSDisplay_Helpers.py, utils.py, SuiteManager.py
 */
"""

import time
from utils import (
    SKIPPED, StimulusUnavailable, log_error, log_info,
    log_success, log_warning, log_with_timing,
)
from DSDisplay_Helpers import (
    CaseFailure, Unavailable, capture_edid_baseline, hotplug, read_edid, repeater,
)


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID13_PostHotplugDisplayApiHealth")
    try:
        baseline = capture_edid_baseline()
        hotplug()
        read_edid(baseline)
        repeater()
    except (Unavailable, StimulusUnavailable) as exc:
        log_warning(f"TCID13_PostHotplugDisplayApiHealth Skipped: {exc}")
        return SKIPPED
    except CaseFailure as exc:
        log_error(f"TCID13_PostHotplugDisplayApiHealth Failed: {exc}")
        return False
    elapsed_time = time.perf_counter() - start_time
    log_success(log_with_timing("TCID13_PostHotplugDisplayApiHealth Passed", elapsed_time))
    return True
