# Azure IoT device SDK specification

Language-neutral, normative behavior of the Azure IoT device SDKs. Every SDK in this repository
(C, .NET, and new ones) implements it, passes the [test vectors](../vectors) and cites the
requirement IDs below in its tests.

Derived from the C SDK (`c/`) and the .NET SDK (`dotnet/`). Where they differ, the difference and
the recommended behavior are in [divergences.md](divergences.md); unless a divergence says it awaits a
decision, the normative text follows the
recommendation and links the divergence.

## Documents

| Document | Scope | ID prefix |
| --- | --- | --- |
| [client-model.md](client-model.md) | ConnectionClient, feature clients, lifecycle, callbacks | `CLM` |
| [connection.md](connection.md) | State machine, connect, reconnect, re-provisioning | `CONN` |
| [provisioning.md](provisioning.md) | DPS over MQTT and HTTPS, `connectionProfile`, CSR | `DPS` |
| [authentication.md](authentication.md) | X.509, CSR, hardware keys, SAS | `AUTH` |
| [retry.md](retry.md) | Backoff, retriable failures, give-up | `RETRY` |
| [errors.md](errors.md) | Error categories, C and .NET mapping | `ERR` |
| [divergences.md](divergences.md) | C vs .NET differences (core) | `DIV` |
| [mqttv3/](mqttv3/README.md) | Features over the MQTT 3.1.1 hub | `V3*` |
| [mqttv5/](mqttv5/README.md) | Features over the MQTT 5 hub | `V5*` |

## Terms

| Term | Meaning |
| --- | --- |
| mqttv3 | IoT Hub over MQTT 3.1.1 (`$iothub/...`, `devices/...` topics). |
| mqttv5 | IoT Hub over MQTT 5 (`ih/{deviceId}/...` topics, protobuf payloads). |
| DPS | Azure IoT Hub Device Provisioning Service. Always MQTT 3.1.1 (or HTTPS for TPM). |
| ConnectionClient | The one object per device that provisions, connects and reconnects. |
| Feature client | Telemetry, twin, direct methods, ... bound to one ConnectionClient. |
| Session | One MQTT connection from CONNACK to disconnect. |
| Scope | The endpoint a state applies to: `dps` or `hub`. |

## Feature support

| Feature | mqttv3 | mqttv5 | Spec |
| --- | --- | --- | --- |
| Telemetry | Yes | Yes | [v3](mqttv3/telemetry.md), [v5](mqttv5/telemetry.md) |
| Device twin | Yes | Yes | [v3](mqttv3/twin.md), [v5](mqttv5/twin.md) |
| Direct methods | Yes | Yes | [v3](mqttv3/direct-methods.md), [v5](mqttv5/direct-methods.md) |
| Cloud-to-device | Yes | No | [v3](mqttv3/c2d.md) |
| File upload (HTTPS) | Yes | No | [v3](mqttv3/file-upload.md) |
| Certificate renewal over the hub | Yes | No | [v3](mqttv3/certificate-renewal.md) |
| Custom topics (publish) | No | Yes | [v5](mqttv5/custom-topics.md) |
| Presence (birth) | No | Yes | [v5](mqttv5/presence.md) |
| DPS provisioning, CSR | Yes | Yes | [provisioning.md](provisioning.md) |

## Conventions

- Keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are as in
  [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).
- A requirement is a table row whose first cell is its ID: `PREFIX-NNN` (`[A-Z][A-Z0-9]*-[0-9]{3}`).
  IDs are stable: never renumber or reuse one; mark a withdrawn one `Withdrawn`.
- Tests and vectors cite IDs (vectors: `"covers": ["CONN-012"]`). `common/eng/validate_vectors.py`
  fails on a cited ID that no spec file defines, on an ID defined twice, and on a link
  `[ID](file.md)` whose file does not define ID.
- `Source` cells cite the code a requirement was derived from, relative to `c/` (C) or
  `dotnet/src/Microsoft.Azure.Iot.Device/` (.NET), as of this document's commit.
- Wire literals are in code font and are exact, including case. `{name}` is a placeholder.
- Durations are milliseconds (`ms`) or seconds (`s`). Defaults are configurable unless marked fixed.
- Threading and async style are left to each language; only the guarantees here are normative.
