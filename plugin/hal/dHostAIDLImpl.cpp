/*
 * If not stated otherwise in this file or this component's LICENSE file the
 * following copyright and licenses apply:
 *
 * Copyright 2025 RDK Management
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

#include "dHostAIDLImpl.h"

#include "DeviceSettingsLogger.h"
#include "DeviceSettingsTypes.h"
#include "dsError.h"
#include "dsHost.h"
#include "dsTypes.h"
#include "dsUtl.h"

#include <WPEFramework/interfaces/IDeviceSettingsHost.h>
#include <binder/IServiceManager.h>
#include <cstring>

using namespace WPEFramework;

dHostAIDLImpl::dHostAIDLImpl()
{
    DSLOG_INFO("Constructor");
}

dHostAIDLImpl::~dHostAIDLImpl()
{
    DSLOG_INFO("Destructor");
    DeInitialiseHAL();
}

void dHostAIDLImpl::InitialiseHAL()
{
    if (host_isPlatInitialized) {
        return;
    }

    DSLOG_INFO("<dsHost AIDL>");
    if (!initializeAidlService()) {
        DSLOG_WARN("Failed to initialize AIDL service");
        return;
    }

    host_isPlatInitialized = true;
    DSLOG_INFO("AIDL service initialized successfully");
    getPersistenceValue();
}

void dHostAIDLImpl::DeInitialiseHAL()
{
    HdmiOutputHelper::Lease outputLease;
    {
        std::lock_guard<std::mutex> lock(m_aidlMutex);
        outputLease = std::move(m_outputLease);
        m_outputId = -1;
        m_aidlHdmiInput.clear();
        m_aidlInitialized = false;
        host_isPlatInitialized = false;
    }
    outputLease.Reset();
    DSLOG_INFO("dsHost HAL de-initialized successfully");
}

uint32_t dHostAIDLImpl::GetEDID(uint8_t edId[], const uint16_t edIdLength)
{
    if (edId == nullptr || edIdLength == 0) {
        return Core::ERROR_BAD_REQUEST;
    }
    std::memset(edId, 0, edIdLength);
    std::memcpy(edId, edid.data(), edid.size());
    DSLOG_INFO("edIdLength=%u, profileType=%d (TV=%d, STB=%d)", edIdLength, profileType, TV, STB);

    if (profileType == STB) {
        int32_t outputId = -1;
        {
            std::lock_guard<std::mutex> lock(m_aidlMutex);
            outputId = m_outputId;
        }
        if (outputId < 0) {
            DSLOG_ERR("No shared HDMI output session is available");
            return Core::ERROR_GENERAL;
        }

        std::vector<uint8_t> edid;
        const auto status = HdmiOutputHelper::Instance().GetEdid(
            outputId, edid, std::chrono::milliseconds(1000));
        if (status != HdmiOutputHelper::EdidStatus::AVAILABLE) {
            DSLOG_WARN("EDID is not available from HDMI output id=%d (status=%d)",
                outputId, static_cast<int>(status));
            return Core::ERROR_GENERAL;
        }
        if (edid.size() > edIdLength) {
            DSLOG_ERR("Buffer too small - required %zu bytes, provided %u", edid.size(), edIdLength);
            return Core::ERROR_BAD_REQUEST;
        }

        std::memcpy(edId, edid.data(), edid.size());
        DSLOG_INFO("Copied %zu bytes from the shared HDMI output EDID cache", edid.size());
        return Core::ERROR_NONE;
    }

    android::sp<IHDMIInput> hdmiInput;
    {
        std::lock_guard<std::mutex> lock(m_aidlMutex);
        hdmiInput = m_aidlHdmiInput;
    }
    if (hdmiInput == nullptr) {
        DSLOG_WARN("AIDL HDMIInput service not available");
        return Core::ERROR_GENERAL;
    }

    std::vector<uint8_t> edid;
    bool success = false;
    const android::binder::Status status = hdmiInput->getEDID(&edid, &success);
    if (!status.isOk() || !success) {
        DSLOG_ERR("HDMIInput.getEDID failed: %s", status.toString8().c_str());
        return Core::ERROR_GENERAL;
    }
    if (edid.size() > edIdLength) {
        DSLOG_ERR("Buffer too small - required %zu bytes, provided %u", edid.size(), edIdLength);
        return Core::ERROR_BAD_REQUEST;
    }

    std::memcpy(edId, edid.data(), edid.size());
    DSLOG_INFO("Copied %zu bytes from HDMIInput.getEDID()", edid.size());
    return Core::ERROR_NONE;
}

uint32_t dHostAIDLImpl::GetMS12ConfigType(string& ms12Config)
{
    try {
        ms12Config = device::HostPersistence::getInstance().getDefaultProperty("MS12.Config.Type");
        DSLOG_INFO("ms12Config='%s'", ms12Config.c_str());
    } catch (const std::exception& e) {
        DSLOG_WARN("Failed to retrieve config from default persistence: %s", e.what());
        ms12Config = "CONFIG_NONE";
    } catch (...) {
        DSLOG_WARN("Unknown error retrieving config from default persistence");
        ms12Config = "CONFIG_NONE";
    }
    return Core::ERROR_NONE;
}

void dHostAIDLImpl::setAllCallbacks(const CallbackBundle&)
{
}

void dHostAIDLImpl::getPersistenceValue()
{
}

bool dHostAIDLImpl::initializeAidlService()
{
    std::lock_guard<std::mutex> lock(m_aidlMutex);
    if (m_aidlInitialized) {
        return true;
    }

    if (profileType == STB) {
        std::vector<int32_t> outputIds;
        if (!HdmiOutputHelper::Instance().GetOutputIds(outputIds) || outputIds.empty()) {
            DSLOG_ERR("No HDMI output is available for the STB profile");
            return false;
        }

        HdmiOutputHelper::Callbacks callbacks;
        m_outputLease = HdmiOutputHelper::Instance().Acquire(outputIds.front(), std::move(callbacks));
        if (!m_outputLease.HasController()) {
            DSLOG_ERR("Unable to acquire the shared HDMI output controller for id=%d", outputIds.front());
            m_outputLease.Reset();
            return false;
        }

        m_outputId = outputIds.front();
        m_aidlInitialized = true;
        DSLOG_INFO("Acquired shared HDMI output id=%d (status=%d)",
            m_outputId, static_cast<int>(m_outputLease.GetStatus()));
        return true;
    }

    const android::sp<android::IServiceManager> serviceManager = android::defaultServiceManager();
    if (serviceManager == nullptr) {
        DSLOG_ERR("Failed to get service manager");
        return false;
    }

    const android::sp<IHDMIInputManager> inputManager = android::interface_cast<IHDMIInputManager>(
        serviceManager->checkService(android::String16(IHDMIInputManager::serviceName().c_str())));
    if (inputManager == nullptr) {
        DSLOG_ERR("AIDL HDMIInput service not available");
        return false;
    }

    std::vector<IHDMIInput::Id> inputIds;
    if (!inputManager->getHDMIInputIds(&inputIds).isOk() || inputIds.empty()) {
        DSLOG_ERR("No HDMI input is available for the TV profile");
        return false;
    }
    if (!inputManager->getHDMIInput(inputIds.front(), &m_aidlHdmiInput).isOk()
        || m_aidlHdmiInput == nullptr) {
        DSLOG_ERR("Failed to get HDMI input id=%d", inputIds.front().value);
        return false;
    }

    m_aidlInitialized = true;
    DSLOG_INFO("Acquired HDMI input id=%d", inputIds.front().value);
    return true;
}
