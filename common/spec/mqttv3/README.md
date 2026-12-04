# mqttv3 features

IoT Hub over MQTT 3.1.1. CONNECT: [CONN-015](../connection.md). C sources are relative to `c/`,
.NET sources to `dotnet/src/Microsoft.Azure.Iot.Device/`.

## Feature matrix

| Feature | Publish (device → hub) | Subscribe (hub → device) | QoS out / in | Spec |
| --- | --- | --- | --- | --- |
| Telemetry | `devices/{deviceId}/messages/events/{props}` | none | 1 / - | [telemetry.md](telemetry.md) |
| C2D | none | `devices/{deviceId}/messages/devicebound/#` | - / 1 | [c2d.md](c2d.md) |
| Twin | `$iothub/twin/GET/?$rid={rid}`, `$iothub/twin/PATCH/properties/reported/?$rid={rid}` | `$iothub/twin/res/#`, `$iothub/twin/PATCH/properties/desired/#` | 0 / 0 | [twin.md](twin.md) |
| Direct methods | `$iothub/methods/res/{status}/?$rid={rid}` | `$iothub/methods/POST/#` | 0 / 0 | [direct-methods.md](direct-methods.md) |
| File upload | HTTPS, not MQTT | - | - | [file-upload.md](file-upload.md) |
| Certificate renewal | `$iothub/credentials/POST/issueCertificate/?$rid={rid}` | `$iothub/credentials/res/#` | 1 / 1 | [certificate-renewal.md](certificate-renewal.md) |
| Custom topics | not supported | | | |

Divergences from .NET: [divergences.md](divergences.md).

## Common rules

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V3TOP-001 | MUST | A feature client of this folder works only on an mqttv3 connection ([CLM-004](../client-model.md)). | C `src/mqttv3/telemetry_client.c:29-30`, `twin_client.c:602`, `direct_method_client.c:321`, `c2d_client.c:99-100`, `file_upload_client.c:337-338` |
| V3TOP-002 | MUST | Subscribe a feature's filters on every hub connect while the feature client exists ([CONN-034](../connection.md)). A refused SUBACK fails the session ([CONN-023](../connection.md)). | C `src/mqttv3/twin_client.c:630-649`, `c2d_client.c:80-88`, `direct_method_client.c:353-362` |
| V3TOP-003 | MUST | Percent-encode (property keys and values, ids in URLs) every byte outside the RFC 3986 unreserved set `A-Z a-z 0-9 - . _ ~` as `%XX`, uppercase hex. Space is `%20`, never `+`. Operate on UTF-8 bytes. | C `src/core/span_writer.c:119-160` |
| V3TOP-004 | MUST | Percent-decode `%XX` (either hex case). Leave `+` unchanged. A truncated or non-hex escape, or one that decodes to NUL, is malformed (`Protocol`). | C `src/core/span_writer.c:241-253`, `src/core/message.c:21-26` |
| V3TOP-005 | MUST | Parse a query string (`?k=v&k2=v2`) by matching a name only when followed by `=`; the value runs to the next `&` or the end. | C `src/mqttv3/twin_client.c:103-128` |
