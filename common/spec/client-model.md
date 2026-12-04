# Client model

One `ConnectionClient` per device; feature clients bind to it. Threading and async style are left
to each language: callbacks, events, futures or tasks are all fine if the guarantees below hold.

```mermaid
flowchart TB
    APP[Application]
    subgraph SDK
      CC["ConnectionClient<br/>DPS, connect, reconnect,<br/>credentials, MQTT session"]
      T[Telemetry]
      TW[Twin]
      DM[Direct methods]
      X["C2D / file upload /<br/>custom topics / ..."]
    end
    APP --> CC & T & TW & DM & X
    T & TW & DM & X -- bound to --> CC
    CC --> MQTT[MQTT client] --> NET[(DPS / IoT Hub)]
```

## Objects and ownership

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| CLM-001 | MUST | Provide one ConnectionClient type that owns provisioning, the MQTT session, reconnection and credentials for one device identity. | C `docs/architecture.md:53`; .NET `AbstractConnectionClient.cs:27-36` |
| CLM-002 | MUST | Provide each feature as a separate feature client created against one ConnectionClient. A feature client MUST NOT open its own network connection (file upload's HTTPS calls excepted, [V3FU](mqttv3/file-upload.md)). | C `inc/azure/iot/mqttv3/*.h`, `mqttv5/*.h`; .NET `Unified/*/*Client.cs` ctor `(IConnectionClient)` |
| CLM-003 | MUST | Allow feature clients to be created before the ConnectionClient is opened, and keep them bound across close/open and reconnects. | C `inc/azure/iot/az_iot_connection_client.h:2452-2473` |
| CLM-004 | MUST | Reject a feature that the resolved hub generation does not support with the `ProfileMismatch` error ([ERR-009](errors.md)). If the generation is unknown at creation, the check MUST happen when it resolves, before the connection reports `Connected`. | C `docs/architecture.md:74-82`; .NET `Unified/FileUpload/FileUploadClient.cs` (`NotSupportedException`) |
| CLM-005 | MAY | Offer one feature client per generation (C: `az_iot_mqttv3_*`, `az_iot_mqttv5_*`) or one that serves both and dispatches on the resolved profile (.NET `Unified/`). See [DIV-001](divergences.md). | |
| CLM-006 | MUST | Release a feature client before the ConnectionClient it is bound to. Releasing a feature client MUST stop its callbacks and fail its pending operations ([CLM-012](#operations-and-completion)). | C `docs/connecting.md:31-46,75-76` |
| CLM-007 | MUST | After the ConnectionClient is released (deinit/dispose), refuse every call on it and its feature clients, and deliver no further callbacks. | C `az_iot_connection_client.h:2285-2296`; .NET `AbstractConnectionClient.cs:762-791` |

## Lifecycle

```mermaid
sequenceDiagram
    participant App
    participant CC as ConnectionClient
    participant F as Feature clients
    App->>CC: create(options)
    App->>F: create(CC)
    App->>CC: open()
    CC-->>App: state events (connection.md)
    App->>F: send / get / respond ...
    App->>CC: close()
    CC-->>App: Idle
    App->>F: release
    App->>CC: release
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| CLM-008 | MUST | `open` validates the configuration before any network activity. A configuration error fails `open` and emits no state event. | C `docs/connecting.md:120-122` |
| CLM-009 | MUST | `open` is valid only from `Idle`; otherwise it fails with `InvalidState` ([ERR-003](errors.md)). | C `az_iot_connection_client.h:2397-2408` |
| CLM-010 | MUST | `close` is valid in every state, cancels any pending retry or provisioning, and ends in `Idle`. Configuration and bound feature clients survive `close`. | C `az_iot_connection_client.h:2452-2473`; .NET `AbstractConnectionClient.cs:677-705` |
| CLM-011 | MUST | Expose the current connection state per scope (`dps`, `hub`) and the resolved hub profile ([DPS-020](provisioning.md)). | C `az_iot_connection_client.h:2339-2351`, `get_hub_profile()` |

## Operations and completion

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| CLM-012 | MUST | Every asynchronous operation (publish, twin request, method response, CSR, ...) completes exactly once: success, or one error category from [errors.md](errors.md). Session loss, timeout, `close` and release are completions, not silence. | C `inc/azure/iot/mqttv3/az_iot_telemetry_client.h:37-65` |
| CLM-013 | MUST | Fail a send that cannot be queued (no session and no offline queue, or the pending-publish pool full) immediately with `NotConnected` or `Busy`; do not block. | C `mqttv3/az_iot_telemetry_client.h:57-59`; .NET `Unified/Telemetry/TelemetryClient.cs:89-92` |
| CLM-014 | SHOULD | Accept per-operation cancellation where the language has an idiom for it; a cancelled operation completes with `Cancelled` ([ERR-014](errors.md)). Cancelling MUST NOT retract a message already handed to MQTT. | .NET `CancellationToken` on every `*Async` |

## Callbacks

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| CLM-015 | MUST | Deliver the callbacks of one ConnectionClient and its feature clients one at a time (never concurrently with each other). | C `docs/architecture.md:9-16`; .NET `AbstractConnectionClient.cs:1163-1170` |
| CLM-016 | MUST | Deliver state events in the order the transitions happened. Within one event, feature clients are notified before application observers, each group in registration order. | C `az_iot_connection_client.h:2305-2308` |
| CLM-017 | MUST | Deliver inbound messages of one MQTT topic in arrival order. | C `src/core/dispatch.c`; .NET `PublishReceivedAsync` |
| CLM-018 | MUST | Isolate application callbacks: an exception or error raised by one MUST NOT reach the SDK's I/O loop, skip other observers or change the connection state. | .NET `AbstractConnectionClient.cs:1163-1170` |
| CLM-019 | MUST | Let a callback call any feature-client operation. A lifecycle call (`open`, `close`, release of the ConnectionClient) from inside a callback MUST either fail with `Busy` or be deferred until the callback returns; it MUST NOT deadlock. | C `docs/connecting.md:129-135` |
| CLM-020 | MUST | Data passed to a callback (topics, payload views, error text) is valid only for the duration of the callback unless the language's ownership model makes a copy. Document which. | C `az_iot_connection_client.h:1057-1058,2310-2311` |
| CLM-021 | MUST NOT | Hold an internal lock while calling application code if the application can re-enter the SDK from that callback. | C `docs/architecture.md:9-16` |
