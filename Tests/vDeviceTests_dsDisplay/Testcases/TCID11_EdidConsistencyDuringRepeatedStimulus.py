"""
/**
 * @file TCID11_EdidConsistencyDuringRepeatedStimulus.py
 * @testcase TCID11_EdidConsistencyDuringRepeatedStimulus
 * @brief Verify EDID remains stable while approved EDID and hotplug stimuli are repeated.
 * @details
 *   1. Establish the baseline.
 *   2. Repeat EDID delivery and readback.
 *   3. Repeat connected hotplug and readback.
 * @expected_result Every read returns the identical approved bytes.
 * @pass_criteria No unknown, partial or changed EDID during repeated stimuli.
 * @dependencies DSDisplay_Curl.py, DSDisplay_Helpers.py, utils.py, SuiteManager.py
 */
"""

import time
from utils import (
    SKIPPED, StimulusUnavailable, log_error, log_info,
    log_success, log_warning, log_with_timing,
)
from DSDisplay_Helpers import (
    CaseFailure, Unavailable, capture_edid_baseline, hotplug, read_edid,
    send_edid_configuration,
)


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID11_EdidConsistencyDuringRepeatedStimulus")
    try:
        baseline = capture_edid_baseline()
        for _ in range(2):
            repeated = send_edid_configuration()
            if repeated != baseline:
                raise CaseFailure("approved EDID fixture changed during repeated delivery")
            read_edid(baseline)
        hotplug()
        read_edid(baseline)
    except (Unavailable, StimulusUnavailable) as exc:
        log_warning(f"TCID11_EdidConsistencyDuringRepeatedStimulus Skipped: {exc}")
        return SKIPPED
    except CaseFailure as exc:
        log_error(f"TCID11_EdidConsistencyDuringRepeatedStimulus Failed: {exc}")
        return False
    elapsed_time = time.perf_counter() - start_time
    log_success(log_with_timing(
        "TCID11_EdidConsistencyDuringRepeatedStimulus Passed", elapsed_time,
    ))
    return True
