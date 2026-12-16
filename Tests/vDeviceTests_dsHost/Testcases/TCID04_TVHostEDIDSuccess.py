"""
TCID04 - Verify successful host EDID retrieval on a TV.

Client APIs:
    org.rdk.AVInput.1.readEDID and org.rdk.AVInput.1.writeEDID are used to
    obtain and provision the existing HDMI Input EDID.
    org.rdk.DisplaySettings.1.readHostEDID is the DSHost client API under test.

Server API path:
    DisplaySettings::readHostEDID()
      -> IDeviceSettingsHost::GetEDID()
      -> dHostAIDLImpl::GetEDID()
      -> IHDMIInput::getEDID()

Pass criteria:
    AVInput returns a nonempty EDID of at most 256 bytes and accepts the same
    value for provisioning; DisplaySettings readHostEDID then returns those
    exact bytes, padded with zeros to the 256-byte host buffer.

Fail criteria:
    AVInput read or write fails, the source EDID is empty or exceeds 256 bytes,
    the DisplaySettings response is malformed or unsuccessful, or its decoded
    EDID does not exactly match the HDMI Input EDID before timeout.
"""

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
    log_info("Running TCID04_TVHostEDIDSuccess")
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

        expected_host_edid = expected.ljust(HOST_EDID_SIZE, b"\x00")
        deadline = time.monotonic() + EVENT_TIMEOUT
        while True:
            actual = read_host_edid()
            if actual == expected_host_edid:
                break
            if time.monotonic() >= deadline:
                raise CaseFailure(
                    "readHostEDID did not return the HDMI Input EDID through "
                    "dHostAIDLImpl before timeout"
                )
            time.sleep(0.5)

        log_info(
            f"Verified {len(expected)} HDMI Input EDID bytes through the "
            "TV dHostAIDLImpl path"
        )
    except CaseFailure as exc:
        log_error(f"TCID04_TVHostEDIDSuccess Failed: {exc}")
        return False

    log_success(log_with_timing(
        "TCID04_TVHostEDIDSuccess Passed",
        time.perf_counter() - start_time,
    ))
    return True
