# Authentication

C: `H` = `c/inc/azure/iot/az_iot_connection_client.h`, `CP` = `c/inc/azure/iot/az_iot_certificate_provider.h`,
`SAS` = `c/inc/azure/iot/az_iot_sas_token.h`. .NET (relative to `dotnet/src/Microsoft.Azure.Iot.Device/Authentication/`):
`SK` = `SymmetricKeyAuthenticationProvider.cs`, `TPMP` = `TpmAuthenticationProvider.cs`.

## Credential sources

```mermaid
flowchart LR
    subgraph Per role: DPS, hub
      X["X.509 from provider<br/>index 0..3"] --> P[SAS primary key] --> S[SAS secondary key] --> U[SAS token from app callback]
    end
    U --> F[identity recovery / Faulted]
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| AUTH-001 | MUST | Support X.509 client-certificate authentication (TLS client auth) for DPS and the hub. | C `CP:41-75`; .NET `X509AuthenticationProvider.cs` |
| AUTH-002 | MUST | Support SAS tokens from a symmetric key, as the MQTT password, for DPS and the hub (mqttv3 and mqttv5). | C `H:225-290`; .NET `SK` |
| AUTH-003 | SHOULD | Try configured sources per role in this order, skipping unset ones: X.509 certificates (by index), SAS primary key, SAS secondary key, application-supplied SAS token. Move to the next source on an identity refusal ([CONN-054](connection.md)). | C `H:225-245` |
| AUTH-004 | MUST | Report which source a `Connected` (or refusal) event is about. | C `H:1170-1173` |
| AUTH-005 | MUST | Fail `open` with `CredentialIncomplete` ([ERR-019](errors.md)) when a role has no usable source (e.g. certificate without key), without network I/O. | C `inc/azure/iot/az_iot_result.h:56-65` |

## X.509 and key custody

The key provider is an interface; implementations may read PEM files, hold keys in memory, or use
PKCS#11, a TPM or a secure element. The SDK never needs the private key bytes.

| Operation | Purpose | C (`CP`) |
| --- | --- | --- |
| `load(role, index)` | Certificate (chain), key or key reference, trusted CA, for `bootstrap` or `operational` role. `NotFound` past the last index. | `load` (`CP:110-138`) |
| `release(material)` | End use of loaded material; wipe in-memory secrets. | `release` (`CP:139-140`) |
| `getCsr(commonName)` | PKCS#10 CSR (base64 DER) over the operational key; same key on repeated calls. | `get_csr` (`CP:142-150`) |
| `storeIssuedCertificate(chain)` | Persist the issued chain (leaf first), all-or-nothing. | `store_issued_certificate` (`CP:151-165`) |
| `sign(digest)` | TLS handshake signature with a non-extractable key. | `sign` (`CP:166-185`) |

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| AUTH-010 | MUST | Define a key-provider interface with the operations above. Optional operations (`getCsr`, `storeIssuedCertificate`, `sign`) MAY be absent; absence of `getCsr` means certificate issuance is not available. | C `CP:104-185` |
| AUTH-011 | MUST | Provide a file/PEM-based provider (certificate, key, optional key password, optional trusted CA). | C `inc/azure/iot/az_iot_certificate_provider_pem.h` |
| AUTH-012 | MUST | Accept a key reference instead of key bytes (PKCS#11 URI `pkcs11:...`, TPM handle, platform key id) and pass it to the TLS stack; fail the connect with `NotSupported` if the TLS stack cannot use it. | C `CP:51-70` |
| AUTH-013 | MUST | Keep two roles: `bootstrap` (authenticates to DPS) and `operational` (issued by DPS or the hub, used for the hub once held). | C `CP:35-39` |
| AUTH-014 | MUST | Refuse an issued chain whose leaf does not certify the operational key (`InvalidArgument`); keep the previous credential. | C `CP:151-165` |
| AUTH-015 | MUST | Issued chain entries arrive as base64 of DER or base64 of PEM; accept both. | C `CP:84-97` |
| AUTH-016 | SHOULD | Offer at most 4 certificates per role. | C `H:1473` |

## SAS tokens

```text
stringToSign = sr + "\n" + se
sig          = base64(HMAC-SHA256(base64decode(key), utf8(stringToSign)))
token        = "SharedAccessSignature sr=" + sr + "&sig=" + pctenc(sig) + "&se=" + se [ + "&skn=" + skn ]
```

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| AUTH-020 | MUST | Build tokens exactly as above. `se` is decimal Unix seconds. `sig` is percent-encoded with uppercase hex (`+`→`%2B`, `/`→`%2F`, `=`→`%3D`). | C `SAS:17-120`, `c/tests/unit/sas_token_test.c:31-49`; .NET `SK:250-285` |
| AUTH-021 | MUST | Hub `sr` = `{hubHost}%2Fdevices%2F{pctenc(deviceId)}` (uppercase `%2F`), no `skn`, for both mqttv3 and mqttv5. | C `H:251-268`; .NET `SK:226` |
| AUTH-022 | MUST | DPS `sr` = `{idScope}%2fregistrations%2f{pctenc(registrationId)}` (lowercase `%2f`), `skn=registration`. See [DIV-005](divergences.md). | C `H:251-268`, `c/src/core/dps_tpm_client.c:44` |
| AUTH-023 | MUST | Enrollment-group key: device key = HMAC-SHA256(base64decode(groupKey), utf8(registrationId)); for a direct hub connection, of the device id. | C `H:340-343`, `SAS` `az_iot_sas_derive_device_key` |
| AUTH-024 | SHOULD | Default token lifetime 3600 s for DPS and hub. See [DIV-005](divergences.md). | C `H:1420-1421` |
| AUTH-025 | MUST | Renew the hub token at `renewalPercent` (default 80, max 99) of its lifetime. mqttv3 renews by a planned reconnect flagged as a credential renewal, not a failure. See [DIV-006](divergences.md). | C `H:350-362`, `H:1162-1168`, `H:1423-1425` |
| AUTH-026 | MUST | Accept an application-supplied token through a callback that may answer asynchronously; a connect attempt waits for it at most the connect timeout ([CONN-019](connection.md)). | C `H:270-290` |

## TPM

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| AUTH-030 | MUST | Through a TPM interface: read the endorsement key and storage root key, import the DPS-encrypted key (`authenticationKey`), and compute HMAC-SHA256 with the imported key. The key never leaves the TPM. | C `inc/azure/iot/az_iot_dps_tpm_client.h`; .NET `ITpmProvider.cs`, `TPMP` |
| AUTH-031 | MUST | TPM registration runs over HTTPS ([DPS-040](provisioning.md)); the hub connection then uses SAS tokens signed by the TPM with the hub key from the assignment. | C `src/core/dps_tpm_client.c:562-580`; .NET `TPMP:203` |
