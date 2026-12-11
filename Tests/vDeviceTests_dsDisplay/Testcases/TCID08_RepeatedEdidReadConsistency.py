"""
/**
 * @file TCID08_RepeatedEdidReadConsistency.py
 * @testcase TCID08_RepeatedEdidReadConsistency
 * @brief Verify sequential and concurrent reads use the same cached sink EDID.
 * @json_rpc_plugins `org.rdk.DisplaySettings`: sequential and concurrent READ_EDID calls plus
 *   one REPEATER call.
 * @precondition Deliver A once; do not change HPD or resend EDID during the read loop.
 * @details
 *   1. Send READ_EDID three times and compare decoded bytes.
 *   2. Send REPEATER, then a final READ_EDID.
 *   3. Issue four concurrent READ_EDID requests with distinct request IDs.
 *   4. Check every response ID and payload without redelivering EDID.
 * @api_mapping `GetDisplayEdidBytes` and `GetDisplayEdid` consume the cache created by `onEDID`.
 * @expected_result Every read:
 *   `{"jsonrpc":"2.0","id":1,"result":{"EDID":"<base64(A)>","success":true}}`. REPEATER:
 *   `{"jsonrpc":"2.0","id":1,"result":{"HdcpRepeater":false,"success":true}}`.
 * @pass_criteria All sequential and concurrent EDID results decode to identical A, every response
 *   echoes its request ID, and repeater is `{"HdcpRepeater":false,"success":true}`.
 * @failure_criteria GLOBAL_RESPONSE_FAILURE; EDID_UNKNOWN, REJECT, different decoded bytes between
 *   reads, or incorrect repeater fields. Parser failure or cache refill undermining the intended
 *   warm-cache test also fails.
 * @cleanup None beyond common teardown.
 * @dependencies DSDisplay_Curl.py, DSDisplay_Helpers.py, utils.py, SuiteManager.py
 */
"""

import time
from concurrent.futures import ThreadPoolExecutor

import DSDisplay_Curl as DSDisplayApis
from utils import (
    SKIPPED, StimulusUnavailable, log_error, log_info,
    log_success, log_warning, log_with_timing, send_curl_command,
)
from DSDisplay_Helpers import (
    CaseFailure, Unavailable, capture_edid_baseline, check, edid_bytes, read_edid, repeater,
)

REQUEST_IDS = (801, 802, 803, 804)


def _read_edid(request_id):
    response = send_curl_command(DSDisplayApis.raw_display(
        "readEDID", timeout=5, request_id=request_id,
    ))
    return request_id, edid_bytes(response, expected_id=request_id)


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID08_RepeatedEdidReadConsistency")
    try:
        baseline = capture_edid_baseline()
        for _ in range(3):
            read_edid(baseline)
        repeater()
        read_edid(baseline)
        with ThreadPoolExecutor(max_workers=len(REQUEST_IDS)) as executor:
            results = list(executor.map(_read_edid, REQUEST_IDS))
        for request_id, actual in results:
            check(actual is not None, f"request {request_id}: invalid response or request ID")
            check(
                actual == baseline,
                f"request {request_id}: concurrent EDID differs from the approved baseline",
            )
    except (Unavailable, StimulusUnavailable) as exc:
        log_warning(f"TCID08_RepeatedEdidReadConsistency Skipped: {exc}")
        return SKIPPED
    except CaseFailure as exc:
        log_error(f"TCID08_RepeatedEdidReadConsistency Failed: {exc}")
        return False
    elapsed_time = time.perf_counter() - start_time
    log_success(log_with_timing("TCID08_RepeatedEdidReadConsistency Passed", elapsed_time))
    return True
