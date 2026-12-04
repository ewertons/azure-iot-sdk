# mqttv5 twin

C: `TW` = `c/src/mqttv5/twin_client.c`, `TH` = `c/inc/azure/iot/mqttv5/az_iot_twin_client.h`. Schema: [`twin.proto`](../../Protos/twin.proto).

```mermaid
sequenceDiagram
    participant D as Device
    participant H as Hub
    Note over D,H: after birth-ack{desired_version=Dv, reported_version=Rv}
    D->>H: srv/twin get:1  CD=uuid1  TwinGet{sections=BOTH}
    H-->>D: dev/twin get-response:1  CD=uuid1  TwinGetResponse{versions, payloads}
    D->>H: srv/twin reported-patch:1  CD=uuid2  ReportedPatch{if_match=Rv, payload}
    H-->>D: dev/twin reported-patch-response:1  CD=uuid2  {result=OK, version=Rv+1}
    H-->>D: dev/twin desired-patch:1  CD=nonce  DesiredPatch{version=Dv+1, payload}
    H-->>D: dev/twin twin-push:1  CD=nonce  TwinPush{desired, reported}
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V5TWIN-001 | MUST | Send requests to `ih/{deviceId}/srv/twin` at QoS 0. Each carries `application/protobuf` and a new request UUID as Correlation Data. | C `TW:37-47`, `TW:462-463`, `TW:586` |
| V5TWIN-002 | MUST | GET: `type` = `get:1`, payload `TwinGet`. Always write `sections` (default BOTH = 3, valid range 1..3). Omit `if_not_match_*` when 0. | C `TW:387-402`; `TH:309-440` |
| V5TWIN-003 | MUST | Reported patch: `type` = `reported-patch:1`, payload `ReportedPatch`. Omit `if_match` when 0. Always write `payload`, even when it is empty (`12 00`). | C `TW:1484-1494` |
| V5TWIN-004 | MUST | Accept inbound messages only on exactly `ih/{deviceId}/dev/twin`. Route `desired-patch:1` and `twin-push:1` per V5TWIN-006; route anything else by Correlation Data per V5TWIN-005, whatever its `type`. | C `TW:48-51`, `TW:132-151`, `TW:1036-1095` |
| V5TWIN-005 | MUST | Match a response to a pending request by Correlation Data. Drop a response that matches no request. If a matched response has a missing, unsupported or wrong `type`, or a malformed payload, fail the request with `Protocol`. | C `TW:153-178`, `TW:1063-1095` |
| V5TWIN-006 | MUST | Accept `desired-patch` and `twin-push` only when Correlation Data equals the current connection nonce. Drop them otherwise. | C `TW:181-186`, `TW:1046-1050`; .NET `Unified/Twin/TwinEngine.cs:1859` |
| V5TWIN-007 | MUST | A decoded `ReportedPatchResponse` completes the request successfully and exposes `result` (OK=1, VERSION_MISMATCH=2, PAYLOAD_INVALID=3, PAYLOAD_TOO_LARGE=4, INTERNAL_ERROR=5) and `version`; the application judges `result`. Set the reported service version to `version` whatever the result. | C `TW:984-1030`, `TH:76-93` |
| V5TWIN-008 | MUST | Time out a request (default 60 s) with `Timeout`. After session loss, resend a pending GET and fail a pending reported patch with `NotConnected`. | C `TH:182`, `TW:499-560` |
| V5TWIN-009 | MUST | Bound pending application requests. Reject a request beyond the bound immediately. | C `TW:632-645`, `TW:1325-1327` |
| V5TWIN-010 | MUST | Track the desired service version, the desired device version (the last one handed to the application) and the reported service version. Take the service versions from each accepted birth-ack. If the birth-ack desired version is lower than the device version, a snapshot is required. | C `TW:188-195`, `TW:1102-1130` |
| V5TWIN-011 | MUST | Deliver a desired patch only when it has a payload, no snapshot is required, and `version` = device version + 1. In every other case (a gap, a duplicate, or a version probe with no payload), only raise the service version. | C `TW:936-947` |
| V5TWIN-012 | MUST | When the service version is greater than the device version, or a snapshot is required, send one internal GET with `sections=DESIRED` and `if_not_match_desired` = device version (0 when a snapshot is required). Deliver the answer as a snapshot only if it carries a payload and, unless a snapshot is required, is newer. When a snapshot is required, deliver it whatever its version (rollback) and set the device version to it. | C `TW:404-413`, `TW:651-737`, `TW:719-739` |
| V5TWIN-013 | MUST | `if_match` on a reported patch defaults to the reported service version. That version is updated from twin-push, GET responses and patch responses. | C `TW:1445-1458` |
| V5TWIN-014 | MUST | After an accepted birth-ack, if a push is expected (for some section, its push bit was set and its birth-ack version is neither 0 nor the version the Birth advertised) and has not yet arrived, wait for it using the defensive timeout ([V5PRES-008](presence.md)). On expiry, end the session with `Timeout`. | C `TW:198-345`; .NET `MQTTv5/Connection/ConnectionClient.cs:530-535` |

See [DIV-205](divergences.md) and [DIV-206](divergences.md).
