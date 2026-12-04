# mqttv3 direct methods

C: `DM` = `src/mqttv3/direct_method_client.c`, `DH` = `inc/azure/iot/mqttv3/az_iot_direct_method_client.h`.

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V3DM-001 | MUST | Subscribe `$iothub/methods/POST/#` at QoS 0. | C `DM:353-362`; .NET `Unified/Connection/ConnectionClient.cs:296` |
| V3DM-002 | MUST | Parse `$iothub/methods/POST/{name}/?$rid={rid}`: `name` is the non-empty text up to the next `/`, not decoded, at most 95 bytes; `rid` is the opaque, non-empty text after `?$rid=` to the end of the topic, at most 31 bytes. | C `DM:176-223`, `inc/azure/iot/az_iot_message.h:225-227` |
| V3DM-003 | MUST | Drop (do not dispatch, do not respond) a request that fails V3DM-002. See [DIV-105](divergences.md). | C `DM:237-244` |
| V3DM-004 | MUST | Respond by publishing to `$iothub/methods/res/{status}/?$rid={rid}` with `rid` echoed byte for byte and `status` as signed decimal. Payload is the application's bytes, sent as is (may be empty). | C `DM:476-499` |
| V3DM-005 | SHOULD | Publish the response at QoS 0. See [DIV-105](divergences.md). | C `DM:476-499` |
| V3DM-006 | MUST | Allow one response per request. A second response, or one to an unknown request, fails with `InvalidArgument`. | C `DM:457-462` |
| V3DM-007 | MUST | Expire an unanswered request after the response timeout (default 300 s); a late response sends nothing and fails with `Timeout`, or with `InvalidArgument` once the request's slot was reclaimed (by that late response or by the next incoming request). | C `DH:29`, `DM:54-71`, `DM:435-474` |
| V3DM-008 | MUST | Forget open requests at session end; a later response fails with `NotConnected` and sends nothing. | C `DM:74-94`, `DM:448-456` |
| V3DM-009 | MUST | Bound concurrent open requests (C default 4); drop a request beyond it (the service times it out). | C `DH:34-38`, `DM:167-173` |
