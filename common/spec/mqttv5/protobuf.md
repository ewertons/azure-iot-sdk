# mqttv5 protobuf encoding

Schemas: [`common/Protos`](../../Protos/README.md). C: `P3` = `c/src/core/proto3.c`.

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V5PB-001 | MUST | Encode as standard proto3, writing fields in ascending field number. Omit fields whose value is the default, except where a feature says otherwise ([V5TWIN-002](twin.md), [V5TWIN-003](twin.md), and a `oneof` arm, which is always written). | C `c/src/mqttv5/twin_client.c:395-401`, `CC:4930-4936` |
| V5PB-002 | MUST | Varints are little-endian base-128, at most 10 bytes, and the 10th byte carries at most 1 bit. Encode negative `int32` as a 10-byte sign-extended varint. | C `P3:11-50`, `c/src/core/internal/proto3.h:32-47` |
| V5PB-003 | MUST | When decoding, skip unknown fields of wire type VARINT, I64, LEN or I32. | C `P3:118-158` |
| V5PB-004 | MUST | Reject as `Protocol`: field number 0 or over 536870911, wire types 3, 4, 6 and 7, a varint that is truncated, overflows or is longer than 10 bytes, and a length that runs past the end. | C `P3:44-116`, `P3:118-158` |
| V5PB-005 | MUST | A zero-length LEN field counts as present. An absent `optional bytes` field counts as missing. | C `P3:86-116` |
| V5PB-006 | MAY | Reject a known field that has the wrong wire type, or skip it as unknown. Vectors MUST NOT depend on which. See [DIV-206](divergences.md). | C `c/src/mqttv5/twin_client.c:765-768`, `CC:4987-4991` |

`CC` = `c/src/core/connection_client.c`.
