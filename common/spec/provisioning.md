# Provisioning (DPS)

C: `CC` = `c/src/core/connection_client.c`, `PC` = `c/deps/azure-sdk-for-c/sdk/src/azure/iot/az_iot_provisioning_client.c`,
`TPM` = `c/src/core/dps_tpm_client.c`. .NET (relative to `dotnet/src/Microsoft.Azure.Iot.Device/`):
`ACC` = `AbstractConnectionClient.cs`.

## Registration over MQTT

```mermaid
sequenceDiagram
    participant D as Device
    participant DPS
    D->>DPS: CONNECT (CONN-014), SUBSCRIBE $dps/registrations/res/# QoS 1
    DPS-->>D: SUBACK
    D->>DPS: PUBLISH $dps/registrations/PUT/iotdps-register/?$rid={rid}  {"csr":..,"payload":..}
    DPS-->>D: $dps/registrations/res/202/?$rid={rid}&retry-after=3  {"operationId":"op","status":"assigning"}
    loop until status is not assigning
        Note over D: wait retry-after, else 2 s + 0..5 s jitter
        D->>DPS: PUBLISH $dps/registrations/GET/iotdps-get-operationstatus/?$rid={rid}&operationId=op
        DPS-->>D: $dps/registrations/res/{status}/?$rid={rid}[&retry-after=N]
    end
    DPS-->>D: 200 {"status":"assigned","registrationState":{...}}
    D->>DPS: DISCONNECT
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| DPS-001 | MUST | Subscribe `$dps/registrations/res/#` at QoS 1 on every DPS connect, before registering. | C `CC:1033`; .NET `ACC:129` |
| DPS-002 | MUST | Register by publishing at QoS 1 to `$dps/registrations/PUT/iotdps-register/?$rid={rid}`. | C `PC:159`; .NET `ACC:131` |
| DPS-003 | MUST | Poll by publishing at QoS 1 to `$dps/registrations/GET/iotdps-get-operationstatus/?$rid={rid}&operationId={operationId}`. | C `PC:193`; .NET `ACC:132` |
| DPS-004 | MUST | `{rid}` is a decimal request id; a response is matched by topic prefix `$dps/registrations/res/`. An SDK MAY use a constant `rid` (C uses `1`). | C `PC:17-19` |
| DPS-005 | MUST | Parse the response topic `$dps/registrations/res/{status}/?$rid={rid}[&retry-after={seconds}]`: `status` is a non-empty decimal HTTP status, `retry-after` (if present) a non-empty decimal. | C `CC:3678-3700`; .NET `ACC:2101-2145` |
| DPS-006 | MUST | Register body: one JSON object with only the members needed: `csr` (string, base64 DER PKCS#10) and/or `payload` (any JSON value, the custom allocation payload). With neither, send `{}` ([DIV-012](divergences.md)). No `registrationId` member (it is in the username and topic). | C `CC:101-118`, `CC:2958-2990`, `CC:3021-3031`; .NET `Provisioning/RegistrationRequestPayload.cs:20-23` |
| DPS-007 | MUST | While `status` is `assigning` (or HTTP 202), poll again after the response's `retry-after`; with none, after 2 s plus 0–5 s random jitter. See [DIV-003](divergences.md). | C `CC:4074`, `PC:588-590`; .NET `ACC:2041-2042` |
| DPS-008 | MUST | Status values: `assigned`, `assigning`, `unassigned`, `failed`, `disabled` (case-sensitive). See [DIV-009](divergences.md). | C `CC:3312-3316`, `CC:4069-4070` |
| DPS-009 | MUST | `assigned` without `registrationState.assignedHub` or `registrationState.deviceId` is unusable: reject it (`Faulted`, and the next `open` registers again instead of using a cached assignment). See [DIV-008](divergences.md). | C `CC:4455-4477`, `CC:4718-4731`; .NET `ACC:852-866` |
| DPS-010 | MUST | `failed`/`disabled`, or an error status (≥ 400) with a JSON error body (`errorCode`, `message`), fails the attempt as `Service` ([ERR-012](errors.md)). `errorCode` 401000 (or a CONNACK identity refusal) means the credential was rejected. | C `CC:2384-2394`, `CC:3237-3330` |
| DPS-011 | MUST | Apply a per-request response timeout (default 30 s); on expiry fail the attempt with `Timeout`. A pre-registration hold (default 60 s), during which a feature client may delay registration, is advisory: on expiry, register anyway and keep the session. | C `H:1417`, `H:1535`, `H:661-671`, `CC:8474-8493` |
| DPS-012 | MUST | Report the assignment ([CONN-042](connection.md)) and then disconnect from DPS before connecting to the hub. | C `CC:4811-4828` |
| DPS-013 | MUST | Default global endpoint `global.azure-devices-provisioning.net`. | C `CC:135`, `CC:668-671` |
| DPS-014 | MUST | Use api-version `2026-11-02-preview` (required for `connectionProfile` and CSR). | C `CC:131-134`; .NET `Provisioning/ProvisioningDefaults.cs` (`ApiVersion`) |

## connectionProfile

```mermaid
flowchart LR
    A["registrationState.connectionProfile"] --> B{value}
    B -- absent / null --> V3[mqttv3]
    B -- '"classic"' --> V3
    B -- '"mqttV5"' --> V5[mqttv5]
    B -- other / over 64 bytes --> U["Faulted: ProfileUnsupported"]
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| DPS-020 | MUST | Read `registrationState.connectionProfile` from the `assigned` response. Absent, `null`, or no `registrationState`: mqttv3. | C `CC:3522-3560`; .NET `ACC:838-840`, `Provisioning/Models/DeviceRegistrationResult.cs:95-101` |
| DPS-021 | MUST | Compare exactly (case-sensitive): `"classic"` → mqttv3, `"mqttV5"` → mqttv5. | C `CC:143-146`, `CC:3478-3489` |
| DPS-022 | MUST | Any other value, a non-string value, or a value longer than 64 bytes: reject the assignment (as DPS-009) with `ProfileUnsupported` ([ERR-008](errors.md)), not retried; never guess a protocol. See [DIV-008](divergences.md). | C `CC:3460-3489`, `CC:4670-4686`; `H:1494` |
| DPS-023 | MUST | Resolve the profile before any hub CONNECT, and apply [CONN-053](connection.md) on re-provisioning. | C `CC:4686-4710` |
| DPS-024 | MUST | With a configured hub (no DPS), take the profile from the options; default mqttv3. | C `H:480-483` |

## CSR and issued certificates

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| DPS-030 | MUST | When certificate issuance is configured, generate (or obtain from the key provider) a PKCS#10 CSR for the device key and send its base64 DER as `csr` in the register body. | C `CC:101-112`; .NET `Provisioning/RegistrationRequestPayload.cs:23` |
| DPS-031 | MUST | Read the issued chain from `registrationState.issuedCertificateChain`: an array of base64 DER (or PEM) certificates, leaf first, at most 6 entries; more fails the assignment with `CapacityExceeded` ([ERR-002](errors.md)). | C `CC:141`, `CC:150`, `CC:3590-3660`, `src/core/cert_util.c:83-108` |
| DPS-032 | MUST | Use the issued leaf and chain with the CSR's private key for the hub connection, and report them to the application ([CONN-042](connection.md)). | C `H:2355-2394` |
| DPS-033 | MUST | Keep the bootstrap credential; fall back to it on a hub identity refusal of the issued certificate ([CONN-054](connection.md)). | C `CC:5529-5545` |

## TPM registration over HTTPS

```mermaid
sequenceDiagram
    participant D as Device
    participant DPS
    D->>DPS: PUT /{idScope}/registrations/{regId}/register?api-version=2026-11-02-preview  (no auth)
    DPS-->>D: 401 {"authenticationKey": "<encrypted nonce>"}
    Note over D: TPM imports key, signs SAS (sr={idScope}%2fregistrations%2f{regId})
    D->>DPS: PUT .../register  Authorization: SharedAccessSignature ...
    DPS-->>D: 202 {"operationId":..,"status":"assigning"}
    D->>DPS: GET /{idScope}/registrations/{regId}/operations/{operationId}?api-version=...
    DPS-->>D: 200 {"status":"assigned","registrationState":{..,"tpm":{"authenticationKey":..}}}
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| DPS-040 | MUST | Register with `PUT https://{endpoint}/{idScope}/registrations/{registrationId}/register?api-version=2026-11-02-preview` and poll with `GET .../registrations/{registrationId}/operations/{operationId}?api-version=...`. | C `TPM:258-266`, `TPM:343-380`; .NET `Provisioning/HttpProvisioner.cs` |
| DPS-041 | MUST | Body: `{"registrationId":"{id}","tpm":{"endorsementKey":"{b64 EK}","storageRootKey":"{b64 SRK}"}[,"csr":"{b64}"][,"payload":{json}]}`. | C `TPM:267-290` |
| DPS-042 | MUST | On 401 with `authenticationKey`, import the key into the TPM and resend with a SAS signed by the TPM ([AUTH-030](authentication.md)); lifetime 3600 s. | C `TPM:562-580`, `inc/azure/iot/az_iot_dps_tpm_client.h:65-66` |
| DPS-043 | MUST | Retry 429 and 5xx after `Retry-After`, or 3 s when absent. | C `TPM:41`, `inc/azure/iot/az_iot_dps_tpm_client.h:69` |
| DPS-044 | MUST | Parse the same `registrationState` members as over MQTT (DPS-020 to DPS-031), plus `tpm.authenticationKey` (the hub key, imported into the TPM). | C `TPM:620-645`, `TPM:730` |
