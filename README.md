# Medical Device Simulator

## Student Information

- **Name:** Collin MacLeod
- **Student ID:** 040765810
- **Course:** CST8916 - Fall 2025

---

## Overview

### How the Simulator Generates Data

For the purpose of the project, simulated patient monitoring data is generated to test the functionality of the system without requiring physical medical devices. The simulator supports up to ten devices, each sending a JSON object to Azure IoT Hub every 10 seconds. The number of active devices can be specified when starting the simulator, with four devices running by default.

Each object includes the following data:

- `deviceId`
- `timestamp`
- `heartRate`
- `bloodPressure` (systolic and diastolic)
- `spo2`
- `temperature`
- `respiratoryRate`
- `ecg`

Python is used to generate these objects. A list of ten devices is established, with each device assigned a unique identifier and corresponding environment variable. Randomized values within predetermined ranges are used to test how the monitoring dashboard responds to varying patient readings.

The ECG waveform is generated using the simulated heart rate. A series of mathematical pulses approximates the P, Q, R, S and T waves of an ECG signal. Each message includes two seconds of waveform data sampled at 250 Hz, resulting in an array of 500 voltage values. These waveform segments are transmitted every 10 seconds rather than as a continuous ECG stream.

All readings are synthetic and are intended to test data transmission, visualization and alerting functionality. They do not represent actual patient data and are not clinically validated.

### How the Connection is Made

The JSON objects are transmitted using the Azure IoT Device SDK through the Python libraries `azure-iot-device` and `python-dotenv`.

The SDK allows for persistent MQTT connections to Azure IoT Hub. When `create_from_connection_string()` is called, a client is created using the connection string associated with the selected device. Each connection string contains the IoT Hub hostname, device identifier and symmetric key. The SDK uses the symmetric key to generate a Shared Access Signature (SAS) token to authenticate the device when establishing its connection.

Once connected, the simulated sensor readings are serialized into JSON and placed into a message format supported by the SDK before being transmitted to IoT Hub. Each active device maintains its own connection and sends its own messages.

If the simulator is stopped, the `shutdown()` method is called for each initialized client to close the connections and release resources.

### Prerequisites

For the simulator to be integrated into the system, the following software, services and configuration settings are required:

- Python 3.12 and the pip package manager.
- The `azure-iot-device` and `python-dotenv` Python libraries, listed in `requirements.txt`.
- An Azure IoT Hub configured to receive device-to-cloud messages.
- Up to ten registered IoT devices, depending on the number of devices required for the simulation.
- The primary connection string for each registered device, stored in a local `.env` file.

---

## Installation

1. Fork and clone the simulator repository, then open the repository directory:

   ```bash
   git clone YOUR_REPOSITORY_URL
   cd YOUR_REPOSITORY_DIRECTORY
   ```

2. Ensure Python 3.12 is installed, then create a virtual environment and install the required libraries.

macOS & Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

The `requirements.txt` file should include:

```text
azure-iot-device
python-dotenv
```

---

## Configuration

These steps cover the creation and configuration of the devices used by the simulator. The configuration of the remaining patient monitoring system is outside the scope of this repository.

### 1. Create an Azure Resource Group

If a resource group does not already exist, create one using the following settings:

| Setting | Value |
| --- | --- |
| Subscription | `YOUR_SUBSCRIPTION` |
| Resource group | `YOUR_RESOURCE_GROUP` |
| Region | Canada Central |

### 2. Create an IoT Hub

| Setting | Value |
| --- | --- |
| Subscription | `YOUR_SUBSCRIPTION` |
| Resource group | `YOUR_RESOURCE_GROUP` |
| IoT Hub name | `YOUR_IOT_HUB` |
| Region | Canada Central |
| Pricing tier | Free (F1), for short demonstrations |
| IoT Hub units | 1 |
| Authentication | Shared access policies |
| Public network access | Enabled |
| Consumer group | `asa-consumer` (if required by Azure Stream Analytics) |

The simulator does not require a consumer group. Create the consumer group if it will be used by the downstream Stream Analytics job.

Monitor the IoT Hub message quota while running the simulator, particularly when multiple devices are active. The ECG arrays increase message size, and the free tier may not be sufficient for longer-running simulations.

### 3. Create the IoT Devices

Create the following ten devices in Azure IoT Hub:

- `device-01`
- `device-02`
- `device-03`
- `device-04`
- `device-05`
- `device-06`
- `device-07`
- `device-08`
- `device-09`
- `device-10`

Use the following settings for each device:

| Setting | Value |
| --- | --- |
| Device ID | Corresponding device ID from the list above |
| Authentication type | Symmetric key |
| Auto-generate keys | Enabled |
| Connect device to IoT Hub | Enabled |

The device IDs must match those defined in the simulator.

### 4. Configure Environment Variables

Access the primary connection string for each device and assign it to the corresponding environment variable in a `.env` file located in the simulator directory.

| Environment Variable | Value |
| --- | --- |
| `DEVICE_01_CONNECTION_STRING` | `YOUR_DEVICE_01_CONNECTION_STRING` |
| `DEVICE_02_CONNECTION_STRING` | `YOUR_DEVICE_02_CONNECTION_STRING` |
| `DEVICE_03_CONNECTION_STRING` | `YOUR_DEVICE_03_CONNECTION_STRING` |
| `DEVICE_04_CONNECTION_STRING` | `YOUR_DEVICE_04_CONNECTION_STRING` |
| `DEVICE_05_CONNECTION_STRING` | `YOUR_DEVICE_05_CONNECTION_STRING` |
| `DEVICE_06_CONNECTION_STRING` | `YOUR_DEVICE_06_CONNECTION_STRING` |
| `DEVICE_07_CONNECTION_STRING` | `YOUR_DEVICE_07_CONNECTION_STRING` |
| `DEVICE_08_CONNECTION_STRING` | `YOUR_DEVICE_08_CONNECTION_STRING` |
| `DEVICE_09_CONNECTION_STRING` | `YOUR_DEVICE_09_CONNECTION_STRING` |
| `DEVICE_10_CONNECTION_STRING` | `YOUR_DEVICE_10_CONNECTION_STRING` |

Example `.env` file:

```dotenv
DEVICE_01_CONNECTION_STRING="YOUR_DEVICE_01_CONNECTION_STRING"
DEVICE_02_CONNECTION_STRING="YOUR_DEVICE_02_CONNECTION_STRING"
DEVICE_03_CONNECTION_STRING="YOUR_DEVICE_03_CONNECTION_STRING"
DEVICE_04_CONNECTION_STRING="YOUR_DEVICE_04_CONNECTION_STRING"
DEVICE_05_CONNECTION_STRING="YOUR_DEVICE_05_CONNECTION_STRING"
DEVICE_06_CONNECTION_STRING="YOUR_DEVICE_06_CONNECTION_STRING"
DEVICE_07_CONNECTION_STRING="YOUR_DEVICE_07_CONNECTION_STRING"
DEVICE_08_CONNECTION_STRING="YOUR_DEVICE_08_CONNECTION_STRING"
DEVICE_09_CONNECTION_STRING="YOUR_DEVICE_09_CONNECTION_STRING"
DEVICE_10_CONNECTION_STRING="YOUR_DEVICE_10_CONNECTION_STRING"
```

Only the devices selected when starting the simulator require populated connection strings. For example, when running the default four devices, only `DEVICE_01_CONNECTION_STRING` through `DEVICE_04_CONNECTION_STRING` are required.

Ensure that the `.env` file is included in `.gitignore` to prevent connection strings from being committed to the repository.

---

## Usage

Ensure that the virtual environment is active before starting the simulator.

macOS & Linux:

```bash
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

To start the simulator with the default four devices, call:

```bash
python medical_sensor_simulator.py
```

An optional positional integer argument between 1 and 10 can be provided to determine how many devices will start transmitting data.

| Command | Active Devices |
| --- | --- |
| `python medical_sensor_simulator.py` | 4 (default) |
| `python medical_sensor_simulator.py 1` | 1 |
| `python medical_sensor_simulator.py 4` | 4 |
| `python medical_sensor_simulator.py 6` | 6 |
| `python medical_sensor_simulator.py 10` | 10 |

The simulator activates devices in numerical order. For example, specifying 6 activates `device-01` through `device-06`. Invalid arguments, including integers outside the supported range, are rejected before any device connections are established.

To view the available command-line arguments:

```bash
python medical_sensor_simulator.py --help
```

Device information and the generated readings will be displayed in the terminal. To keep the terminal output readable, the ECG waveform is summarized by its sample rate and sample count, while the full array of 500 samples is transmitted to IoT Hub.

Telemetry transmission can be validated using the device-to-cloud telemetry metrics found on the IoT Hub page in the Azure Portal.

To stop the simulator and close the connections gracefully, press:

```text
Ctrl+C
```

---

## Code Structure

### Main Components Explained

There are three main components to the simulator:

- The ability to select the number of active devices through the command-line interface.
- The ability to generate JSON objects containing randomized vital signs and a synthetic ECG waveform.
- The ability to manage an independent connection to IoT Hub for each active device.

The list of ten devices is generated using their device IDs and corresponding environment variable names. When the simulator starts, Python's `argparse` library validates the optional device count. If no argument is provided, four devices are selected. The required connection strings for the selected devices are validated before any connections are opened.

The `create_reading()` function generates a Python dictionary containing device information, a UTC timestamp and randomized medical sensor readings. Blood pressure is represented by two values, while the `create_ecg()` function generates a waveform based on the current simulated heart rate.

The dictionary is serialized into JSON and placed into an Azure IoT SDK message. An MQTT connection is established for each selected device, and a continuous loop creates and transmits readings at intervals of approximately ten seconds.

Connection shutdown is handled in a `finally` block so that the simulator attempts to release each initialized device client's resources when it exits.

### Key Functions

- `load_dotenv()`: Loads environment variables from the `.env` file.
- `parse_args()`: Validates the optional command-line argument used to determine the number of active devices.
- `create_from_connection_string()`: Creates an IoT Hub device client using its connection string.
- `connect()`: Establishes an MQTT connection to IoT Hub.
- `create_reading()`: Generates a Python dictionary containing device information and simulated vital signs.
- `create_ecg()`: Generates the synthetic ECG waveform using the simulated heart rate.
- `json.dumps()`: Serializes the Python dictionary into JSON.
- `Message()`: Creates an Azure IoT SDK message using the serialized JSON.
- `send_message()`: Transmits the message to IoT Hub.
- `shutdown()`: Closes the device client connection and releases its resources.

### Sensor Data Format

#### JSON Schema

| Field | Data Type | Description | Unit |
| --- | --- | --- | --- |
| `deviceId` | String | Unique identifier of the registered IoT device. | N/A |
| `timestamp` | String (ISO 8601) | UTC timestamp indicating when the reading was generated. | UTC |
| `heartRate` | Integer | Simulated heart rate. | bpm |
| `bloodPressure` | Object | Contains systolic and diastolic blood pressure readings. | N/A |
| `bloodPressure.systolic` | Integer | Simulated systolic blood pressure. | mmHg |
| `bloodPressure.diastolic` | Integer | Simulated diastolic blood pressure. | mmHg |
| `spo2` | Number | Simulated peripheral oxygen saturation. | % |
| `temperature` | Number | Simulated body temperature. | °C |
| `respiratoryRate` | Integer | Simulated respiratory rate. | Breaths/min |
| `ecg` | Object | Contains the waveform samples and associated metadata. | N/A |
| `ecg.sampleRateHz` | Integer | Number of ECG samples per second (250). | Hz |
| `ecg.unit` | String | Unit used for ECG voltage measurements. | mV |
| `ecg.samples` | Array of numbers | 500 voltage samples representing a two-second ECG segment. | mV |

#### Example

The following is an example of a JSON object transmitted by one of the devices. It includes the device identifier, timestamp and generated vital signs.

```json
{
  "deviceId": "device-01",
  "timestamp": "2026-12-17T19:00:00.000Z",
  "heartRate": 78,
  "bloodPressure": {
    "systolic": 122,
    "diastolic": 81
  },
  "spo2": 97.2,
  "temperature": 37.1,
  "respiratoryRate": 16,
  "ecg": {
    "sampleRateHz": 250,
    "unit": "mV",
    "samples": [0.012, 0.025, 0.042, 0.061]
  }
}
```

The ECG sample array has been shortened in the example for readability. The actual messages contain 500 samples.

---

## Troubleshooting

If an issue occurs when starting the simulator or transmitting data, verify the following:

- Ensure Python 3.12 and the required libraries have been installed, and that the virtual environment is active if one is being used.
- Ensure the primary device connection string is used rather than the primary key alone or an IoT Hub shared access policy connection string.
- Ensure the device IDs match those registered in IoT Hub.
- Ensure the `.env` file contains the correct environment variables for all selected devices.
- Ensure the command-line argument is an integer between 1 and 10.
- Ensure the selected devices are enabled and that network access to IoT Hub is permitted.
- Check the IoT Hub metrics and message quota if messages are no longer being received.

---

## AI Disclosure

ChatGPT was used to create and revise the Python code used by this device simulator, assist with setup queries and update this README.
