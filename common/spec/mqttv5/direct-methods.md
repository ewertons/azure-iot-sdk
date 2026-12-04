# mqttv5 direct methods

Two-phase invocation: probe, then exec. C: `DM` = `c/src/mqttv5/direct_method_client.c`, `DD` = `direct_method_delivery.c`, `DB` = `direct_method_budget.c` (same folder). Schema: [`directmethods.proto`](../../Protos/directmethods.proto).

```mermaid
sequenceDiagram
    participant H as Hub
    participant D as Device
    H->>D: dev/methods probe:1  CD=req  Expiry=connect budget  Probe{method_name, response_timeout_seconds}
    alt accepted
        D->>H: srv/methods probe-ack:1  CD=req  ProbeAck{ready{ready_id}}
        H->>D: dev/methods exec:1  CD=req  Exec{ready_id, params}
        D->>H: srv/methods result:1  CD=req  Result{status, body}
    else rejected
        D->>H: srv/methods probe-ack:1  CD=req  ProbeAck{rejected{reason}}
    end
    opt ready wait or exec budget expires
        D->>H: srv/methods abandon:1  CD=req  Abandon{ready_id, reason}
    end
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V5DM-001 | MUST | Accept inbound messages on exactly `ih/{deviceId}/dev/methods` with `type` = `probe:1` or `exec:1` and 16-byte Correlation Data (the request id). Drop anything else. | C `DM:391-404`, `DM:697-731`, `DM:755` |
| V5DM-002 | MUST | Send every reply to `ih/{deviceId}/srv/methods` at QoS 1, with only the `type` user property, Content Type `application/protobuf`, Correlation Data echoed from the request, and Message Expiry = the remaining budget (none when the budget is 0). | C `DD:59-83`, `DM:877` |
| V5DM-003 | MUST | Safety margin = clamp(`response_timeout_seconds` / 10, 1, 10) s, using integer division. Remaining budget = budget − floor(elapsed ms / 1000), floored at 0. A budget of 0 means no expiry. | C `DB:20-47`; .NET `MQTTv5/DirectMethods/DirectMethodClient.cs:722-726` |
| V5DM-004 | MUST | Probe: if the name is empty, too long, contains NUL or is not registered, reply `Rejected{METHOD_NOT_FOUND}`. If `response_timeout_seconds` > 0 and is ≤ minimum execution time + margin, reply `Rejected{INSUFFICIENT_TIME}`. If no invocation slot is free, reply `Rejected{DEVICE_BUSY}`. Otherwise the application decides, or the probe is accepted by default. | C `DM:440-497` |
| V5DM-005 | MUST | Accept: reply `Ready{ready_id}` with a fresh random 16-byte id. The ready token expires at now + remaining connect budget + response timeout + margin. A probe for a request id already accepted is not answered again. | C `DM:406-415`, `DM:528-542` |
| V5DM-006 | MUST | Do not send a reply whose finite budget has less than 1 s left. | C `c/src/mqttv5/internal/direct_method_budget.h:32`, `DD:228-233` |
| V5DM-007 | MUST | Exec: ignore it if there is no live token for the request id or the `ready_id` differs. Drop a malformed exec but keep the token. Send `Abandon{INSUFFICIENT_TIME}` when the exec has a budget and it is ≤ margin + minimum execution time, or when it has none (budget 0) and the maximum unconfirmed delivery time (V5DM-008) is ≤ minimum execution time (no margin). Otherwise consume the token (single use) and invoke the handler with the method name and `params`. Ignore `exec_start`. | C `DM:590-695`, `DM:624-656` |
| V5DM-008 | MUST | Result deadline = receipt + (exec budget − margin) s. With no exec budget, it is receipt + the maximum unconfirmed delivery time (default 300 s). | C `DB:49-65`; `c/inc/azure/iot/az_iot_connection_client.h:1407-1409` |
| V5DM-009 | MUST | Respond with `Result{status, body}` before the deadline. After the deadline, the response fails with `Timeout` and nothing is sent. A body over the limit fails with `CapacityExceeded`, and the request stays answerable. | C `DM:1184-1304` |
| V5DM-010 | MUST | If a ready token expires after its probe-ack was sent, send `Abandon{READY_WAIT_TIMEOUT}`. If its probe-ack was never sent, drop it silently. An invocation that passes its result deadline frees its slot and sends nothing. | C `DM:323-383` |
| V5DM-011 | MUST | Hold replies that cannot be sent while disconnected, and send them after reconnect if their budget still allows it. Recompute Message Expiry on each send. | C `DD:213-309`, `DM:556-565` |

See [DIV-207](divergences.md).
