"""Verify the TV DSHost path reads EDID from the HDMI Input AIDL service."""

import time

import DSHost_Curl as DSHostApis
from DSHost_Helpers import (
    CaseFailure,
    parse_avinput_edid,
    read_host_edid,
    successful_result,
)
from utils import (
    EVENT_TIMEOUT,
    log_error,
    log_info,
    log_success,
    log_with_timing,
    send_curl_command,
)


ADDITIONAL_CALLSIGNS = ["org.rdk.AVInput"]
REQUIRED_PROFILE = "TV"
PORT = 0
HOST_EDID_SIZE = 256


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID08_TVHdmiInputHostEDIDRead")
    try:
        response = send_curl_command(DSHostApis.read_avinput_edid(PORT))
        parsed = parse_avinput_edid(response)
        if parsed is None:
            raise CaseFailure("AVInput.readEDID returned an invalid or empty EDID")
        encoded_edid, expected = parsed
        if len(expected) > HOST_EDID_SIZE:
            raise CaseFailure(
                f"HDMI Input EDID is {len(expected)} bytes; readHostEDID supports "
                f"at most {HOST_EDID_SIZE}"
            )

        write_response = send_curl_command(
            DSHostApis.write_avinput_edid(encoded_edid, PORT)
        )
        if successful_result(write_response) is None:
            raise CaseFailure("AVInput.writeEDID did not accept the existing EDID")

        verify_response = send_curl_command(DSHostApis.read_avinput_edid(PORT))
        verified = parse_avinput_edid(verify_response)
        if verified is None or verified[1] != expected:
            raise CaseFailure("AVInput EDID changed after the write/read round trip")

        expected_host_edid = expected.ljust(HOST_EDID_SIZE, b"\x00")
        deadline = time.monotonic() + EVENT_TIMEOUT
        while True:
            actual = read_host_edid()
            if actual == expected_host_edid:
                break
            if time.monotonic() >= deadline:
                raise CaseFailure(
                    "readHostEDID did not return the HDMI Input EDID through the "
                    "TV dHostAIDLImpl path before timeout"
                )
            time.sleep(0.5)

        log_info(
            f"Verified {len(expected)} HDMI Input EDID bytes through the "
            f"{len(expected_host_edid)}-byte readHostEDID response"
        )
    except CaseFailure as exc:
        log_error(f"TCID08_TVHdmiInputHostEDIDRead Failed: {exc}")
        return False

    log_success(log_with_timing(
        "TCID08_TVHdmiInputHostEDIDRead Passed",
        time.perf_counter() - start_time,
    ))
    return True
