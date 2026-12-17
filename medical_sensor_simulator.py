import argparse
import json
import os
import random
import time
from datetime import datetime, timezone

from azure.iot.device import IoTHubDeviceClient, Message
from dotenv import load_dotenv

load_dotenv()

# The first four IDs match the dashboard's existing dbo.Devices seed.
# Register any additional selected devices in both IoT Hub and dbo.Devices.
# Environment variable names are unchanged from the previous simulator.
DEVICES = [
    (f"DEV-HEART-{number:03d}", f"DEVICE_{number:02d}_CONNECTION_STRING")
    for number in range(1, 11)
]

SEND_INTERVAL = 10


def create_reading(device_id):
    """Generate synthetic readings matching dbo.PatientReadings field names."""
    systolic = random.randint(85, 155)
    diastolic = random.randint(55, min(95, systolic - 20))

    return {
        "DeviceId": device_id,
        "RecordedAtUtc": datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z"),
        "HeartRate": random.randint(55, 125),
        "SystolicBp": systolic,
        "DiastolicBp": diastolic,
        "SpO2": random.randint(88, 100),  # Integer to match SQL TINYINT.
        "TemperatureC": round(random.uniform(35.8, 39.5), 1),
        "RespiratoryRate": random.randint(10, 28),
        # Synthetic demonstration labels, not interpreted ECG waveforms.
        "EcgStatus": random.choices(
            ["Normal", "Abnormal"], weights=[90, 10], k=1
        )[0],
    }


def parse_args():
    parser = argparse.ArgumentParser(description="Simulate patient monitoring devices.")
    parser.add_argument(
        "device_count",
        nargs="?",
        type=int,
        choices=range(1, 11),
        default=4,
        help="Number of devices to start (1-10; default: 4).",
    )
    return parser.parse_args()


def validate_connection_strings(selected_devices):
    """Prevent connecting with a stale device ID from the previous simulator."""
    missing = [
        env_var for _, env_var in selected_devices
        if not os.getenv(env_var, "").strip()
    ]
    if missing:
        raise SystemExit("Missing connection strings in .env: " + ", ".join(missing))

    for device_id, env_var in selected_devices:
        # Split at the first '=' because shared access keys can end in '='.
        fields = dict(
            (part.split("=", 1)[0].strip().lower(), part.split("=", 1)[1].strip())
            for part in os.environ[env_var].split(";")
            if "=" in part
        )
        if fields.get("deviceid") != device_id:
            raise SystemExit(
                f"{env_var} must contain the IoT Hub device connection string "
                f"for {device_id}."
            )


def main():
    args = parse_args()
    selected_devices = DEVICES[:args.device_count]
    validate_connection_strings(selected_devices)

    clients = []
    try:
        print(f"Starting {args.device_count} device(s).", flush=True)

        for device_id, env_var in selected_devices:
            client = IoTHubDeviceClient.create_from_connection_string(os.environ[env_var])
            clients.append((device_id, client))
            client.connect()
            print(f"Connected {device_id}.", flush=True)

        while True:
            start = time.monotonic()
            for device_id, client in clients:
                reading = create_reading(device_id)
                payload = json.dumps(reading)
                message = Message(payload)
                message.content_type = "application/json"
                message.content_encoding = "utf-8"

                try:
                    client.send_message(message)
                    print(payload, flush=True)
                except Exception as error:
                    print(f"{device_id}: send failed ({type(error).__name__})", flush=True)

            time.sleep(max(0, SEND_INTERVAL - (time.monotonic() - start)))

    except KeyboardInterrupt:
        print("Stopping simulator.")
    finally:
        for device_id, client in clients:
            try:
                client.shutdown()
            except Exception as error:
                print(f"{device_id}: shutdown failed ({type(error).__name__})")


if __name__ == "__main__":
    main()
