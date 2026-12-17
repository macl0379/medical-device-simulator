import argparse
import json
import math
import os
import random
import time
from datetime import datetime, timezone

from azure.iot.device import IoTHubDeviceClient, Message
from dotenv import load_dotenv

load_dotenv()

# Register these matching device IDs in Azure IoT Hub.
# Each device has its own connection string in .env.
DEVICES = [
    (f"device-{number:02d}", f"DEVICE_{number:02d}_CONNECTION_STRING")
    for number in range(1, 11)
]

SEND_INTERVAL = 10
ECG_SAMPLE_RATE = 250  # Hz
ECG_DURATION = 2  # seconds


def create_ecg(heart_rate):
    """Generate a synthetic ECG waveform in millivolts for demonstration."""
    beat_interval = 60 / heart_rate
    samples = []

    # Approximate the P, Q, R, S and T waves using Gaussian pulses.
    waves = [
        (0.15, 0.035, 0.12),
        (0.36, 0.012, -0.15),
        (0.40, 0.012, 1.00),
        (0.44, 0.014, -0.25),
        (0.68, 0.065, 0.30),
    ]

    for index in range(ECG_SAMPLE_RATE * ECG_DURATION):
        phase = ((index / ECG_SAMPLE_RATE) % beat_interval) / beat_interval
        voltage = sum(
            amplitude * math.exp(-0.5 * ((phase - center) / width) ** 2)
            for center, width, amplitude in waves
        )
        voltage += random.uniform(-0.015, 0.015)
        samples.append(round(voltage, 3))

    return {
        "sampleRateHz": ECG_SAMPLE_RATE,
        "unit": "mV",
        "samples": samples,
    }


def create_reading(device_id):
    """Generate synthetic vital signs; not readings from a medical device."""
    heart_rate = random.randint(55, 125)
    systolic = random.randint(95, 155)
    diastolic = random.randint(55, min(95, systolic - 20))

    return {
        "deviceId": device_id,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "heartRate": heart_rate,  # bpm
        "bloodPressure": {
            "systolic": systolic,  # mmHg
            "diastolic": diastolic,  # mmHg
        },
        "spo2": round(random.uniform(88, 100), 1),  # %
        "temperature": round(random.uniform(35.8, 39.5), 1),  # Celsius
        "respiratoryRate": random.randint(10, 28),  # breaths/min
        "ecg": create_ecg(heart_rate),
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


def main():
    args = parse_args()
    selected_devices = DEVICES[:args.device_count]

    # Validate all selected devices before opening any connections.
    missing = [
        env_var for _, env_var in selected_devices
        if not os.getenv(env_var, "").strip()
    ]
    if missing:
        raise SystemExit("Missing connection strings in .env: " + ", ".join(missing))

    clients = []
    try:
        print(f"Starting {args.device_count} device(s).", flush=True)

        for device_id, env_var in selected_devices:
            client = IoTHubDeviceClient.create_from_connection_string(os.environ[env_var])
            clients.append((device_id, client))
            client.connect()
            print(f"Connected {device_id}.", flush=True)

        # Send one set of vital signs per selected device every ten seconds.
        while True:
            start = time.monotonic()
            for device_id, client in clients:
                reading = create_reading(device_id)
                message = Message(json.dumps(reading))
                message.content_type = "application/json"
                message.content_encoding = "utf-8"

                try:
                    client.send_message(message)
                    # Keep terminal output readable while transmitting the full waveform.
                    summary = {
                        **reading,
                        "ecg": {
                            "sampleRateHz": ECG_SAMPLE_RATE,
                            "sampleCount": len(reading["ecg"]["samples"]),
                        },
                    }
                    print(json.dumps(summary), flush=True)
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
