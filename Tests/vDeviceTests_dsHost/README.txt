DSHost L3 vDevice test suite framework
======================================

This framework follows the HDMI Input L3 suite structure and implements
profile-aware STB and TV DSHost scenarios.

Current DSHost COM-RPC surface:
  IDeviceSettingsHost::GetEDID
    -> org.rdk.DisplaySettings.1.readHostEDID
  IDeviceSettingsHost::GetMS12ConfigType
    -> org.rdk.DisplaySettings.1.getSupportedMS12Config

Layout:
  SuiteManager.py             Explicit manifest, selection, lifecycle and summary
  DSHost_Curl.py              Central JSON-RPC request builders
  DSHost_Helpers.py           Strict envelope and response parsers
  Init_DSHost_Populate.py     Live reachability probe for implemented cases
  utils.py                    Transport, logging and plugin lifecycle helpers
  Testcases/                  Profile-aware DSHost scenario modules

Commands:
  python SuiteManager.py dshost --list
  python SuiteManager.py dshost
  python SuiteManager.py dshost --test TCID02_STBHostEDIDDisconnect
  python SuiteManager.py -t dshost

Implemented cases use the HDMI Input per-test lifecycle:
  1. Activate org.rdk.DeviceSettings.
  2. Activate org.rdk.DisplaySettings.
  3. Run Init_DSHost_Populate.
  4. Run the testcase.
  5. Deactivate both plugins in reverse order.

Configuration:
  TARGET_HOST                    default 127.0.0.1
  JSONRPC_PORT                   default 9998
  WPEFRAMEWORK_JSONRPC_URL       full endpoint override
  DSHOST_PLUGIN_INIT_WAIT        seconds, default 6
  DSHOST_TRANSPORT_TIMEOUT       seconds, default 15
  DSHOST_EVENT_TIMEOUT           EDID readback wait, default 8
  DSHOST_PROFILE                 STB/TV override for remote target execution
  DSHOST_DEVICE_PROPERTIES       profile file, default /etc/device.properties
  DSHOST_EDID_CONFIG             approved DSDisplay EDID YAML override
  DSHOST_ALT_EDID_CONFIG         alternate EDID YAML override (TCID03)
  DSHOST_EXPECTED_MS12_CONFIG    optional exact persisted MS12 value
  HDMIOUT_VCOMPONENT_API_URL     default http://TARGET_HOST:8083/api/postKVP
  AUTO_ACTIVATE_PLUGINS=0        disable lifecycle management

Suite exit status is nonzero only for setup, test, cleanup, import, or argument
failures. Explicitly unavailable scenarios are listed as skipped and do not
fail a run.

Profile selection
-----------------
The runner reads RDK_PROFILE from DSHOST_PROFILE, the RDK_PROFILE environment
variable, or /etc/device.properties, in that order. STB-only cases TCID01,
TCID02 and TCID03 are skipped on TV. TCID05 is skipped unless the profile is TV.
Profile-neutral MS12 case TCID04 runs on both.
Set DSHOST_PROFILE when the tests execute off-target and TARGET_HOST points to
the device under test.

Approved EDID source
--------------------
The suite does not generate, repair, normalize, or rewrite EDID data. It reads
params.data from the DSDisplay suite's supplied hdmioutput_edid_read.yaml and
posts an unchanged bundled copy of that file to the HDMI Output vComponent.
The default search checks:

  ./vcomponent_configurations/commands/hdmioutput_edid_read.yaml
  ../Testcases/entservices-devicesettings/Tests/vDeviceTests_dsDisplay/
    vcomponent_configurations/commands/hdmioutput_edid_read.yaml
  ../vDeviceTests_dsDisplay/
    vcomponent_configurations/commands/hdmioutput_edid_read.yaml

DSHOST_EDID_CONFIG may select the deployed copy explicitly. Only its approved
fixed hdmioutput/edid_read schema and port 0 are accepted. A curl 52 empty reply
is treated only as unconfirmed delivery; the testcase must subsequently read
the exact expected bytes through readHostEDID before it can pass.

Default executable manifest
---------------------------
TCID01 Sends connected hotplug and the approved EDID, then verifies exact
readHostEDID bytes through the STB dHostAIDLImpl success path.
TCID02 Sends hotplug=false, verifies the EDID cache becomes unavailable and
DisplaySettings exposes "unknown", then restores the approved EDID.
TCID03 On STB, establishes the approved EDID, then sends the alternate
hdmioutput_edid_read_alt.yaml and verifies readHostEDID returns the new bytes.
The approved EDID is restored afterwards. DSHOST_ALT_EDID_CONFIG overrides the
alternate file path.
TCID04 Validates CONFIG_Z/CONFIG_X/CONFIG_Y/CONFIG_NONE from persisted MS12 data.
Set DSHOST_EXPECTED_MS12_CONFIG to require an exact configured value.
TCID05 On TV, activates AVInput, writes back its existing port-0 EDID, then
verifies readHostEDID returns the same bytes through HDMIInput.getEDID.

The suite intentionally does not deactivate DeviceSettings for negative cases.
Doing so rejects the request before dHostAIDLImpl is called and therefore does
not cover an AIDL failure branch.

CPU temperature and chipset ID are not DSHost APIs. Preferred sleep mode,
dsGetVersion, and deprecated DeviceInfo.hostedid are not tested.
