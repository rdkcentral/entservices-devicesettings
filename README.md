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

### HAL failure handling

Failed HDMI-input initialization and input-count reads leave setup incomplete.
Failed EDID-version reads do not update caller output. Audio compression
enumeration requires a successful capability read, speaker ducking requires a
successful current-level read, and LE initialization updates cached state only
after HAL success. Live FPD brightness failures return an error; explicitly
requested persisted brightness retains its existing cached-value behavior.

Display, CompositeIn, VideoPort, and VideoDevice mark callback setup complete
only after their required registrations succeed. Independent registrations are
still attempted, and a later setup call can retry; no background retry is added.
Failures applying persisted force-disable-4K settings are logged. The existing
Display EDID success gate is preserved. These changes do not add handle
validation/caching or change the legacy DFC/HDR error policies.

### HDMI-input port bounds

ALLM/VRR cache reads and writes, the VRR capability helper, and EDID-version
changes reject ports outside `[dsHDMI_IN_PORT_0, dsHDMI_IN_PORT_MAX)` before
array access or HAL/persistence changes. Invalid getter outputs remain unchanged.
Focused production-path bounds tests are included in the existing L1 suite.

### Display EDID buffer bounds

Raw display EDID reads use a middleware-owned `MAX_EDID_BYTES_LEN` buffer,
as required by `dsGetEDIDBytes`; its length argument is an output, not caller
capacity. Both display EDID byte-read methods validate the HAL result before
copying to the caller. Undersized caller buffers return `ERROR_BAD_REQUEST`
without changing caller output. Valid EDID bytes remain cached even when the
caller buffer is too small; cached reads enforce the same capacity check without
calling the HAL again. HDMI disconnects continue to invalidate the cache.

- The component is built from the repository root through the top-level `CMakeLists.txt`.
- New plugin flags or workflow changes should be mirrored in the build scripts when the component matrix changes.
- Thunder notification payloads for HDMI/composite video-mode updates and resolution changes are value-initialized before their fields are populated and delivered to registered clients. This safely initializes strings and scalar members without clearing C++ objects with `memset`.
- HDCP system-state broadcasts zero the entire IARM event structure before setting the HDCP state ID and state, so unused payload bytes are not sent as uninitialized data.