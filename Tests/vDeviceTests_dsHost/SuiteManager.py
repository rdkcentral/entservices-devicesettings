"""Run the DSHost L3 vDevice test suite."""

import argparse
import importlib
import io
import os
from pathlib import Path
import sys
import time
import traceback

from utils import (
    PLUGIN_INIT_WAIT,
    SKIPPED,
    WPEFRAMEWORK_JSONRPC_URL,
    activate_plugin,
    deactivate_plugin,
    get_rdk_profile,
    log_error,
    log_info,
    log_success,
    log_warning,
)


BASE_DIR = Path(__file__).resolve().parent
SUITES = {
    "devicesettings": {
        "banner": "******************** L3 SUITE - RDK - DS HOST **********************",
        "module_dir": BASE_DIR / "Testcases",
        "prerequisite_callsigns": ["org.rdk.DeviceSettings"],
        "plugin_callsigns": ["org.rdk.DisplaySettings"],
        "init_module": "Init_DSHost_Populate",
        "timing_env_var": "DSHOST_TIMING_ENABLED",
        "lifecycle": "per_test",
        "tests": [
            "TCID01_HostInitializationAndReachability",
            "TCID02_STBHostEDIDNotificationRead",
            "TCID03_HostEDIDRepeatedReadConsistency",
            "TCID04_MS12ConfigType",
            "TCID05_DeinitializationAndReinitialization",
            "TCID06_HostEDIDWithoutDeviceSettings",
            "TCID07_MS12WithoutDeviceSettings",
            "TCID08_TVHdmiInputHostEDIDRead",
        ],
    },
}


def normalize_name(raw_name):
    return raw_name.strip().replace("_", "").replace("-", "").lower()


def resolve_selected_tests(suite_name, requested_tests):
    available = SUITES[suite_name]["tests"]
    if not requested_tests:
        return list(available)

    resolved = []
    for requested in requested_tests:
        matches = [name for name in available if normalize_name(name) == normalize_name(requested)]
        if not matches:
            raise ValueError(f"Unknown test '{requested}'. Available tests: {available}")
        resolved.extend(matches)
    return resolved


def load_test_cases(suite_name, selected_tests=None):
    suite = SUITES[suite_name]
    module_dir = str(suite["module_dir"])
    if module_dir not in sys.path:
        sys.path.insert(0, module_dir)

    cases = []
    for module_name in resolve_selected_tests(suite_name, selected_tests):
        module = importlib.import_module(module_name)
        run_test = getattr(module, "run_test", None)
        if not callable(run_test):
            raise AttributeError(
                f"{getattr(module, '__file__', module_name)} does not expose callable run_test()"
            )
        cases.append((
            module_name,
            run_test,
            getattr(module, "SETUP_REQUIRED", True) is True,
            list(getattr(module, "ADDITIONAL_CALLSIGNS", [])),
            getattr(module, "REQUIRED_PROFILE", None),
        ))
    return suite["banner"], cases


def run_suite_init(suite_name):
    module_name = SUITES[suite_name].get("init_module")
    if not module_name:
        return True
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))

    log_info(f"Running suite initialization: {module_name}.run_test()")
    try:
        module = importlib.import_module(module_name)
        run_test = getattr(module, "run_test", None)
        if not callable(run_test):
            log_error(f"Init module missing run_test(): {module_name}")
            return False
        initialized = run_test() is True
    except Exception:
        log_error(f"Suite initialization failed:\n{traceback.format_exc()}")
        return False

    if initialized:
        log_success("Suite initialization completed successfully")
    else:
        log_error("Suite initialization failed")
    return initialized


def activate_test_plugins(suite_name, additional_callsigns=None):
    suite = SUITES[suite_name]
    callsigns = suite["prerequisite_callsigns"] + suite["plugin_callsigns"]
    for callsign in additional_callsigns or []:
        if callsign not in callsigns:
            callsigns.append(callsign)
    activated = []
    for callsign in callsigns:
        log_info(f"Auto-activating '{callsign}' at {WPEFRAMEWORK_JSONRPC_URL}")
        if not activate_plugin(callsign):
            log_error(f"Plugin activation failed: {callsign}")
            return False, activated
        activated.append(callsign)
        log_success(f"Plugin activated: {callsign}")
        time.sleep(PLUGIN_INIT_WAIT)
    return True, activated


def deactivate_test_plugins(callsigns):
    success = True
    for callsign in reversed(callsigns):
        log_info(f"Auto-deactivating '{callsign}'")
        if deactivate_plugin(callsign):
            log_success(f"Plugin deactivated: {callsign}")
        else:
            log_error(f"Plugin deactivation failed: {callsign}")
            success = False
    return success


def run_suite(suite_name, selected_tests=None):
    suite = SUITES[suite_name]
    if suite.get("lifecycle") != "per_test":
        raise ValueError(f"Unsupported lifecycle '{suite.get('lifecycle')}'")

    banner, cases = load_test_cases(suite_name, selected_tests)
    print(banner)
    auto_activate = os.environ.get("AUTO_ACTIVATE_PLUGINS", "1").lower() not in (
        "0",
        "false",
        "no",
    )
    log_info(f"Plugin lifecycle: {suite['lifecycle']}")
    log_info(f"Auto plugin activation: {'enabled' if auto_activate else 'disabled'}")
    log_info(f"Selected tests: {len(cases)}")

    passed = failed = skipped = 0
    failed_cases = []
    skipped_cases = []

    for case_name, run_test, setup_required, additional_callsigns, required_profile in cases:
        log_info(f"\n{'=' * 60}\nRunning: {case_name}\n{'=' * 60}")
        captured = io.StringIO()
        original_stdout = sys.stdout
        sys.stdout = captured
        activated = []
        result = False
        try:
            active_profile = get_rdk_profile()
            if required_profile and active_profile != required_profile:
                reason = (
                    f"requires RDK_PROFILE={required_profile}, detected {active_profile}"
                    if active_profile is not None
                    else (
                        f"requires RDK_PROFILE={required_profile}, but the profile could not "
                        "be read; set DSHOST_PROFILE when the target is remote"
                    )
                )
                log_warning(f"Skipping {case_name}: {reason}")
                result = SKIPPED
            elif not setup_required:
                result = run_test()
            else:
                ready = True
                if auto_activate:
                    ready, activated = activate_test_plugins(
                        suite_name, additional_callsigns
                    )
                if not ready:
                    log_error("Test setup failed because plugin activation did not complete")
                elif not run_suite_init(suite_name):
                    log_error("Test setup failed because initialization did not complete")
                else:
                    result = run_test()
        except Exception:
            log_error(f"EXCEPTION in {case_name}:\n{traceback.format_exc()}")
        finally:
            try:
                if auto_activate and activated and not deactivate_test_plugins(activated):
                    result = False
            finally:
                sys.stdout = original_stdout

        print(captured.getvalue(), end="")
        if result == SKIPPED:
            skipped += 1
            skipped_cases.append(case_name)
            log_warning(f"[SKIP] {case_name}")
        elif result is True:
            passed += 1
            log_success(f"[PASS] {case_name}")
        else:
            failed += 1
            failed_cases.append(case_name)
            log_error(f"[FAIL] {case_name}")

    log_info(f"\n{'=' * 60}")
    log_info(f"Suite Summary: {passed} passed, {failed} failed, {skipped} skipped")
    if skipped_cases:
        log_warning(f"Skipped cases: {skipped_cases}")
    if failed_cases:
        log_error(f"Failed cases: {failed_cases}")
    log_info(f"{'=' * 60}")
    return failed == 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run DSHost L3 test suites")
    parser.add_argument("suite", nargs="?", default="devicesettings")
    parser.add_argument("-t", "--timing", action="store_true")
    parser.add_argument("--test", dest="tests", action="append")
    parser.add_argument("--list", action="store_true", help="List registered tests without running them")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 1

    suite_alias = "devicesettings" if normalize_name(args.suite) == "dshost" else args.suite
    matching = [name for name in SUITES if normalize_name(name) == normalize_name(suite_alias)]
    if not matching:
        log_error(f"Unknown suite '{args.suite}'. Available: {list(SUITES)}")
        return 1
    suite_name = matching[0]

    if args.list:
        for test_name in resolve_selected_tests(suite_name, args.tests):
            print(test_name)
        return 0
    if args.timing:
        os.environ[SUITES[suite_name]["timing_env_var"]] = "1"
    try:
        return 0 if run_suite(suite_name, args.tests) else 1
    except (AttributeError, ImportError, OSError, ValueError) as exc:
        log_error(str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
