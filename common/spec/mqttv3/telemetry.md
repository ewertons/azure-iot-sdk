# mqttv3 telemetry

C: `T` = `src/mqttv3/telemetry_client.c`, `M` = `inc/azure/iot/az_iot_message.h`.

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V3TEL-001 | MUST | Publish to `devices/{deviceId}/messages/events/` followed by the property bag (no `?`, no leading `&`). With no properties the topic ends in `/`. See [DIV-101](divergences.md). | C `T:59-82` |
| V3TEL-002 | MUST | Property bag: pairs in caller order, `pctenc(key)=pctenc(value)` ([V3TOP-003](README.md)), joined by `&`. System properties are passed by their plain names (`$.ct`) and encoded like any key (`%24.ct`). | C `T:63-82`, `M:23-51` |
| V3TEL-003 | MUST | A null value is sent as the bare encoded key (no `=`); an empty value as `key=`; a null or empty key is skipped. | C `T:67-80` |
| V3TEL-004 | MUST | System property names: `$.ct` content type, `$.ce` content encoding, `$.mid` message id, `$.cid` correlation id, `$.uid` user id, `$.ctime` creation time, `$.sub` component. Unknown `$`-names are sent as given. | C `M:42-51` |
| V3TEL-005 | MUST | QoS 1, retain false. The payload is opaque bytes. | C `T:93-98`, `T:118-122` |
| V3TEL-006 | MUST | Fail the send with `CapacityExceeded` when the topic exceeds the SDK's limit (C: 511 bytes) rather than truncate. | C `T:17`, `T:111-116` |
| V3TEL-007 | MUST | Complete each send exactly once: PUBACK → success; session end first → `NotConnected`; pool full at send → `Busy` ([CLM-012](../client-model.md), [CLM-013](../client-model.md)). | C `inc/azure/iot/mqttv3/az_iot_telemetry_client.h:37-65` |
