"""
/**
 * @file TCID19_UnknownVComponentCommand.py
 * @testcase TCID19_UnknownVComponentCommand
 * @brief Reject an unsupported command under the valid HDMI Output component key.
 * @expected_result No HTTP acknowledgement or explicit HTTP 4xx; EDID baseline remains unchanged.
 * @failure_criteria Any other HTTP status, transport failure, or changed/unreadable EDID.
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
    log_info("Running TCID19_UnknownVComponentCommand")
    try:
        reject_invalid_vcomponent_configuration(
            "hdmioutput_invalid_command.yaml",
        )
    except (Unavailable, StimulusUnavailable) as exc:
        log_warning(f"TCID19_UnknownVComponentCommand Skipped: {exc}")
        return SKIPPED
    except CaseFailure as exc:
        log_error(f"TCID19_UnknownVComponentCommand Failed: {exc}")
        return False
    elapsed_time = time.perf_counter() - start_time
    log_success(log_with_timing(
        "TCID19_UnknownVComponentCommand Passed (EDID baseline preserved)",
        elapsed_time,
    ))
    return True
