# mqttv3 twin

C: `TW` = `src/mqttv3/twin_client.c`, `TH` = `inc/azure/iot/mqttv3/az_iot_twin_client.h`.

```mermaid
sequenceDiagram
    participant D as Device
    participant H as Hub
    D->>H: SUBSCRIBE $iothub/twin/res/#, $iothub/twin/PATCH/properties/desired/# (QoS 0)
    D->>H: $iothub/twin/GET/?$rid=1 (empty payload)
    H-->>D: $iothub/twin/res/200/?$rid=1  {"desired":{..,"$version":n},"reported":{..,"$version":m}}
    D->>H: $iothub/twin/PATCH/properties/reported/?$rid=2  {"temp":21}
    H-->>D: $iothub/twin/res/204/?$rid=2&$version=m+1
    H-->>D: $iothub/twin/PATCH/properties/desired/?$version=n+1  {"x":2,"$version":n+1}
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V3TWIN-001 | MUST | Subscribe `$iothub/twin/res/#` and `$iothub/twin/PATCH/properties/desired/#` at QoS 0. | C `TW:630-649`; .NET `Unified/Connection/ConnectionClient.cs:285-286` |
| V3TWIN-002 | MUST | GET: publish an empty payload at QoS 0 to `$iothub/twin/GET/?$rid={rid}`. | C `TW:32`, `TW:402-406` |
| V3TWIN-003 | MUST | Reported patch: publish the JSON patch at QoS 0 to `$iothub/twin/PATCH/properties/reported/?$rid={rid}`. | C `TW:33`, `TW:402-406` |
| V3TWIN-004 | MUST | `{rid}` is unique among outstanding requests and at most 36 characters from `[0-9A-Za-z-]`. C uses a decimal uint32 counter from 1 that skips 0 on wrap; .NET a GUID. See [DIV-102](divergences.md). | C `TW:323-333`, `TW:620`; .NET `Unified/Twin/TwinEngine.cs:524,953` |
| V3TWIN-005 | MUST | Parse a response topic `$iothub/twin/res/{status}/?{query}`: `status` all digits and ≤ 2^31-1; `$rid` present and equal to an outstanding request. Drop a response that fails a check or matches no request. `$version` is optional; when absent or not an unsigned 64-bit decimal, use 0 and still complete the request. | C `TW:223-295` (`$version`: `TW:267-275`) |
| V3TWIN-006 | MUST | Map the status: 2xx success; 400 `InvalidArgument`; 404 `NotFound`; 413 `CapacityExceeded` ([DIV-109](divergences.md)); 429 `Busy`; other `Mqtt`. A failed GET carries no document; a failed patch no version. | C `TW:170-217` |
| V3TWIN-007 | MUST | A successful patch completes with the `$version` from the response topic (0 when absent or invalid). | C `TW:201-217` |
| V3TWIN-008 | MUST | Deliver `$iothub/twin/PATCH/properties/desired/?$version={v}` with its payload unchanged and the topic `$version` (0 when absent or invalid). | C `TW:297-317` |
| V3TWIN-009 | MUST | Time out a request (default 60 s) with `Timeout`. See [DIV-103](divergences.md). | C `TH:24`, `TW:439-446` |
| V3TWIN-010 | MUST | On session loss, resend a pending GET on the next session; fail a pending patch with `NotConnected` (it may have been applied). See [DIV-104](divergences.md). | C `TW:445-464`, `TH:146-166` |
| V3TWIN-011 | MUST | Bound outstanding requests (C default 8); reject beyond it immediately. | C `inc/azure/iot/az_iot_message.h:302-308`, `TW:487-493` |
