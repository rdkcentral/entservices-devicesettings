# entservices-devicesettings

This repository contains the Thunder plugin for `DeviceSettings`.

## Layout

- `plugin/DeviceSettings/` contains the Thunder shell, the implementation library, and the DS helper classes.
- `cmake/` contains the local find-modules needed by the component build.
- `build_dependencies.sh` bootstraps the local Thunder build dependencies used by this repository.
- `cov_build.sh` runs the coverage-oriented configuration used by CI.

## Build Flow

The repository follows the same split as the frontpanel component architecture:

1. The Thunder plugin layer owns activation, service registration, and JSON-RPC wiring.
2. The implementation layer exposes the `Exchange::IDeviceSettings` surface.
3. The helper layer wraps the DS / IARM / HAL-specific logic.

## Notes

- The component is built from the repository root through the top-level `CMakeLists.txt`.
- New plugin flags or workflow changes should be mirrored in the build scripts when the component matrix changes.

### HDMI-input port bounds (RDKEMW-25487)

EDID ALLM and VRR cache getters/setters reject ports below `dsHDMI_IN_PORT_0`
or at/above `dsHDMI_IN_PORT_MAX` before indexing per-port arrays. The EDID-version
setter validates before HAL/persistence changes, and the VRR helper validates
before its capability-cache read. Invalid getter outputs remain unchanged;
valid-port behavior is preserved. Focused bounds regressions are included in
the existing L1 test source but have not been built or run.

### SoC/HAL failure handling

The RDKEMW-25488 EDID success gate already exists: failed `dsGetEDID` output is
not filtered, marked cache-valid, dumped, or converted for the caller.

The approved cross-module follow-up also checks HDMI EDID-version reads,
Audio capability/ducking-level queries, LE initialization, and live FPD
brightness reads. Failed reads do not become successful default results;
speaker current-level reads are required only during active ducking. Ordinary
volume writes go directly to the setter without a prerequisite getter call;
persisted FPD brightness queries retain their existing cached-value behavior.
Failed HDMI initialization/input-count lookup leaves initialization incomplete,
and failures applying the persisted force-disable-4K setting are logged.

Display, CompositeIn, VideoPort, and VideoDevice mark callback setup complete
only after their required registrations succeed. Other independent callbacks
are still attempted after one fails. A later callback-setup call can retry;
there is no new background retry loop.

Existing explicit legacy policies for DFC/HDR persistence, post-change events,
optional symbols, and cached fallbacks are not replaced with blanket
return-on-error behavior. These follow-up changes have only been
source/whitespace inspected, not built or HAL-failure-injection tested.

### Remediation logging

Existing `DSLOG_ERR`/`DSLOG_WARN` messages report invalid ports, failed HAL
calls, and incomplete setup.

Define `DEBUG_LOGGING` when compiling to enable the existing `DEBUG_LOG` macro.
It reports valid HDMI bounds, HAL-output handling, and callback setup details.
The existing macro emits through `DSLOG_INFO` when enabled and compiles out
otherwise; no new runtime switch or build option is introduced.