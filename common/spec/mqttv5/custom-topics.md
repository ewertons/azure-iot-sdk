# mqttv5 custom topics

Publish only. C: `CT` = `c/src/mqttv5/custom_topic_client.c`, `CTH` = `c/inc/azure/iot/mqttv5/az_iot_custom_topic_client.h`.

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V5CT-001 | MUST | Reject a topic (`InvalidArgument`) if it is empty, if its first level is `ih`, if it contains `+`, `#` or U+0000, if it is not valid UTF-8 (overlong forms and surrogates count as invalid), if it is over 256 bytes, or if it has more than 15 levels. | C `CT:250-289`, `CTH:30-33`; .NET `MQTTv5/CustomTopics/CustomTopicsClient.cs:39-44,161-210` |
| V5CT-002 | MUST | Template formatting replaces every `{deviceId}` (case-sensitive) with the device id. Any other `{` or `}` is `InvalidArgument`. | C `CT:85-140`, `CTH:36` |
| V5CT-003 | MUST | Publish exactly the application's QoS (0 by default, or 1), payload, optional Content Type, user properties (key not empty) and Message Expiry (0 means none). Add no `type`, Correlation Data or Response Topic. | C `CT:150-183`, `CTH:43-57` |
| V5CT-004 | MUST | At QoS 1, report the PUBACK reason code and reason string to the application. | C `CTH:67-69` |
| V5CT-005 | MUST | Offer no subscribe API. | C `CTH:12` |

See [DIV-208](divergences.md).
