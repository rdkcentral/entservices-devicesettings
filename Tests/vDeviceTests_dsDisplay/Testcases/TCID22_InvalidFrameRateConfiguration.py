"""
/**
 * @file TCID22_InvalidFrameRateConfiguration.py
 * @testcase TCID22_InvalidFrameRateConfiguration
 * @brief Reject a non-integer HDMI Output port for a frame-rate command.
 * @expected_result No HTTP acknowledgement or explicit HTTP 4xx; aspect and EDID remain unchanged.
 * @failure_criteria Any other HTTP status, transport failure, or changed/unreadable state.
 */
"""

import time

from utils import (
    SKIPPED, StimulusUnavailable, log_error, log_info,
    log_success, log_warning, log_with_timing,
)
from DSDisplay_Helpers import (
    CaseFailure, Unavailable, reject_invalid_vcomponent_configuration,
)


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID22_InvalidFrameRateConfiguration")
    try:
        reject_invalid_vcomponent_configuration(
            "hdmioutput_invalid_frame_rate_changed.yaml", verify_aspect=True,
        )
    except (Unavailable, StimulusUnavailable) as exc:
        log_warning(f"TCID22_InvalidFrameRateConfiguration Skipped: {exc}")
        return SKIPPED
    except CaseFailure as exc:
        log_error(f"TCID22_InvalidFrameRateConfiguration Failed: {exc}")
        return False
    elapsed_time = time.perf_counter() - start_time
    log_success(log_with_timing(
        "TCID22_InvalidFrameRateConfiguration Passed (aspect and EDID baselines preserved)",
        elapsed_time,
    ))
    return True
