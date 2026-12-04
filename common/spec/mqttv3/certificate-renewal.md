# mqttv3 certificate renewal

Hub-issued operational certificate over the mqttv3 session. C: `CC` = `src/core/connection_client.c`.

```mermaid
sequenceDiagram
    participant D as Device
    participant H as Hub
    D->>H: SUBSCRIBE $iothub/credentials/res/# (QoS 1)
    D->>H: $iothub/credentials/POST/issueCertificate/?$rid={rid}  {"id":"{deviceId}","csr":"{b64}"[,"replace":"{rid}"]}
    H-->>D: $iothub/credentials/res/202/?$rid={rid}  (accepted)
    H-->>D: $iothub/credentials/res/200/?$rid={rid}  {"certificates":["{b64}",...]}
    Note over D: store chain (AUTH-014), reconnect with it
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V3CERT-001 | MUST | Subscribe `$iothub/credentials/res/#` at QoS 1 before the first request. | C `CC:10252`; .NET `Unified/Connection/ConnectionClient.cs:24,558` |
| V3CERT-002 | MUST | Publish at QoS 1 to `$iothub/credentials/POST/issueCertificate/?$rid={rid}` a JSON body `{"id":"{deviceId}","csr":"{base64 DER CSR}"}`, plus `"replace":"{rid of the request to supersede}"` only when given. | C `CC:10256-10260`; .NET `Models/CertificateManagement/IotHubCertificateSigningRequest.cs:55-71` |
| V3CERT-003 | MUST | Accept responses on `$iothub/credentials/res/{status}/?$rid={rid}[&...]` only for the open request's `rid`. | C `CC:10537-10560` |
| V3CERT-004 | MUST | 202: accepted, keep waiting. 200: read the `certificates` array (leaf first), complete as issued. Other: fail with `Mqtt`, exposing `errorCode`, `trackingId`, `retryAfter`, `info.credentialError`, `info.credentialMessage`. A malformed 200 is `Protocol`. | C `CC:10263-10269`, `CC:10546-10690` |
| V3CERT-005 | MUST | Fail an open request with `Timeout` when no response arrives within the response timeout (120 s by default). Each 202 restarts it. | C `inc/azure/iot/az_iot_connection_client.h:1412-1413`, `CC:10596-10600` |
| V3CERT-006 | MUST | Not available on mqttv5 (`NotSupported`). | C `docs/architecture.md:85-96`; .NET `MQTTv5/Connection/ConnectionClient.cs:695-700` |
