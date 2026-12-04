# mqttv3 cloud-to-device

C: `C2D` = `src/mqttv3/c2d_client.c`, `MSG` = `src/core/message.c`, `M` = `inc/azure/iot/az_iot_message.h`.

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V3C2D-001 | MUST | Subscribe `devices/{deviceId}/messages/devicebound/#` at QoS 1. | C `C2D:80-88`; .NET `Unified/Connection/ConnectionClient.cs:276` |
| V3C2D-002 | MUST | Deliver a PUBLISH whose topic starts with `devices/{deviceId}/messages/devicebound/` (this device's id only). The property bag is the rest of the topic. | C `C2D:41-74` |
| V3C2D-003 | MUST | Parse the bag: split on `&`; split each pair on the first raw `=`; decode key and value ([V3TOP-004](README.md)). A bare key has a null value; `key=` an empty value. A pair with an empty key is skipped. A leading `?` is not stripped. | C `MSG:54-90`, `M:110-114` |
| V3C2D-004 | MUST | A malformed pair yields an error for that pair only (`Protocol`); the message is still delivered and the other pairs are readable. | C `MSG:54-90` |
| V3C2D-005 | MUST | Lookup by name returns the first match. Expose `$.mid`, `$.cid`, `$.exp`, `$.ce`, `$.uid`, `$.ct` as typed fields; other pairs as application properties. `$.to` and `iothub-ack` are delivered as ordinary pairs. | C `M:110-217` |
| V3C2D-006 | MUST | The payload is opaque bytes, possibly empty. | C `M:101-106` |
| V3C2D-007 | MUST | Settle a message only by the MQTT PUBACK; there is no complete/reject/abandon on mqttv3 MQTT. | C `inc/azure/iot/mqttv3/az_iot_c2d_client.h` |
| V3C2D-008 | MUST | Document whether the PUBACK is sent before or after the handler runs (C: adapter-defined; .NET: before). See [DIV-106](divergences.md). | .NET `Unified/Telemetry/TelemetryClient.cs:39` |
