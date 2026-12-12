#pragma once

#include <sys/syscall.h>

#define DSLOG_INFO(fmt, ...) TRACE_GLOBAL(WPEFramework::Trace::Information, (_T("[%d] " fmt), (int)syscall(SYS_gettid), ##__VA_ARGS__))
#define DSLOG_WARN(fmt, ...) TRACE_GLOBAL(WPEFramework::Trace::Warning, (_T("[%d] " fmt), (int)syscall(SYS_gettid), ##__VA_ARGS__))
#define DSLOG_ERR(fmt, ...) TRACE_GLOBAL(WPEFramework::Trace::Error, (_T("[%d] " fmt), (int)syscall(SYS_gettid), ##__VA_ARGS__))
