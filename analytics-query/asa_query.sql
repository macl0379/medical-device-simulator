-- Azure Stream Analytics: Medical Device Simulator (SQL schema aligned).
--
-- Input alias: devices (IoT Hub)
-- Output alias: readings (Azure SQL Database, dbo.PatientReadings)
-- Output alias: historical-archive (Blob Storage, line-separated JSON)
--
-- Simulator sends flat SQL-aligned properties:
-- DeviceId, RecordedAtUtc, HeartRate, SystolicBp, DiastolicBp, SpO2,
-- TemperatureC, RespiratoryRate and EcgStatus.
--
-- The first four device IDs match the dashboard seed:
-- DEV-HEART-001, DEV-HEART-002, DEV-HEART-003, DEV-HEART-004.
-- If running more than four devices, register DEV-HEART-005 through
-- the selected device count in both IoT Hub and dbo.Devices.
--
-- Thresholds are for the synthetic demonstration, not clinical alarms.
-- https://medlineplus.gov/ency/article/002341.htm
-- https://medlineplus.gov/lab-tests/pulse-oximetry/

WITH TypedReadings AS (
    SELECT
        TRY_CAST(DeviceId AS nvarchar(max)) AS DeviceId,
        TRY_CAST(RecordedAtUtc AS datetime) AS RecordedAtUtc,
        TRY_CAST(HeartRate AS bigint) AS HeartRate,
        TRY_CAST(SystolicBp AS bigint) AS SystolicBp,
        TRY_CAST(DiastolicBp AS bigint) AS DiastolicBp,
        TRY_CAST(SpO2 AS bigint) AS RawSpO2,
        TRY_CAST(TemperatureC AS float) AS TemperatureC,
        TRY_CAST(RespiratoryRate AS bigint) AS RespiratoryRate,
        CASE
            WHEN EcgStatus IS NULL THEN 'Missing'
            WHEN EcgStatus IN ('Normal', 'Abnormal') THEN EcgStatus
            ELSE 'Invalid'
        END AS EcgStatus,
        System.Timestamp() AS ReceivedAtUtc
    FROM [devices]
),
AlertDetails AS (
    SELECT
        *,
        CONCAT_WS('; ',
            CASE
                WHEN HeartRate IS NULL THEN 'HeartRate: Missing'
                WHEN HeartRate < 60 THEN 'HeartRate: Low'
                WHEN HeartRate > 100 THEN 'HeartRate: High'
                ELSE NULL
            END,
            CASE
                WHEN SystolicBp IS NULL THEN 'SystolicBp: Missing'
                WHEN SystolicBp < 90 THEN 'SystolicBp: Low'
                WHEN SystolicBp > 120 THEN 'SystolicBp: High'
                ELSE NULL
            END,
            CASE
                WHEN DiastolicBp IS NULL THEN 'DiastolicBp: Missing'
                WHEN DiastolicBp < 60 THEN 'DiastolicBp: Low'
                WHEN DiastolicBp > 80 THEN 'DiastolicBp: High'
                ELSE NULL
            END,
            CASE
                WHEN RawSpO2 IS NULL THEN 'SpO2: Missing'
                WHEN RawSpO2 < 0 OR RawSpO2 > 100 THEN 'SpO2: Invalid'
                WHEN RawSpO2 < 95 THEN 'SpO2: Low'
                ELSE NULL
            END,
            CASE
                WHEN TemperatureC IS NULL THEN 'TemperatureC: Missing'
                WHEN TemperatureC < 36.5 THEN 'TemperatureC: Low'
                WHEN TemperatureC > 37.3 THEN 'TemperatureC: High'
                ELSE NULL
            END,
            CASE
                WHEN RespiratoryRate IS NULL THEN 'RespiratoryRate: Missing'
                WHEN RespiratoryRate < 12 THEN 'RespiratoryRate: Low'
                WHEN RespiratoryRate > 18 THEN 'RespiratoryRate: High'
                ELSE NULL
            END,
            CASE
                WHEN EcgStatus <> 'Normal' THEN CONCAT('ECG: ', EcgStatus)
                ELSE NULL
            END
        ) AS AlertDetails
    FROM TypedReadings
),
MappedReadings AS (
    SELECT
        DeviceId,
        RecordedAtUtc,
        HeartRate,
        SystolicBp,
        DiastolicBp,
        CASE
            WHEN RawSpO2 BETWEEN 0 AND 100 THEN RawSpO2
            ELSE NULL
        END AS SpO2,
        TemperatureC,
        RespiratoryRate,
        EcgStatus,
        ReceivedAtUtc,
        CASE
            WHEN AlertDetails = '' THEN 'Normal'
            ELSE AlertDetails
        END AS AlertStatus
    FROM AlertDetails
)

-- SQL generates ReadingId automatically. ReceivedAtUtc represents
-- the IoT Hub arrival time because TIMESTAMP BY is not used.
-- AlertStatus must exist in dbo.PatientReadings before starting the job.
SELECT
    DeviceId,
    RecordedAtUtc,
    HeartRate,
    SystolicBp,
    DiastolicBp,
    SpO2,
    TemperatureC,
    RespiratoryRate,
    EcgStatus,
    ReceivedAtUtc,
    AlertStatus
INTO [readings]
FROM MappedReadings
WHERE DeviceId IS NOT NULL
    AND LEN(DeviceId) BETWEEN 1 AND 100
    AND RecordedAtUtc IS NOT NULL;

-- Archive the mapped reading with the same field names and single alert.
-- ECG is now a synthetic text status; no waveform is transmitted.
-- Missing or invalid timestamps/IDs are not written to SQL, but this
-- projection still sends the mapped event to Blob Storage.
SELECT *
INTO [historical-archive]
FROM MappedReadings;

-- If the AlertStatus column does not yet exist in SQL, execute separately:
-- ALTER TABLE dbo.PatientReadings ADD AlertStatus NVARCHAR(500) NULL;
--
-- The SQL table must already contain matching rows in dbo.Devices.
-- The job does not have a SQL reference input, so it cannot independently
-- verify whether an otherwise valid DeviceId exists in dbo.Devices.
-- Use compatibility level 1.2 and test against the live SQL output schema.
