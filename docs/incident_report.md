# Fleet incident report (synthetic data)

Incidents: 30 | retry-storm waste: 6,058 API calls (~$2.42 at an assumed $0.40 per 1k calls)

## Detection quality vs injected ground truth

| Kind | Injected | Detected | Precision | Recall | Median delay (min) |
|---|---:|---:|---:|---:|---:|
| battery_drain | 6 | 6 | 1.00 | 1.00 | 105 |
| stuck_sensor | 6 | 6 | 1.00 | 1.00 | 0 |
| retry_storm | 6 | 6 | 1.00 | 1.00 | 0 |
| offline | 6 | 6 | 1.00 | 1.00 | 0 |
| temp_spike | 6 | 6 | 1.00 | 1.00 | 0 |
| all | 30 | 30 | 1.00 | 1.00 | 0 |

## Triage notes

### [CRITICAL] dev-018:retry_storm:20250305T1030

dev-018 retry storm from 2025-03-05 10:30 to 2025-03-05 14:15 (240 min). api_calls averaged 100.5 vs an expected 12.469 (peak robust z 108.6). 1,408 excess API calls, about $0.56 at the assumed unit price.

**Likely cause:** API calls not explained by access-event volume; typical of a firmware retry loop or an expired credential being retried without backoff.

**Actions:**
- Check device logs for repeated auth or upload failures
- Confirm exponential backoff and a retry cap in firmware
- Rate-limit the device at the gateway until fixed

_Explainer: template_

### [HIGH] dev-000:temp_spike:20250310T1300

dev-000 temp spike from 2025-03-10 13:00 to 2025-03-10 14:45 (120 min). temp_c averaged 37.067 vs an expected 23.027 (peak robust z 62.7).

**Likely cause:** Short, sharp temperature rise far outside the daily cycle; possible direct sun, nearby heat source, or electronics overheating.

**Actions:**
- Check enclosure placement and recent installs nearby
- Watch for repeat spikes

_Explainer: template_

### [HIGH] dev-002:retry_storm:20250310T2345

dev-002 retry storm from 2025-03-10 23:45 to 2025-03-11 03:30 (240 min). api_calls averaged 45.562 vs an expected 6.048 (peak robust z 46.3). 632 excess API calls, about $0.25 at the assumed unit price.

**Likely cause:** API calls not explained by access-event volume; typical of a firmware retry loop or an expired credential being retried without backoff.

**Actions:**
- Check device logs for repeated auth or upload failures
- Confirm exponential backoff and a retry cap in firmware
- Rate-limit the device at the gateway until fixed

_Explainer: template_

### [HIGH] dev-004:temp_spike:20250311T1215

dev-004 temp spike from 2025-03-11 12:15 to 2025-03-11 14:00 (120 min). temp_c averaged 41.594 vs an expected 27.469 (peak robust z 64.0).

**Likely cause:** Short, sharp temperature rise far outside the daily cycle; possible direct sun, nearby heat source, or electronics overheating.

**Actions:**
- Check enclosure placement and recent installs nearby
- Watch for repeat spikes

_Explainer: template_

### [HIGH] dev-005:retry_storm:20250313T0745

dev-005 retry storm from 2025-03-13 07:45 to 2025-03-13 11:30 (240 min). api_calls averaged 75.312 vs an expected 9.659 (peak robust z 78.3). 1,050 excess API calls, about $0.42 at the assumed unit price.

**Likely cause:** API calls not explained by access-event volume; typical of a firmware retry loop or an expired credential being retried without backoff.

**Actions:**
- Check device logs for repeated auth or upload failures
- Confirm exponential backoff and a retry cap in firmware
- Rate-limit the device at the gateway until fixed

_Explainer: template_

### [HIGH] dev-010:temp_spike:20250313T1230

dev-010 temp spike from 2025-03-13 12:30 to 2025-03-13 14:15 (120 min). temp_c averaged 39.61 vs an expected 25.396 (peak robust z 58.4).

**Likely cause:** Short, sharp temperature rise far outside the daily cycle; possible direct sun, nearby heat source, or electronics overheating.

**Actions:**
- Check enclosure placement and recent installs nearby
- Watch for repeat spikes

_Explainer: template_

### [HIGH] dev-012:temp_spike:20250305T2115

dev-012 temp spike from 2025-03-05 21:15 to 2025-03-05 23:00 (120 min). temp_c averaged 34.608 vs an expected 20.568 (peak robust z 58.6).

**Likely cause:** Short, sharp temperature rise far outside the daily cycle; possible direct sun, nearby heat source, or electronics overheating.

**Actions:**
- Check enclosure placement and recent installs nearby
- Watch for repeat spikes

_Explainer: template_

### [HIGH] dev-020:retry_storm:20250314T1515

dev-020 retry storm from 2025-03-14 15:15 to 2025-03-14 19:00 (240 min). api_calls averaged 73.375 vs an expected 9.503 (peak robust z 103.8). 1,022 excess API calls, about $0.41 at the assumed unit price.

**Likely cause:** API calls not explained by access-event volume; typical of a firmware retry loop or an expired credential being retried without backoff.

**Actions:**
- Check device logs for repeated auth or upload failures
- Confirm exponential backoff and a retry cap in firmware
- Rate-limit the device at the gateway until fixed

_Explainer: template_

### [HIGH] dev-022:temp_spike:20250313T1930

dev-022 temp spike from 2025-03-13 19:30 to 2025-03-13 21:15 (120 min). temp_c averaged 37.927 vs an expected 23.841 (peak robust z 61.8).

**Likely cause:** Short, sharp temperature rise far outside the daily cycle; possible direct sun, nearby heat source, or electronics overheating.

**Actions:**
- Check enclosure placement and recent installs nearby
- Watch for repeat spikes

_Explainer: template_

### [HIGH] dev-024:retry_storm:20250311T1930

dev-024 retry storm from 2025-03-11 19:30 to 2025-03-11 23:15 (240 min). api_calls averaged 57.25 vs an expected 5.635 (peak robust z 66.9). 826 excess API calls, about $0.33 at the assumed unit price.

**Likely cause:** API calls not explained by access-event volume; typical of a firmware retry loop or an expired credential being retried without backoff.

**Actions:**
- Check device logs for repeated auth or upload failures
- Confirm exponential backoff and a retry cap in firmware
- Rate-limit the device at the gateway until fixed

_Explainer: template_

### [HIGH] dev-025:temp_spike:20250310T2015

dev-025 temp spike from 2025-03-10 20:15 to 2025-03-10 22:00 (120 min). temp_c averaged 36.856 vs an expected 22.806 (peak robust z 64.3).

**Likely cause:** Short, sharp temperature rise far outside the daily cycle; possible direct sun, nearby heat source, or electronics overheating.

**Actions:**
- Check enclosure placement and recent installs nearby
- Watch for repeat spikes

_Explainer: template_

### [HIGH] dev-026:retry_storm:20250312T0715

dev-026 retry storm from 2025-03-12 07:15 to 2025-03-12 11:00 (240 min). api_calls averaged 79.438 vs an expected 9.507 (peak robust z 70.6). 1,119 excess API calls, about $0.45 at the assumed unit price.

**Likely cause:** API calls not explained by access-event volume; typical of a firmware retry loop or an expired credential being retried without backoff.

**Actions:**
- Check device logs for repeated auth or upload failures
- Confirm exponential backoff and a retry cap in firmware
- Rate-limit the device at the gateway until fixed

_Explainer: template_

### [MEDIUM] dev-003:battery_drain:20250306T2200

dev-003 battery drain from 2025-03-06 22:00 to 2025-03-08 08:00 (2055 min). battery_v averaged 2.691 vs an expected 3.077 (peak robust z 38.9).

**Likely cause:** Battery voltage fell well below its usual level; likely a failing cell, a radio stuck in high-power mode, or cold exposure.

**Actions:**
- Schedule a battery swap before the device browns out
- Compare radio wake counts against fleet peers

_Explainer: template_

### [MEDIUM] dev-006:battery_drain:20250310T0915

dev-006 battery drain from 2025-03-10 09:15 to 2025-03-11 19:00 (2040 min). battery_v averaged 2.755 vs an expected 3.15 (peak robust z 35.0).

**Likely cause:** Battery voltage fell well below its usual level; likely a failing cell, a radio stuck in high-power mode, or cold exposure.

**Actions:**
- Schedule a battery swap before the device browns out
- Compare radio wake counts against fleet peers

_Explainer: template_

### [MEDIUM] dev-009:battery_drain:20250314T1715

dev-009 battery drain from 2025-03-14 17:15 to 2025-03-16 03:15 (2055 min). battery_v averaged 2.714 vs an expected 3.118 (peak robust z 38.0).

**Likely cause:** Battery voltage fell well below its usual level; likely a failing cell, a radio stuck in high-power mode, or cold exposure.

**Actions:**
- Schedule a battery swap before the device browns out
- Compare radio wake counts against fleet peers

_Explainer: template_

### [MEDIUM] dev-011:battery_drain:20250310T0745

dev-011 battery drain from 2025-03-10 07:45 to 2025-03-11 17:45 (2055 min). battery_v averaged 2.675 vs an expected 3.068 (peak robust z 33.1).

**Likely cause:** Battery voltage fell well below its usual level; likely a failing cell, a radio stuck in high-power mode, or cold exposure.

**Actions:**
- Schedule a battery swap before the device browns out
- Compare radio wake counts against fleet peers

_Explainer: template_

### [MEDIUM] dev-014:offline:20250311T1515

dev-014 offline from 2025-03-11 15:15 to 2025-03-11 18:00 (180 min). Missed 12 scheduled reports.

**Likely cause:** Device stopped reporting and later resumed; points to power loss, a reboot loop or a connectivity gap.

**Actions:**
- Correlate with site power and carrier status for the window
- Check reboot counters after reconnect

_Explainer: template_

### [MEDIUM] dev-015:offline:20250310T2230

dev-015 offline from 2025-03-10 22:30 to 2025-03-11 01:15 (180 min). Missed 12 scheduled reports.

**Likely cause:** Device stopped reporting and later resumed; points to power loss, a reboot loop or a connectivity gap.

**Actions:**
- Correlate with site power and carrier status for the window
- Check reboot counters after reconnect

_Explainer: template_

### [MEDIUM] dev-016:battery_drain:20250310T1545

dev-016 battery drain from 2025-03-10 15:45 to 2025-03-12 01:45 (2055 min). battery_v averaged 2.771 vs an expected 3.164 (peak robust z 39.4).

**Likely cause:** Battery voltage fell well below its usual level; likely a failing cell, a radio stuck in high-power mode, or cold exposure.

**Actions:**
- Schedule a battery swap before the device browns out
- Compare radio wake counts against fleet peers

_Explainer: template_

### [MEDIUM] dev-017:battery_drain:20250307T0745

dev-017 battery drain from 2025-03-07 07:45 to 2025-03-08 17:45 (2055 min). battery_v averaged 2.655 vs an expected 3.041 (peak robust z 39.0).

**Likely cause:** Battery voltage fell well below its usual level; likely a failing cell, a radio stuck in high-power mode, or cold exposure.

**Actions:**
- Schedule a battery swap before the device browns out
- Compare radio wake counts against fleet peers

_Explainer: template_

### [MEDIUM] dev-019:offline:20250309T0145

dev-019 offline from 2025-03-09 01:45 to 2025-03-09 04:30 (180 min). Missed 12 scheduled reports.

**Likely cause:** Device stopped reporting and later resumed; points to power loss, a reboot loop or a connectivity gap.

**Actions:**
- Correlate with site power and carrier status for the window
- Check reboot counters after reconnect

_Explainer: template_

### [MEDIUM] dev-023:offline:20250310T0730

dev-023 offline from 2025-03-10 07:30 to 2025-03-10 10:15 (180 min). Missed 12 scheduled reports.

**Likely cause:** Device stopped reporting and later resumed; points to power loss, a reboot loop or a connectivity gap.

**Actions:**
- Correlate with site power and carrier status for the window
- Check reboot counters after reconnect

_Explainer: template_

### [MEDIUM] dev-028:offline:20250314T2000

dev-028 offline from 2025-03-14 20:00 to 2025-03-14 22:45 (180 min). Missed 12 scheduled reports.

**Likely cause:** Device stopped reporting and later resumed; points to power loss, a reboot loop or a connectivity gap.

**Actions:**
- Correlate with site power and carrier status for the window
- Check reboot counters after reconnect

_Explainer: template_

### [MEDIUM] dev-029:offline:20250314T1115

dev-029 offline from 2025-03-14 11:15 to 2025-03-14 14:00 (180 min). Missed 12 scheduled reports.

**Likely cause:** Device stopped reporting and later resumed; points to power loss, a reboot loop or a connectivity gap.

**Actions:**
- Correlate with site power and carrier status for the window
- Check reboot counters after reconnect

_Explainer: template_

### [LOW] dev-001:stuck_sensor:20250308T1030

dev-001 stuck sensor from 2025-03-08 10:30 to 2025-03-08 18:15 (480 min). Value frozen at 19.95 C.

**Likely cause:** Temperature reported the exact same value for hours; real sensors always jitter, so the sensor or its driver has frozen.

**Actions:**
- Power-cycle the sensor remotely
- Flag readings in the window as invalid downstream

_Explainer: template_

### [LOW] dev-007:stuck_sensor:20250307T1245

dev-007 stuck sensor from 2025-03-07 12:45 to 2025-03-07 20:30 (480 min). Value frozen at 23.9 C.

**Likely cause:** Temperature reported the exact same value for hours; real sensors always jitter, so the sensor or its driver has frozen.

**Actions:**
- Power-cycle the sensor remotely
- Flag readings in the window as invalid downstream

_Explainer: template_

### [LOW] dev-008:stuck_sensor:20250305T0900

dev-008 stuck sensor from 2025-03-05 09:00 to 2025-03-05 16:45 (480 min). Value frozen at 21.91 C.

**Likely cause:** Temperature reported the exact same value for hours; real sensors always jitter, so the sensor or its driver has frozen.

**Actions:**
- Power-cycle the sensor remotely
- Flag readings in the window as invalid downstream

_Explainer: template_

### [LOW] dev-013:stuck_sensor:20250310T2230

dev-013 stuck sensor from 2025-03-10 22:30 to 2025-03-11 06:15 (480 min). Value frozen at 17.84 C.

**Likely cause:** Temperature reported the exact same value for hours; real sensors always jitter, so the sensor or its driver has frozen.

**Actions:**
- Power-cycle the sensor remotely
- Flag readings in the window as invalid downstream

_Explainer: template_

### [LOW] dev-021:stuck_sensor:20250312T2100

dev-021 stuck sensor from 2025-03-12 21:00 to 2025-03-13 04:45 (480 min). Value frozen at 20.89 C.

**Likely cause:** Temperature reported the exact same value for hours; real sensors always jitter, so the sensor or its driver has frozen.

**Actions:**
- Power-cycle the sensor remotely
- Flag readings in the window as invalid downstream

_Explainer: template_

### [LOW] dev-027:stuck_sensor:20250306T1315

dev-027 stuck sensor from 2025-03-06 13:15 to 2025-03-06 21:00 (480 min). Value frozen at 22.1 C.

**Likely cause:** Temperature reported the exact same value for hours; real sensors always jitter, so the sensor or its driver has frozen.

**Actions:**
- Power-cycle the sensor remotely
- Flag readings in the window as invalid downstream

_Explainer: template_
