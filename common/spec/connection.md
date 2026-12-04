# Connection

C sources are relative to `c/` (`H` = `inc/azure/iot/az_iot_connection_client.h`,
`CC` = `src/core/connection_client.c`, `MI` = `src/core/mqtt_iface.c`). .NET sources are relative
to `dotnet/src/Microsoft.Azure.Iot.Device/`.

## States

State is kept per scope: `dps` and `hub`. `dps` stays `Idle` when the client connects straight to a hub.

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| CONN-001 | MUST | Model each scope with these states: `Idle`, `SettingUp`, `Connecting`, `Connected`, `RetryPending`, `Disconnecting`, `Faulted`. | C `H:1001-1042` (values 0, 6, 1, 2, 3, 4, 5) |
| CONN-002 | MUST | `SettingUp`: local work of an attempt (credentials, CSR, SAS signing) before any network I/O. | C `H:1035-1041` |
| CONN-003 | MUST | `Connecting`: from the transport connect until the session is usable. On the hub this ends when every persistent SUBACK arrived (mqttv3) or the birth-ack arrived ([V5PRES](mqttv5/presence.md), mqttv5). On DPS it ends at the SUBACK for `$dps/registrations/res/#`. | C `H:1004-1009`, `CC:5034`, `CC:8550` |
| CONN-004 | MUST | `RetryPending`: a retry is scheduled; the event carries the delay and whether the next attempt re-provisions ([CONN-040](#events)). | C `H:1011-1017`, `H:1125-1138` |
| CONN-005 | MUST | `Faulted` is terminal: the client MUST NOT leave it by itself. Only `close` (to `Idle`) and then `open` leave it. | C `H:1019-1034` |
| CONN-006 | MUST | Report the hub `Connected` only after the resolved profile is checked against the bound feature clients ([CLM-004](client-model.md)). | C `docs/architecture.md:74-82` |

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> SettingUp: open()
    SettingUp --> Connecting: transport connect
    SettingUp --> RetryPending: local failure, retriable
    Connecting --> Connected: CONNACK ok + SUBACKs (v3) / birth-ack (v5)
    Connecting --> RetryPending: refused / lost / timeout, retry allowed
    Connected --> RetryPending: session lost, retry allowed
    Connected --> Disconnecting: close()
    RetryPending --> SettingUp: delay elapsed
    Connecting --> Faulted: retry not allowed
    Connected --> Faulted: retry not allowed
    RetryPending --> Faulted: retry budget spent
    SettingUp --> Faulted: terminal local failure
    Disconnecting --> Idle: DISCONNECT done
    RetryPending --> Idle: close()
    Faulted --> Idle: close()
    Connecting --> Idle: close()
```

## Connect sequence

```mermaid
sequenceDiagram
    participant App
    participant CC as ConnectionClient
    participant DPS
    participant Hub
    App->>CC: open()
    alt hub host and device id known
        CC->>Hub: CONNECT (profile from options)
    else
        CC->>DPS: CONNECT (MQTT 3.1.1) + SUBSCRIBE + register
        DPS-->>CC: assigned (assignedHub, deviceId, connectionProfile, [certificates])
        CC->>App: assignment callback
        CC->>DPS: DISCONNECT
        CC->>Hub: CONNECT (mqttv3 or mqttv5)
    end
    alt mqttv3
        CC->>Hub: SUBSCRIBE (bound features)
        Hub-->>CC: SUBACKs
    else mqttv5
        CC->>Hub: SUBSCRIBE ih/{id}/dev/# + birth
        Hub-->>CC: SUBACK + birth-ack
    end
    CC-->>App: hub Connected
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| CONN-010 | MUST | Provision through DPS ([provisioning.md](provisioning.md)) unless the hub host name and device id are configured; then connect straight to the hub with the configured profile. | C `H:420-430`, `H:480-483` |
| CONN-011 | MUST | Select the hub protocol from the resolved profile: `mqttv3` = MQTT 3.1.1, `mqttv5` = MQTT 5. DPS over MQTT always uses MQTT 3.1.1; TPM registration uses HTTPS ([DPS-040](provisioning.md)). | C `H:1579-1583` |
| CONN-012 | MUST | Use TLS for every connection. Default port 8883 (TCP), or 443 for MQTT over WebSocket. A configured port applies to the hub only. | C `CC:963-972`, `H:431-439` |
| CONN-013 | MUST | MQTT over WebSocket uses subprotocol `mqtt` and path `/$iothub/websocket` for DPS and the mqttv3 hub, `/mqtt` for the mqttv5 hub, unless the application sets a path. | C `inc/azure/iot/az_iot_mqtt_iface.h:204-209`, `CC:985-995`; .NET `AbstractConnectionClient.cs:120-125`, `MqttNetAdapter/MqttNetClient.cs:120` |
| CONN-014 | MUST | DPS CONNECT: client id = registration id; username `{idScope}/registrations/{registrationId}/api-version=2026-11-02-preview`; clean session. See [DIV-004](divergences.md). | C `CC:131-134`, `CC:4163-4167`, `CC:4200`, `CC:1072-1081` |
| CONN-015 | MUST | mqttv3 hub CONNECT: client id = device id; username `{hubHost}/{deviceId}/?api-version=2025-08-01-preview&DeviceClientType={clientType}`, then `&model-id={percent-encoded modelId}` when a model id is set. `clientType` is percent-encoded. | C `CC:123-128`, `CC:1532-1553` |
| CONN-016 | MUST | mqttv5 hub CONNECT: client id = device id; username `correlationId={32 lowercase hex}&clientVersion={percent-encoded clientVersion}`. The hex is a fresh 16-byte UUIDv4 per CONNECT and is reused as the birth Correlation Data ([V5PRES-003](mqttv5/presence.md)). | C `CC:4895-4930`, `CC:5905-5923` |
| CONN-017 | MUST | `clientVersion` / `DeviceClientType` identify the SDK as `{language}/{version}` (e.g. `azsdk-c/1.0.0`, `c/1.0.0`). | C `CC:123-128`, `CC:5905-5923` |
| CONN-018 | SHOULD | Keep-alive 30 s, configurable. See [DIV-002](divergences.md). | C `H:1386` |
| CONN-019 | SHOULD | Connect timeout (transport connect to CONNACK) 30 s. | C `H:1389` |
| CONN-020 | MUST | Hub session resumes by default (`CleanSession`/`CleanStart` = false), configurable as `default`, `resume`, `clean`. | C `H:61-72`, `CC:1072-1081` |
| CONN-021 | MUST | mqttv5 CONNECT sets Session Expiry Interval, default 3600 s (raised to the will delay if larger). mqttv3 and DPS send none. | C `H:1405`, `CC:1082-1131` |
| CONN-022 | MUST | Arm a subscription-ack timer (default 60 s) at CONNACK; if any persistent SUBACK (or the birth-ack) is missing when it expires, end the session and retry as `Timeout`. | C `H:462-478`, `H:1479`, `CC:8659-8675` |
| CONN-023 | MUST | A persistent SUBSCRIBE refused with a code that maps to `SubscriptionRefused` ([ERR-047](errors.md), [ERR-048](errors.md)) goes to `Faulted`, not retried. Any other SUBACK failure (`Mqtt`, [ERR-049](errors.md)) ends the session and retries under the reconnection policy. | C `MI:190-274`, `CC:5037-5056` |

## Disconnect and reconnect

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| CONN-030 | MUST | `close` sends DISCONNECT (mqttv5 reason 0x00, or 0x04 when a will is set) and reports `Idle` when the transport closes. | C `CC:1110-1134`, `CC:8316` |
| CONN-031 | MUST | On an unplanned session loss, classify the failure ([errors.md](errors.md)) and schedule a retry under the reconnection policy ([retry.md](retry.md)), or go to `Faulted` if the failure is not retriable or the policy refuses. | C `CC:5571-5625`, `CC:1903-1997` |
| CONN-032 | MUST | Keep one retry ladder per scope, reset as in [RETRY-011](retry.md). | C `CC:1954-1967`, `CC:5498-5530` |
| CONN-033 | MUST | On session loss, fail in-flight operations that cannot survive it ([CLM-012](client-model.md)); feature specs state which ones are resent. | C `H:1606-1627` |
| CONN-034 | MUST | Re-send every persistent SUBSCRIBE on every hub connect, whether or not the session was resumed. Session resumption is a transport optimization (QoS 1 redelivery); correctness MUST NOT depend on `SessionPresent`. | C `CC:1040-1060`, `CC:5175-5195` |
| CONN-035 | MUST | Run one MQTT session at a time. To re-provision while connected, end the hub session once its in-flight deliveries settle, then open the DPS session; open the hub session only after the DPS session has ended. | C `CC:4179-4185`, `CC:9500-9519`, `CC:4815-4828`, `CC:6102-6121` |

## Re-provisioning

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| CONN-050 | MUST | Re-provision (new DPS registration) after N consecutive failed hub connect attempts; N defaults to 50. A failed local SAS signing does not count. An identity refusal resets the count. | C `H:1497`, `CC:1926-1950`, `CC:2063-2064` |
| CONN-051 | MUST | Classify an identity refusal (CONNACK [ERR-040](errors.md), or mqttv5 DISCONNECT 0x87) as `IdentityRejected`. On the hub, handle it per the identity-recovery mode: `reprovision` (CONNACK refusal → next attempt is DPS), `retryHub` (default, retry the hub on the identity-recovery ladder), `none` (go to `Faulted`). | C `H:136-148`, `CC:646-665`, `CC:2047-2139` |
| CONN-052 | MUST | Offer an explicit `requestReprovision` operation; it makes the next attempt a DPS registration and fails with `NotSupported` when DPS is not configured. | C `H:2475-2490` |
| CONN-053 | MUST | If a re-provisioning returns a different profile than the bound feature clients use, go to `Faulted` with `ProfileMismatch` ([ERR-009](errors.md)). | C `docs/architecture.md:80-82`, `CC:4681-4710` |
| CONN-054 | MUST | With more than one credential source (e.g. a DPS-issued certificate and the bootstrap one), on an identity refusal retry immediately with the next source before applying the identity-recovery policy. | C `CC:5529-5545` |

## Events

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| CONN-040 | MUST | A state event carries: scope, new state, the result that caused it (error category and native code), the error source (`transport`, `mqtt`, `dps`, `local`, or none), and, in `RetryPending`, the failure class (`transient`, `identity`, `terminal`), attempt number, next delay and whether the next attempt re-provisions. | C `H:1071-1138`; .NET `ConnectionFaultedAsync`, `ReprovisioningStartedAsync` |
| CONN-041 | MUST | Emit an event for every transition, including `Idle` after `close`. | C `CC:705` |
| CONN-042 | MUST | Report an assignment to the application (hub, device id, profile, issued certificates) before connecting to the assigned hub. | C `CC:4811-4813`, `H:2355-2394` |
