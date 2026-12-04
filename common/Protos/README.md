# Protobuf schemas

Wire schemas for the mqttv5 hub. mqttv3 and DPS use JSON and do not use these files. Each message travels
as one MQTT 5 PUBLISH payload with Content Type `application/protobuf`; the MQTT 5 user property `type`
names the message and its version. Encoding rules: [spec/mqttv5/protobuf.md](../spec/mqttv5/protobuf.md).
Byte-level examples: [vectors/protobuf.json](../vectors/protobuf.json).

These files are the wire contract. Do not renumber, retype or remove a field. Options that only steer code
generation (for example `java_package`) do not change the wire format.

| File | Package | Feature | Messages (`type`) | Direction, topic | Spec |
| --- | --- | --- | --- | --- | --- |
| [presence.proto](presence.proto) | none | Presence | `Birth` (`birth:1`) | device → `ih/{deviceId}/srv/presence` | [presence](../spec/mqttv5/presence.md) |
| | | | `BirthAck` (`birth-ack:1`) | `ih/{deviceId}/dev/presence` → device | |
| [twin.proto](twin.proto) | none | Device twin | `TwinGet` (`get:1`), `ReportedPatch` (`reported-patch:1`) | device → `ih/{deviceId}/srv/twin` | [twin](../spec/mqttv5/twin.md) |
| | | | `TwinGetResponse` (`get-response:1`), `ReportedPatchResponse` (`reported-patch-response:1`), `TwinPush` (`twin-push:1`), `DesiredPatch` (`desired-patch:1`) | `ih/{deviceId}/dev/twin` → device | |
| [directmethods.proto](directmethods.proto) | `iothub.methods.v1` | Direct methods | `ProbeAck` (`probe-ack:1`), `Abandon` (`abandon:1`), `Result` (`result:1`) | device → `ih/{deviceId}/srv/methods` | [direct methods](../spec/mqttv5/direct-methods.md) |
| | | | `Probe` (`probe:1`), `Exec` (`exec:1`) | `ih/{deviceId}/dev/methods` → device | |

`directmethods.proto` imports `google/protobuf/timestamp.proto`, a well-known type that ships with `protoc`
(the `include/` directory of the release archive) and with each language's protobuf runtime.

## Current users

| SDK | How |
| --- | --- |
| .NET | `Grpc.Tools` `<Protobuf Include=...>` items in `dotnet/src/Microsoft.Azure.Iot.Device/Microsoft.Azure.Iot.Device.csproj`. |
| C | Hand-written proto3 codec (`c/src/core/proto3.c`, `c/src/mqttv5/`); no code generation. |

## Generating code

Run from the repository root. Use the `protoc` release that matches the protobuf runtime version the SDK
depends on.

### Python

```sh
protoc -I common/Protos --python_out=<out> --pyi_out=<out> common/Protos/*.proto
```

Produces `presence_pb2.py`, `twin_pb2.py` and `directmethods_pb2.py` (plus `.pyi` stubs). The
`protobuf` runtime must be at least as new as `protoc`. `grpcio-tools` (`python -m grpc_tools.protoc`)
works too and bundles the well-known types.

### Java

```sh
protoc -I common/Protos --java_out=<out> common/Protos/*.proto
```

`directmethods.proto` generates `iothub.methods.v1.Directmethods`. `presence.proto` and `twin.proto`
declare no package, so they generate `Presence` and `Twin` into the default package, which a named
package cannot import. Before a Java client uses them, add `option java_package` (and optionally
`option java_multiple_files = true`) to those files. This changes generated code only, not the wire.

### Rust (prost)

`build.rs`, with `prost-build` as a build dependency and `prost` and `prost-types` as dependencies:

```rust
fn main() -> std::io::Result<()> {
    let dir = "../common/Protos"; // relative to the crate
    prost_build::compile_protos(
        &[
            format!("{dir}/presence.proto"),
            format!("{dir}/twin.proto"),
            format!("{dir}/directmethods.proto"),
        ],
        &[dir],
    )
}
```

```rust
// Files without a package are generated into `_.rs`.
pub mod hub { include!(concat!(env!("OUT_DIR"), "/_.rs")); }
pub mod methods { include!(concat!(env!("OUT_DIR"), "/iothub.methods.v1.rs")); }
```

`prost-build` runs `protoc`: put it on `PATH`, set `PROTOC`, or use `protoc-bin-vendored`.
`google.protobuf.Timestamp` maps to `prost_types::Timestamp`.

## Checking generated code

Every SDK MUST encode and decode [vectors/protobuf.json](../vectors/protobuf.json) byte for byte.
