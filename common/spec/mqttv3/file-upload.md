# mqttv3 file upload

HTTPS to the hub, outside the MQTT session. C: `FU` = `src/mqttv3/file_upload_client.c`.

```mermaid
sequenceDiagram
    participant D as Device
    participant H as Hub (HTTPS)
    participant B as Storage
    D->>H: POST /devices/{deviceId}/files?api-version=2021-04-12  {"blobName":"x"}
    H-->>D: 200 {"correlationId","hostName","containerName","blobName","sasToken"}
    D->>B: PUT https://{hostName}/{containerName}/{blobName}{sasToken}
    D->>H: POST /devices/{deviceId}/files/notifications?api-version=2021-04-12  {"correlationId","isSuccess","statusCode","statusDescription"}
    H-->>D: 204
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| V3FU-001 | MUST | Request the upload: `POST https://{hubHost}/devices/{pctenc(deviceId)}/files?api-version={v}`, `Content-Type: application/json`, body `{"blobName":"{name}"}` (JSON-escaped). See [DIV-107](divergences.md) for `{v}`. | C `FU:37-47`, `FU:150-167`, `FU:267-282` |
| V3FU-002 | MUST | Authenticate with `Authorization: {hub SAS token}` ([AUTH-021](../authentication.md)) when using SAS, or with the TLS client certificate. | C `FU:292-311` |
| V3FU-003 | MUST | Require top-level strings `correlationId`, `hostName`, `containerName`, `blobName`, `sasToken`; a missing one is `Protocol`. The blob URI is `https://{hostName}/{containerName}/{blobName}{sasToken}`. | C `FU:125-147`, `FU:476-488` |
| V3FU-004 | MUST | Notify completion: `POST https://{hubHost}/devices/{pctenc(deviceId)}/files/notifications?api-version={v}`, body `{"correlationId":"{id}","isSuccess":{bool},"statusCode":{200 if success else 0},"statusDescription":"{Succeeded or Failed}"}` in this member order. | C `FU:44-60`, `FU:172-202` |
| V3FU-005 | MUST | Map HTTP status: 2xx success; 404 `NotFound`; 429 `Busy`; other 4xx `InvalidArgument`; other `Protocol`. See [DIV-107](divergences.md). | C `FU:206-225` |
| V3FU-006 | MUST | Not available on mqttv5 ([CLM-004](../client-model.md)). | C `FU:17-19`; .NET `Unified/FileUpload/FileUploadClient.cs:200,244` |
