# Device Settings

## Purpose

Define the behavior and public COM-RPC capabilities of the Device Settings Thunder
plugin for hardware-backed device configuration and status operations.

## Overview

The Device Settings plugin provides Thunder clients with a unified COM-RPC service for
hardware-backed audio, display, host, video, HDMI input, composite input, and
front-panel-device settings. It exposes the primary `Exchange::IDeviceSettings`
interface and specialized component interfaces while isolating callers from DS,
IARM, and HAL implementation details.

## Description

The plugin is a Thunder service for device-level configuration and status operations.
The plugin layer owns activation, service registration, interface acquisition,
deactivation, and notification delegation. The implementation layer provides
`Exchange::IDeviceSettings` and aggregated component interfaces. Helper and HAL
layers perform hardware-backed operations.

The implementation supports FPD, HDMI input, audio, video port, video device, host,
composite input, and display operations. Configuration data for multiple components
can be read through a consolidated main-interface snapshot. Component callback
registrations support hardware and state-change notifications, and getter operations
preserve caller outputs when parameters or HAL reads are invalid or fail.

## Requirements

### Requirement: Plugin lifecycle

The plugin SHALL activate under the callsign `org.rdk.DeviceSettings`, acquire the
`DeviceSettingsImp` implementation, and configure DS system and power-event
infrastructure before accepting normal component operations.

#### Scenario: Successful activation
- **WHEN** Thunder initializes the plugin with a valid service shell
- **AND** the `DeviceSettingsImp` implementation is available
- **AND** configuration succeeds
- **THEN** the plugin SHALL expose the main and component interfaces
- **AND** the plugin SHALL register for supported remote connection and component notifications

#### Scenario: Implementation unavailable
- **WHEN** Thunder cannot acquire `DeviceSettingsImp`
- **THEN** the plugin SHALL return initialization error text
- **AND** it SHALL not report the component interfaces as initialized

#### Scenario: Invalid configuration
- **WHEN** the implementation receives a null service
- **OR** the DS controller is unavailable
- **THEN** the implementation SHALL reject configuration with an appropriate error result

#### Scenario: Deactivation
- **WHEN** Thunder deactivates the plugin
- **THEN** the plugin SHALL unregister component and shell notifications
- **AND** it SHALL release all acquired interfaces and service references
- **AND** it SHALL reset its connection state

### Requirement: Consolidated device configuration

The main device-settings interface SHALL provide a consolidated configuration snapshot
covering FPD, audio, video-device, and video-port capabilities and bindings.

#### Scenario: First configuration request
- **WHEN** a client calls `GetDeviceSettingConfigs`
- **AND** no configuration snapshot is cached
- **THEN** the implementation SHALL populate the snapshot from HAL configuration data
- **AND** it SHALL cache the populated snapshot
- **AND** it SHALL return success

#### Scenario: Subsequent configuration request
- **WHEN** a client calls `GetDeviceSettingConfigs`
- **AND** a configuration snapshot is already cached
- **THEN** the implementation SHALL return the cached snapshot
- **AND** it SHALL not repeat HAL configuration loading

### Requirement: Specialized component interfaces

The implementation SHALL expose specialized COM-RPC interfaces for FPD, HDMI input,
audio, video port, video device, host, composite input, and display operations.

#### Scenario: Interface acquisition
- **WHEN** a caller queries the implementation for a supported specialized interface
- **THEN** the implementation SHALL return that interface when its component is available
- **AND** it SHALL expose a consistent interface map for direct and remote consumers

#### Scenario: Component unavailable
- **WHEN** a caller invokes an operation for a component that is unavailable
- **THEN** the implementation SHALL return `ERROR_UNAVAILABLE`
- **AND** it SHALL not dereference or dispatch through a null component

### Requirement: Front-panel device controls

The FPD interface SHALL support reading and changing supported indicators, text
displays, brightness, color, state, blink behavior, scrolling, time, and clock display.

#### Scenario: Brightness read or update
- **WHEN** a client requests or changes FPD brightness
- **THEN** the implementation SHALL delegate the operation to the FPD component
- **AND** it SHALL honor whether the caller requested persisted behavior

#### Scenario: Unsupported or failed FPD operation
- **WHEN** the platform cannot perform an FPD operation
- **THEN** the plugin SHALL preserve or report the existing state using the HAL or component result
- **AND** it SHALL not claim that the operation succeeded

### Requirement: Audio controls

The audio interface SHALL support discovering and selecting audio ports and handles,
reading and changing audio formats and capabilities, controlling volume and mute,
and configuring audio processing, output, persistence, and decoder features.

#### Scenario: Audio port operation
- **WHEN** a client selects or configures an audio port by handle
- **THEN** the implementation SHALL delegate the operation to the audio component
- **AND** it SHALL return the component or HAL result

#### Scenario: Audio capability enumeration
- **WHEN** a client requests supported compression or MS12 capabilities
- **AND** the capability read succeeds
- **THEN** the implementation SHALL return the enumerated capability data

#### Scenario: Audio capability read failure
- **WHEN** audio capability or current-level information cannot be read
- **THEN** the implementation SHALL preserve dependent output values
- **AND** it SHALL return an error rather than reporting the operation as successful

### Requirement: HDMI input controls

The HDMI input interface SHALL support input discovery and status, port selection,
video scaling and zoom, EDID/SPD reads, ALLM/VRR controls, latency, signal status,
and supported game-feature capabilities.

#### Scenario: Valid HDMI input operation
- **WHEN** a client operates on a port within the platform HDMI input range
- **THEN** the implementation SHALL accept the operation
- **AND** it SHALL preserve or update the corresponding cached and HAL state according to the operation

#### Scenario: Invalid HDMI input port
- **WHEN** a client supplies an HDMI input port outside `[dsHDMI_IN_PORT_0, dsHDMI_IN_PORT_MAX)`
- **THEN** the implementation SHALL reject cache reads, cache writes, capability changes,
and EDID-version changes
- **AND** getter output parameters SHALL remain unchanged

#### Scenario: HDMI EDID read
- **WHEN** a caller requests EDID bytes
- **THEN** the implementation SHALL validate the requested buffer and HAL result
- **AND** it SHALL copy valid bytes only within the caller-provided capacity

### Requirement: Display and video output controls

The display and video-port interfaces SHALL support port discovery, resolution,
HDCP, HDR, color, frame-rate, aspect-ratio, content-type, and force-mode controls.
The video-device interface SHALL support video devices, DFC, HDR, codec, frame-rate,
and display-rate operations.

#### Scenario: Video output configuration
- **WHEN** a client applies a supported video-port or display setting
- **THEN** the implementation SHALL delegate to the corresponding component
- **AND** it SHALL apply persistence only when requested
- **AND** it SHALL return the resulting success or error state

#### Scenario: Display EDID capacity
- **WHEN** a caller requests raw display EDID bytes with insufficient output capacity
- **THEN** the implementation SHALL return `ERROR_BAD_REQUEST`
- **AND** it SHALL preserve the caller output buffer
- **AND** it SHALL retain a valid cached EDID for a correctly sized retry

#### Scenario: Invalid display callback setup
- **WHEN** a required display or video-port callback registration fails
- **THEN** the implementation SHALL leave callback setup incomplete
- **AND** it SHALL permit a later setup call to retry
- **AND** it SHALL not claim permanent setup success

### Requirement: Composite input controls

The composite-input interface SHALL support composite input count and status,
port selection, and video scaling.

#### Scenario: Composite input selection
- **WHEN** a client selects or scales a supported composite input
- **THEN** the implementation SHALL delegate the operation to the composite-input component
- **AND** it SHALL return the HAL or component result

#### Scenario: Composite input status event
- **WHEN** hot-plug, signal-status, or video-mode state changes
- **THEN** registered clients SHALL receive the corresponding notification
- **AND** notification payload fields SHALL be initialized before delivery

### Requirement: Host settings

The host interface SHALL expose host EDID and MS12 configuration information.

#### Scenario: Host EDID read
- **WHEN** a client requests host EDID data
- **THEN** the implementation SHALL return the EDID only within the caller-provided buffer
- **AND** it SHALL report an appropriate error for an invalid or failed read

#### Scenario: Host MS12 configuration read
- **WHEN** a client requests the host MS12 configuration type
- **THEN** the implementation SHALL return the component result

### Requirement: Event notifications

The plugin SHALL allow clients to register and unregister for component state changes
and SHALL deliver notifications for supported FPD, HDMI, audio, video-port,
video-device, composite-input, and display events.

#### Scenario: Client registration
- **WHEN** a client registers with a supported component notification interface
- **THEN** the implementation SHALL retain the client registration
- **AND** the plugin SHALL forward the corresponding component events

#### Scenario: Client unregistration
- **WHEN** a client unregisters a notification interface
- **THEN** the implementation SHALL remove that registration
- **AND** it SHALL stop forwarding future events to that client

#### Scenario: Notification delivery
- **WHEN** a hardware-backed state change is observed
- **THEN** the implementation SHALL dispatch the notification with initialized payload values
- **AND** it SHALL preserve the originating port or component context

### Requirement: HAL and error boundary

The implementation SHALL isolate callers from HAL details, preserve caller outputs
on rejected or failed reads, and return explicit Thunder error results rather than
fabricating successful state.

#### Scenario: HAL initialization failure
- **WHEN** a component cannot initialize its required HAL or DS resource
- **THEN** the implementation SHALL retain setup in an incomplete state
- **AND** it SHALL return an unavailable or general error for operations that depend on the resource

#### Scenario: Invalid getter output
- **WHEN** a getter rejects an invalid parameter or HAL read
- **THEN** the getter output parameter SHALL remain unchanged
- **AND** the method SHALL return an error

#### Scenario: Partial callback setup
- **WHEN** one callback registration succeeds but another required registration fails
- **THEN** independent registrations SHALL remain attempted
- **AND** setup SHALL be retried only by a later explicit setup call

## Architecture / Design (if applicable)

The service follows a layered architecture:

```text
Thunder client
  -> DeviceSettings plugin shell
  -> DeviceSettingsImp implementation
  -> Specialized component implementations
  -> DS / IARM / HAL helpers
  -> Hardware and system services
```

Key implementation components include `DSController`, FPD, HDMI input, audio,
video port, video device, host, composite input, and display implementations.
The main implementation aggregates and delegates to these components.

Traceability:
- The plugin shell and implementation are in `plugin/DeviceSettings.cpp` and
  `plugin/DeviceSettingsImplementation.cpp`.
- Component implementations are in `plugin/*Implementation.cpp` and their HAL
  adapters are in `plugin/hal/`.
- L1 and L2 conformance tests are in `Tests/L1Tests/tests/` and
  `Tests/L2Tests/tests/`.

## External Interfaces (if applicable)

- Thunder callsign: `org.rdk.DeviceSettings`
- Primary interface: `Exchange::IDeviceSettings`
- Specialized interfaces:
  - `Exchange::IDeviceSettingsFPD`
  - `Exchange::IDeviceSettingsHDMIIn`
  - `Exchange::IDeviceSettingsAudio`
  - `Exchange::IDeviceSettingsVideoPort`
  - `Exchange::IDeviceSettingsVideoDevice`
  - `Exchange::IDeviceSettingsHost`
  - `Exchange::IDeviceSettingsCompositeIn`
  - `Exchange::IDeviceSettingsDisplay`
- Main methods include `Configure` and `GetDeviceSettingConfigs`.
- Operations communicate Thunder/Core result codes and may use component callbacks
  for event notifications.

## Performance (if applicable)

The specification defines no explicit latency, throughput, CPU, memory, or
benchmark target. Until measurable performance goals are established, no
performance benchmark or pass/fail result is claimed.

Performance test coverage SHALL include plugin activation time, consolidated
configuration loading time, and representative HAL-backed operation latency.
Measured results SHALL be recorded with target, actual, pass, or fail status.

## Security (if applicable)

The plugin SHALL mediate HAL and system operations through the Thunder
`org.rdk.DeviceSettings` service and the `Exchange::IDeviceSettings` interfaces.
Caller-provided output buffers SHALL be validated before writes, and invalid
parameters SHALL not modify cached or HAL state.

Threat considerations include unauthorized callers, out-of-bounds port and buffer
access, stale or fabricated status, and unintended persistence writes. Authentication,
authorization, credential handling, and encryption requirements SHALL be defined by
the Thunder deployment environment and platform policy.

Security validation SHALL include bounds testing, output-preservation testing,
and invalid-operation tests; the existing tests cover HDMI port bounds and display
EDID buffer bounds.

## Versioning & Compatibility (if applicable)

The plugin implementation is exposed as DeviceSettings interface version 1.0,
and the plugin package declares its Thunder API version through service metadata.
No migration or cross-version compatibility policy is defined by the existing specification.

## Conformance Testing & Validation (if applicable)

- L1 tests validate main-interface and specialized-interface acquisition.
- L1 tests validate HDMI input port bounds and preserve getter output values for invalid ports.
- L1 tests validate display EDID buffer bounds, caller-output preservation, and cached EDID behavior.
- L2 tests activate `org.rdk.DeviceSettings`, create a COM-RPC interface client, and deactivate the plugin.
- The spec SHALL be validated with `openspec validate device-settings --type spec --json`.
- Automated test suites SHALL be run through the repository L1 and L2 CMake test targets.
- CI or local runners SHALL report pass/fail results and test coverage for the suites.
- Validation results SHALL be recorded before a change is considered complete.

## Covered Code

- plugin/*:
  - *
- plugin/hal/*:
  - *
- Tests/*:
  - *

## Open Queries

- Which JSON-RPC methods, if any, are part of the supported public contract for this plugin?
- What authentication and authorization policy applies to callers of the COM-RPC interfaces?
- What performance targets apply to plugin activation, consolidated configuration loading,
  and individual HAL-backed operations?
- What compatibility and migration guarantees apply to future Thunder interface versions?

## References

- [README](/home/balaji/Dec22-openspec/entservices-devicesettings/README.md)
- [Architecture](/home/balaji/Dec22-openspec/entservices-devicesettings/ARCHITECTURE.md)
- [Product functionality](/home/balaji/Dec22-openspec/entservices-devicesettings/PRODUCT.md)
- [plugin/DeviceSettings.cpp](/home/balaji/Dec22-openspec/entservices-devicesettings/plugin/DeviceSettings.cpp)
- [plugin/DeviceSettingsImplementation.h](/home/balaji/Dec22-openspec/entservices-devicesettings/plugin/DeviceSettingsImplementation.h)
- [L1 tests](/home/balaji/Dec22-openspec/entservices-devicesettings/Tests/L1Tests/tests/test_DeviceSettings.cpp)
- [L2 tests](/home/balaji/Dec22-openspec/entservices-devicesettings/Tests/L2Tests/tests/DeviceSettings_L2Test.cpp)

## Change History

- [2026-12-24] - openspec-templater - Restructured to match spec template.
