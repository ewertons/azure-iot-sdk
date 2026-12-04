# mqttv5 features

IoT Hub over MQTT 5. CONNECT: [CONN-016](../connection.md). C: `CC` = `c/src/core/connection_client.c`, `MI` = `c/src/core/mqtt_iface.c`.
.NET paths are relative to `dotnet/src/Microsoft.Azure.Iot.Device/`.

## Feature matrix

| Feature | Device → hub (`ih/{deviceId}/srv/…`) | Hub → device (`ih/{deviceId}/dev/…`) | QoS out | Payload | Spec |
| --- | --- | --- | --- | --- | --- |
| Presence (birth) | `presence` `birth:1` | `presence` `birth-ack:1` | 0 | protobuf | [presence.md](presence.md) |
| Telemetry | `telemetry` `telemetry:1` | none | 1 | opaque | [telemetry.md](telemetry.md) |
| Twin | `twin` `get:1`, `reported-patch:1` | `twin` `get-response:1`, `reported-patch-response:1`, `desired-patch:1`, `twin-push:1` | 0 | protobuf | [twin.md](twin.md) |
| Direct methods | `methods` `probe-ack:1`, `result:1`, `abandon:1` | `methods` `probe:1`, `exec:1` | 1 | protobuf | [direct-methods.md](direct-methods.md) |
| Custom topics | any topic not under `ih/` | none | 0 or 1 | opaque | [custom-topics.md](custom-topics.md) |
| C2D, file upload, certificate renewal | not supported (`NotSupported`) | | | | |

Protobuf rules: [protobuf.md](protobuf.md). Divergences from .NET: [divergences.md](divergences.md).

## Common rules

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V5TOP-001 | MUST | After CONNACK, subscribe exactly once to `ih/{deviceId}/dev/#` at QoS 1 and wait for the SUBACK. No feature subscribes on its own. | C `CC:171`, `CC:5276-5316`; .NET `MQTTv5/Connection/ConnectionClient.cs:274` |
| V5TOP-002 | MUST | Every message the SDK sends to `ih/…` carries exactly one user property `type` = `{name}:{version}`. This spec defines version `1` only. | C `CC:175-176`, `c/src/mqttv5/twin_client.c:46-47` |
| V5TOP-003 | MUST | Route an inbound message by exact topic, then by `type`. Drop it if the topic is not one of the `dev/` topics above, if `type` is missing, or if `type` is not a version-1 value of that feature. Exceptions: [V5PRES-005](presence.md), and a twin response whose Correlation Data matches a pending request, which fails that request ([V5TWIN-005](twin.md)). | C `c/src/mqttv5/twin_client.c:132-151`, `c/src/mqttv5/direct_method_client.c:391-404` |
| V5TOP-004 | MUST | A request id and a connection nonce are 16-byte UUIDv4s (octet 6 high nibble `4`, octet 8 top bits `10`), sent as MQTT 5 Correlation Data. An inbound Correlation Data that is not 16 bytes does not match. | C `CC:178-198`, `c/src/core/internal/connection_client_internal.h:133` |
| V5TOP-005 | MUST | Every protobuf message carries Content Type `application/protobuf`. Exception: the C birth sets no Content Type ([DIV-201](divergences.md)). | C `c/src/mqttv5/twin_client.c:45`, `c/src/mqttv5/direct_method_delivery.c:59-83` |
| V5TOP-006 | MUST | Never set Topic Alias, Response Topic or Payload Format Indicator. | C `c/inc/azure/iot/az_iot_mqtt_iface.h:153-157` |
| V5TOP-007 | MUST | Map PUBACK reason codes per [ERR-050](../errors.md)..[ERR-052](../errors.md); codes below 0x80 are success. | C `MI:276-318` |
