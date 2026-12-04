# mqttv5 telemetry

C: `T` = `c/src/mqttv5/telemetry_client.c`.

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V5TEL-001 | MUST | Publish to `ih/{deviceId}/srv/telemetry` at QoS 1. The payload is opaque bytes. | C `T:16`, `T:50-58`, `T:187` |
| V5TEL-002 | MUST | User properties, in this order: `type` = `telemetry:1`; `content-type` = the effective content type; then every application property in caller order, except those with an empty key, `$.ct` or `$.cid`. An application property named `type` or `content-type` is reserved: fail the send with `InvalidArgument` ([DIV-209](divergences.md)). | C `T:92-116` |
| V5TEL-003 | MUST | MQTT 5 Content Type = the application `$.ct`, or `application/json` if none is given. | C `T:151-161`, `T:190` |
| V5TEL-004 | MUST | Correlation Data = the UTF-8 bytes of the application `$.cid` when it is non-empty; otherwise none. More than 65535 bytes is `InvalidArgument`. | C `T:165-192` |
| V5TEL-005 | MUST | Set no Message Expiry. | C `T:185-194` |
| V5TEL-006 | MUST | Complete the send on PUBACK, mapped per [V5TOP-007](README.md). | C `T:193-194` |

See [DIV-204](divergences.md).
