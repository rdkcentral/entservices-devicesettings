"""Verify MS12 rejection and recovery while DeviceSettings is unavailable."""

import time

import DSHost_Curl as DSHostApis
from DSHost_Helpers import CaseFailure, read_ms12_config, response_rejected
from utils import (
    PLUGIN_INIT_WAIT,
    activate_plugin,
    deactivate_plugin,
    log_error,
    log_info,
    log_success,
    log_with_timing,
    send_curl_command,
)


DEVICE_SETTINGS = "org.rdk.DeviceSettings"


def run_test():
    start_time = time.perf_counter()
    log_info("Running TCID07_MS12WithoutDeviceSettings")
    device_settings_active = True
    failure = None

    try:
        read_ms12_config()
        if not deactivate_plugin(DEVICE_SETTINGS):
            raise CaseFailure("Could not deactivate DeviceSettings")
        device_settings_active = False

        response = send_curl_command(DSHostApis.get_supported_ms12_config())
        log_info(f"getSupportedMS12Config without DeviceSettings response: {response}")
        if not response_rejected(response):
            raise CaseFailure(
                "getSupportedMS12Config was not explicitly rejected while "
                "DeviceSettings was unavailable"
            )

        if not activate_plugin(DEVICE_SETTINGS):
            raise CaseFailure("Could not reactivate DeviceSettings")
        device_settings_active = True
        time.sleep(PLUGIN_INIT_WAIT)
        read_ms12_config()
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
        log_error(f"TCID07_MS12WithoutDeviceSettings Failed: {failure}")
        return False
    log_success(log_with_timing(
        "TCID07_MS12WithoutDeviceSettings Passed",
        time.perf_counter() - start_time,
    ))
    return True
