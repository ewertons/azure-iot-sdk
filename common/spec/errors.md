# Errors

Each SDK reports failures as one of these categories, in the language's idiom (exception type,
error enum, result code). The native code (MQTT reason code, HTTP/DPS status, C result) MUST stay
reachable from the error.

C: `R` = `c/inc/azure/iot/az_iot_result.h`, `MI` = `c/src/core/mqtt_iface.c`,
`CC` = `c/src/core/connection_client.c`. .NET (relative to `dotnet/src/Microsoft.Azure.Iot.Device/`):
`DeviceException` carries `Retryability` (`Retryable`, `Terminal`, `IdentityTerminal`).

## Categories

| ID | Category | Retriable ([retry.md](retry.md)) | C `az_iot_result` | .NET |
| --- | --- | --- | --- | --- |
| ERR-001 | `InvalidArgument` | No | `AZ_IOT_ERR_INVALID_ARG` (1) | `ArgumentException`, `ArgumentNullException`, `ArgumentOutOfRangeException` |
| ERR-002 | `CapacityExceeded` (buffer, pool or message size) | No | `AZ_IOT_ERR_NOT_ENOUGH_SPACE` (14), `AZ_IOT_ERR_OUT_OF_MEMORY` (2) | `MessageTooLargeException`, `OutOfMemoryException` |
| ERR-003 | `InvalidState` | No | `AZ_IOT_ERR_NOT_INITIALIZED` (3), `AZ_IOT_ERR_ALREADY_INITIALIZED` (4), `AZ_IOT_ERR_DETACHED` (15) | `InvalidOperationException`, `ObjectDisposedException` |
| ERR-004 | `NotConnected` | Yes | `AZ_IOT_ERR_NOT_CONNECTED` (5) | `MqttClientNotConnectedException` |
| ERR-005 | `Timeout` | Yes | `AZ_IOT_ERR_TIMEOUT` (6) | `DeviceException` (`Retryable`), `TimeoutException` |
| ERR-006 | `Transport` (TCP, TLS, WebSocket, proxy) | Yes | `AZ_IOT_ERR_TLS` (7) | `DeviceException` (`Retryable`) wrapping `SocketException` / `AuthenticationException` (`MqttConnectionManager.cs:1064`) |
| ERR-007 | `IdentityRejected` | Identity recovery | `AZ_IOT_ERR_IDENTITY_REJECTED` (18), `AZ_IOT_ERR_AUTH` (8) | `DeviceException` (`IdentityTerminal`) (`MqttConnectionManager.cs:1029`) |
| ERR-008 | `ProfileUnsupported` | No ([DIV-008](divergences.md)) | `AZ_IOT_ERR_CONNECTION_PROFILE_UNSUPPORTED` (19) | `DeviceException` (`Retryable`) (`Unified/Connection/ConnectionClient.cs:802`) |
| ERR-009 | `ProfileMismatch` | No | `AZ_IOT_ERR_CONNECTION_PROFILE_MISMATCH` (22) | `NotSupportedException` |
| ERR-010 | `Mqtt` (refusal or disconnect not covered by another category) | Yes | `AZ_IOT_ERR_MQTT` (10) | `DeviceException` (`Retryable`) (`MqttConnectionManager.cs:1173,1233`) |
| ERR-011 | `Protocol` (malformed message from the service) | No | `AZ_IOT_ERR_PROTOCOL` (9) | `DeviceException`, `JsonException` |
| ERR-012 | `Service` (DPS or hub status error) | Yes | `AZ_IOT_ERR_DPS` (11) | `DeviceException` (`Provisioning/ProvisioningHttpClient.cs:233,242`), `IotHubServiceException` |
| ERR-013 | `Busy` (throttled, quota, pool momentarily full) | Yes | `AZ_IOT_ERR_BUSY` (13) | `DeviceException` (`Retryable`) (`MqttAckValidator.cs:18-20`) |
| ERR-014 | `Cancelled` | No | none | `OperationCanceledException` |
| ERR-015 | `NotSupported` | No | `AZ_IOT_ERR_NOT_SUPPORTED` (12) | `NotSupportedException` |
| ERR-016 | `NotFound` | No | `AZ_IOT_ERR_NOT_FOUND` (17) | `DeviceException` (`Unified/Twin/TwinEngine.Classic.cs:271`) |
| ERR-017 | `SubscriptionRefused` | No | `AZ_IOT_ERR_SUBSCRIPTION_REFUSED` (20) | `DeviceException` (`Terminal`) (`MqttAckValidator.cs:52-79`) |
| ERR-018 | `PublishRefused` | No | `AZ_IOT_ERR_PUBLISH_REFUSED` (23) | `DeviceException` (`Terminal`) (`MqttAckValidator.cs:27-30`) |
| ERR-019 | `CredentialIncomplete` (detected at `open`, never sent) | No | `AZ_IOT_ERR_CREDENTIAL_INCOMPLETE` (21) | `ArgumentException` / `InvalidOperationException` |
| ERR-020 | `Internal` | Yes | `AZ_IOT_ERR_INTERNAL` (16) | `Exception` |
| ERR-021 | `RetryExhausted` (reported as the `Faulted` cause, wrapping the last failure) | No | the last failure's code | `RetryExpiredException` inside `DeviceException` (`MqttConnectionManager.cs:796-799`) |

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| ERR-030 | MUST | Report every failure as exactly one category above, with the native code and a message. | |
| ERR-031 | MUST | Keep the category set closed per major version; a new category is a breaking change. Map unknown native codes to `Mqtt` (MQTT) or `Service` (DPS/hub). | C `R:40-41` |
| ERR-032 | MUST | Truncate error text attached to state events to a bounded length (C: 128 bytes). | C `H:1062` |

## MQTT reason code mapping

This is C's mapping. It is provisional until [DIV-010](divergences.md) is decided; until then it is not
changed to follow that divergence's recommendation.

| ID | Packet | Code | Category | Source |
| --- | --- | --- | --- | --- |
| ERR-040 | CONNACK v3 | 2 (identifier rejected), 4 (bad username or password), 5 (not authorized) | `IdentityRejected` | C `MI:112-114,154-161` |
| ERR-041 | CONNACK v3 | 1, 3, other non-zero | `Mqtt` | C `MI:162-163` |
| ERR-042 | CONNACK v5 | 0x85 (client identifier not valid), 0x86 (bad username or password), 0x87 (not authorized), 0x8C (bad authentication method) | `IdentityRejected` | C `MI:120-148` |
| ERR-043 | CONNACK v5 | other ≥ 0x80 | `Mqtt` | C `MI:149-150` |
| ERR-044 | DISCONNECT v5 from server | 0x87 | `IdentityRejected` | C `MI:222-225` |
| ERR-045 | DISCONNECT v5 from server | 0x00, or any loss of a v3 connection | `NotConnected` | C `MI:208-211` |
| ERR-046 | DISCONNECT v5 from server | other (e.g. 0x89, 0x8B, 0x8D, 0x97, 0x9C, 0x9D) | `Mqtt` | C `MI:196-227` |
| ERR-047 | SUBACK v3 | 0x80 | `SubscriptionRefused` | C `MI:190-274` |
| ERR-048 | SUBACK v5 | 0x87, 0x8F, 0x9E, 0xA1, 0xA2 | `SubscriptionRefused` | C `MI:190-274` |
| ERR-049 | SUBACK v5 | other ≥ 0x80 | `Mqtt` | C `MI:190-274` |
| ERR-050 | PUBACK v5 | 0x87, 0x90, 0x95, 0x99 | `PublishRefused` | C `MI:276-318`; .NET `MqttAckValidator.cs:27-30` (`Terminal`, no 0x95) |
| ERR-051 | PUBACK v5 | 0x97 (quota exceeded) | `Busy` | C `MI:276-318`; .NET `MqttAckValidator.cs:18-20` (`Retryable`) |
| ERR-052 | PUBACK v5 | other ≥ 0x80 | `Mqtt` | C `MI:276-318`; .NET treats codes other than 0x80, 0x83, 0x87, 0x91, 0x90, 0x97, 0x99 as success |

The .NET classification differs in places: [DIV-010](divergences.md).

`AZ_IOT_ERR_AUTH` is returned by C for mqttv5 DISCONNECT 0x87; this spec files it under
`IdentityRejected` because C routes both codes to identity recovery (`CC:646-649`).
