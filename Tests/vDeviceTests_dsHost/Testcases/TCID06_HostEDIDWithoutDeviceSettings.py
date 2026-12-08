"""Verify readHostEDID fallback and recovery while DeviceSettings is unavailable."""

import time

import DSHost_Curl as DSHostApis
from DSHost_Helpers import (
    CaseFailure,
    UNKNOWN_EDID,
    establish_approved_edid,
    parse_host_edid,
    read_host_edid,
)
from utils import (
    PLUGIN_INIT_WAIT,
    PORT0_HOTPLUG_YAML,
    activate_plugin,
    deactivate_plugin,
    log_error,
    log_info,
    log_success,
    log_with_timing,
    send_curl_command,
    send_vcomponent_command,
)


DEVICE_SETTINGS = "org.rdk.DeviceSettings"
REQUIRED_PROFILE = "STB"


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID06_HostEDIDWithoutDeviceSettings")
    device_settings_active = True
    failure = None

    try:
        if not deactivate_plugin(DEVICE_SETTINGS):
            raise CaseFailure("Could not deactivate DeviceSettings")
        device_settings_active = False

        response = send_curl_command(DSHostApis.read_host_edid())
        log_info(f"readHostEDID without DeviceSettings response: {response}")
        if parse_host_edid(response) != UNKNOWN_EDID:
            raise CaseFailure(
                "readHostEDID did not return the documented base64 'unknown' fallback"
            )

        if not activate_plugin(DEVICE_SETTINGS):
            raise CaseFailure("Could not reactivate DeviceSettings")
        device_settings_active = True
        time.sleep(PLUGIN_INIT_WAIT)

        send_vcomponent_command(PORT0_HOTPLUG_YAML)
        expected = establish_approved_edid()
        if read_host_edid() != expected:
            raise CaseFailure("readHostEDID did not recover after DeviceSettings activation")
    except CaseFailure as exc:
        failure = str(exc)
    finally:
        if not device_settings_active:
            if activate_plugin(DEVICE_SETTINGS):
                time.sleep(PLUGIN_INIT_WAIT)
                device_settings_active = True
            else:
                failure = (
                    f"{failure}; cleanup could not reactivate DeviceSettings"
                    if failure
                    else "Cleanup could not reactivate DeviceSettings"
                )

    if failure:
        log_error(f"TCID06_HostEDIDWithoutDeviceSettings Failed: {failure}")
        return False
    log_success(log_with_timing(
        "TCID06_HostEDIDWithoutDeviceSettings Passed",
        time.perf_counter() - start_time,
    ))
    return True
