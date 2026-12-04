# mqttv5 presence (birth handshake)

C: `CC` = `c/src/core/connection_client.c`. Schema: [`presence.proto`](../../Protos/presence.proto).

```mermaid
sequenceDiagram
    participant D as Device
    participant H as Hub
    D->>H: CONNECT (username correlationId={nonce hex})
    H-->>D: CONNACK
    D->>H: SUBSCRIBE ih/{id}/dev/# (QoS 1)
    H-->>D: SUBACK
    D->>H: PUBLISH ih/{id}/srv/presence  type=birth:1  CorrelationData=nonce  Birth{...}
    H-->>D: PUBLISH ih/{id}/dev/presence  type=birth-ack:1  CorrelationData=nonce  BirthAck{desired_version, reported_version}
    Note over D: Connected (CONN-003). Features start.
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V5PRES-001 | MUST | After the SUBACK of [V5TOP-001](README.md), publish one birth per CONNECT to `ih/{deviceId}/srv/presence` at QoS 0, with `type` = `birth:1`. | C `CC:5321-5381` |
| V5PRES-002 | MUST | The birth payload is `Birth`: `session_present` = CONNACK Session Present; `push_desired` and `push_reported` from options; `reported_version` and `desired_version` = versions the device holds (C always sends 0, see [DIV-202](divergences.md)). Omit false and zero fields. | C `CC:4930-4961`, `CC:5341-5346` |
| V5PRES-003 | MUST | The birth Correlation Data is the 16-byte connection nonce whose hex is in the CONNECT username ([CONN-016](../connection.md)). A new nonce is generated for each CONNECT. | C `CC:4860-4891`, `CC:5296-5301`, `CC:5355-5356` |
| V5PRES-004 | MUST | Accept a birth-ack only if the topic is exactly `ih/{deviceId}/dev/presence` and Correlation Data equals the current nonce. Ignore any other message on that topic. | C `CC:5383-5418` |
| V5PRES-005 | MUST | Accept `type` = `birth-ack:1`. See [DIV-203](divergences.md) for other versions. | C `CC:5383-5418`; .NET `MQTTv5/Connection/ConnectionClient.cs:354-359` |
| V5PRES-006 | MUST | Decode `BirthAck` (`desired_version` field 10, `reported_version` field 11, each defaulting to 0). A malformed ack is ignored. | C `CC:4963-5014`, `CC:5664-5669` |
| V5PRES-007 | MUST | Report the session as connected only when the birth-ack is accepted. Then hand `desired_version` and `reported_version` to the twin ([V5TWIN-010](twin.md)). | C `CC:5664-5674` |
| V5PRES-008 | MUST | Wait for the birth-ack with the defensive timeout: 300, 360, 480, then 600 s on each later consecutive miss, each plus 0–300 s of uniform jitter. The streak resets when an ack is accepted. On expiry, end the session with `Timeout` and reconnect under [retry.md](../retry.md). | C `c/src/core/internal/defensive_timeout.h:35-52`, `CC:8606-8633`; .NET `MQTTv5/Connection/ConnectionClient.cs:22-33,131-134` |
| V5PRES-009 | MUST | Ignore a birth-ack that arrives after its deadline or after close. | C `CC:5648-5662` |
