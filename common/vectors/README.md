# Test vectors

Language-neutral inputs and expected outputs for the behavior in [common/spec](../spec/README.md). Every SDK
runs every vector it supports in its unit tests. A vector that an SDK cannot run (for example, the feature
is not implemented) is skipped by that SDK, never edited to match it.

## Files

| File | Covers |
| --- | --- |
| [sas-token.json](sas-token.json) | SAS string to sign, signature, resource URI, group-key derivation, MQTT password |
| [retry.json](retry.json) | Backoff delay bounds and give-up per attempt |
| [dps.json](dps.json) | DPS register and poll topics and body, assignment parsing, `connectionProfile` selection |
| [mqttv3-telemetry.json](mqttv3-telemetry.json) | Telemetry topic and property encoding |
| [mqttv3-c2d.json](mqttv3-c2d.json) | C2D topic parsing and property decoding |
| [mqttv3-twin.json](mqttv3-twin.json) | Twin get and patch topics, response status mapping, desired updates |
| [mqttv3-direct-methods.json](mqttv3-direct-methods.json) | Method request parsing and response topic |
| [mqttv3-file-upload.json](mqttv3-file-upload.json) | File upload HTTPS requests and response parsing |
| [mqttv5-presence.json](mqttv5-presence.json) | Birth encoding and birth-ack acceptance |
| [mqttv5-telemetry.json](mqttv5-telemetry.json) | Telemetry topic and MQTT 5 properties |
| [mqttv5-twin.json](mqttv5-twin.json) | Twin get and reported patch encoding, response decoding |
| [mqttv5-direct-methods.json](mqttv5-direct-methods.json) | Probe and exec decoding, probe-ack, abandon and result encoding |
| [mqttv5-custom-topics.json](mqttv5-custom-topics.json) | `{deviceId}` expansion and topic validation |
| [protobuf.json](protobuf.json) | Proto3 encodings of the [common/Protos](../Protos/README.md) messages |

## Format

Each `<name>.json` has a schema [schemas/\<name\>.schema.json](schemas) (JSON Schema 2020-12) and sets
`"$schema": "./schemas/<name>.schema.json"`.

```json
{
  "$schema": "./schemas/retry.schema.json",
  "title": "...",
  "vectors": [
    { "id": "unique-in-file", "kind": "optional, selects the operation", "description": "...",
      "covers": ["RETRY-003"], "input": { }, "expected": { } }
  ]
}
```

| Convention | Meaning |
| --- | --- |
| `covers` | Spec IDs the vector checks. Each MUST be defined in `common/spec`. |
| `kind` | The operation under test when a file has more than one. |
| `...Hex`, `hex` | Bytes as lowercase hex. A value given as `x` or `xHex` has exactly one of them. |
| `error` | Anywhere in `expected`: an error category from [errors.md](../spec/errors.md); `null` means success. |
| `{rid}` | A request id the SDK chooses. In `expected`, it matches any id the SDK may generate ([V3TWIN-004](../spec/mqttv3/twin.md), [DPS-004](../spec/provisioning.md)) and the runner captures it. In a response vector's `input`, the runner first issues the request named by `input.operation`, then replaces `{rid}` with that request's id. A literal id in an input (e.g. `99`) is one the SDK has not issued. |
| `null` input | Argument absent. |

## Validation

```sh
python3 -m pip install -r common/eng/requirements.txt
python3 common/eng/validate_vectors.py
```

CI ([ci-common-spec](../../.github/workflows/ci-common-spec.yml)) runs it on every pull request and on
pushes to `main` and `releases/public-preview`.
