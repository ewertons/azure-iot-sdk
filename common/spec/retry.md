# Retry

C sources: `RP` = `c/src/core/retry_policy.c`, `RH` = `c/inc/azure/iot/az_iot_retry_policy.h`,
`CC` = `c/src/core/connection_client.c`, `H` = `c/inc/azure/iot/az_iot_connection_client.h`.
.NET: `EB` = `dotnet/src/Microsoft.Azure.Iot.Device/Retry/ExponentialBackoffRetryPolicy.cs`.

## Policy

| Parameter | Unit | Meaning |
| --- | --- | --- |
| `initialDelay` | ms | Delay before the first retry. 0 disables retrying. |
| `maxDelay` | ms | Cap on the doubling. 0 or equal to `initialDelay` = fixed interval. |
| `maxAttempts` | count | Retries before giving up. 0 = unlimited. |
| `jitterPercent` | 0..100 | Random spread applied to each delay; values above 100 are clamped to 100. |
| `jitterMode` | enum | `symmetric` (delay ± spread, default) or `additive` (delay + [0, spread]). |

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| RETRY-001 | MUST | Expose a retry policy with the parameters above, per ladder ([RETRY-010](#ladders)). | C `RH:36-56` |
| RETRY-002 | MUST | Compute the delay before attempt `n` (1-based; 0 is treated as 1) as: `base = min(initialDelay × 2^min(n-1, 30), maxDelay ?: initialDelay)`; `spread = floor(base × jitterPercent / 100)`; `symmetric`: `base - spread + r mod (2 × spread + 1)`; `additive`: `base + r mod (spread + 1)`; `r` a uniform random integer. | C `RP:27-113` |
| RETRY-003 | MUST | Floor the computed delay at 1 ms. Do not re-cap it after jitter (it MAY exceed `maxDelay` by the spread). Saturate instead of overflowing. | C `RP:27-113` |
| RETRY-004 | MUST | Refuse attempt `n` when `maxAttempts > 0` and `n > maxAttempts`; the scope then goes to `Faulted` with the last failure as its cause, except as in [RETRY-016](#give-up). | C `RP:120-139`, `CC:1967-1990` |
| RETRY-005 | MUST | A policy with `initialDelay = 0` retries nothing: every failure is terminal. The immediate fallback to the next credential source ([CONN-054](connection.md)) is not a retry and still happens. | C `RH:39-44`, `tests/unit/connection_sas_test.c:969-983` |
| RETRY-006 | SHOULD | Use a non-cryptographic PRNG seeded per client so that devices do not retry in lockstep. | C `RP:18-25` |

See [DIV-007](divergences.md) for the .NET formula.

## Defaults

| ID | Ladder | `initialDelay` | `maxDelay` | `maxAttempts` | `jitterPercent` | Source |
| --- | --- | --- | --- | --- | --- | --- |
| RETRY-020 | Reconnection (DPS and hub, transient failures) | 1000 | 60000 | 0 | 20 | C `RP:321-330` |
| RETRY-021 | Identity recovery (hub identity refusals) | 300000 | 3600000 | 0 | 25 | C `RP:332-341`, `H:1514-1520` |
| RETRY-022 | Identity recovery right after a DPS assignment | 5000 | 15000 | 4 | 20 | C `RP:343-353`, `H:1501-1510` |

`jitterMode` defaults to `symmetric` in each. Identity recovery also has `maxDuration` (s, 0 = unlimited)
after which it gives up ([RETRY-013](#give-up)).

## Ladders

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| RETRY-010 | MUST | Keep separate attempt counters for: DPS reconnection, hub reconnection, identity recovery, and identity recovery after assignment. The scope of the next attempt selects the reconnection ladder. | C `CC:1954-1967`, `H:516-518`, `H:820-830` |
| RETRY-011 | MUST | Reset the hub reconnection counter on a successful hub CONNACK. Reset the DPS reconnection counter when an assignment is adopted (not at DPS `Connected`, so failed registrations count) and when a hub failure hands over to provisioning. Reset both on `open` and `close`. Reset the identity-recovery counter only on hub `Connected`, `open` and `close` (it survives re-provisioning). | C `H:820-830`, `CC:5512-5517`, `CC:4774-4785`, `CC:1942-1946`, `CC:8008-8013` |
| RETRY-012 | MUST | Disabling the reconnection policy also disables identity recovery and the re-provision counter ([CONN-050](connection.md)). | C `H:510-525` |

## Retriable failures

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| RETRY-030 | MUST | Retry under the reconnection ladder: `NotConnected`, `Timeout`, `Transport`, `Mqtt`, `Busy`, `Internal`, `Service` ([errors.md](errors.md)). | C `CC:494-541` |
| RETRY-031 | MUST | Route a hub `IdentityRejected` to identity recovery ([CONN-051](connection.md)), never to the reconnection ladder. A DPS `IdentityRejected` (after credential fallback) retries on the DPS reconnection ladder; identity recovery does not apply to DPS. | C `CC:646-665`, `CC:1911-1915`, `tests/unit/connection_identity_recovery_test.c:698-711` |
| RETRY-032 | MUST NOT | Retry any other category (`InvalidArgument`, `CapacityExceeded`, `InvalidState`, `CredentialIncomplete`, `ProfileUnsupported`, `ProfileMismatch`, `SubscriptionRefused`, `PublishRefused`, `NotSupported`, `NotFound`, `Protocol`): go to `Faulted`. See [DIV-008](divergences.md). | C `CC:494-541` |
| RETRY-033 | MUST | Treat a service-provided `retry-after` (DPS) as a floor: delay = max(policy delay, retry-after). | C `CC:2440-2446`, `CC:4620-4643` |

## Give-up

| ID | Level | Requirement | Source |
| --- | --- | --- | --- |
| RETRY-013 | MUST | Except for [RETRY-016](#give-up) and credential fallback ([CONN-054](connection.md)), give up (go to `Faulted`) when the policy is disabled, `maxAttempts` is spent, or the next identity-recovery attempt would start after `maxDuration`. | C `CC:1967-1990`, `CC:2086-2104` |
| RETRY-014 | MUST | When going to `Faulted`, also fault the other scope if it is in `RetryPending`. | C `CC:1855-1869` |
| RETRY-015 | MUST | Per-operation retries (twin, method response, publish) are not governed by these ladders; feature specs define them. | C `src/mqttv3/twin_client.c`, `src/mqttv5/twin_client.c` |
| RETRY-016 | MUST | After a DPS assignment and until hub `Connected`, retry hub identity refusals first on the after-assignment ladder ([RETRY-022](#defaults)), once per episode (a new DPS registration does not restore it). When its `maxAttempts` is spent, continue on the identity-recovery ladder ([RETRY-021](#defaults)) with its own counter instead of going to `Faulted`. | C `H:837-840`, `H:863-866` |
