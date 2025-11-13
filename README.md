# User Evaluation Tools

This repository provides a comprehensive set of scripts that enable users to thoroughly evaluate our SparQ QRNG hardware.

## Requirements
### Hardware Requirements
- **SparQ Evaluation board**
- **Micro USB cable**: For communication with the SparQ hardware 

### Software Requirements
- **User Evaluation Tool**: This repository 
- **Python Environment**: Python 3.x with required packages (see requirements.txt)
- **Storage**: Sufficient disk space for data collection
- **Permissions**: Serial port access permissions, ensure the com port is not opened in another process. 

> **Note**: Install the required packages listed in `requirements.txt` using your preferred package manager for your platform (pip, conda, apt, etc.).

## Directory Structure

- `scripts/`: Contains Python test scripts for various hardware evaluation scenarios
  - `common/`: Common utilities and test framework
    - `utils.py`: Serial communication, command line parsing, and utility functions
  - `capture_data.py`: Data capture script for unconditioned and conditioned data
  - `firmware_update.py`: For updating the firmware of the SparQ module
  - `plot_captured_data.py`: Real-time plotting and monitoring of captured data
  - `get_info.py`: Simple interface to get system information
  - `interface_demo_all_commands.py`: Demonstrates all available interface commands
- `stream_data/`: Raw data files from streaming tests (conditioned and unconditioned data, binary files)

## Usage

### 1. Hardware Setup
Connect the micro USB cable to the USB connector of the SOM module i.e. connector J6 (ensure it is connected to the SOM module USB port and not the Host MCU). 

### 2. Running Scripts

**Note**: The scripts uses a flexible argument parsing system where:
- Arguments are parsed by each script according to its specific needs. For most of the scripts the first argument is the COM port name, however, it doesn't apply to all the scripts.
- This allows each script to have its own custom parameters while maintaining consistency
Here is how to run any of the provided scripts: 
 
```bash
# Basic usage for most scripts (Remember, not all scripts require the com_port parameter)
python scripts/<script name>.py <com_port>

# Examples
python scripts/get_info.py COM10
python scripts/interface_demo_all_commands.py COM10

# Scripts with additional arguments
python scripts/capture_data.py COM10 <data_type>
python scripts/plot_captured_data.py <data_type> [filename]
```

### 3. Available Scripts

- **`get_info.py`**: Get system information from the device

- **`interface_demo_all_commands.py`**: Demonstrates all available interface commands

- **`capture_data.py`**: Capture unconditioned or conditioned data
  - **Usage**: `python scripts/capture_data.py <com_port> <data_type>`
  - **Arguments**:
    - `<com_port>`: Serial port (e.g., COM10, /dev/ttyUSB0)
    - `<data_type>`: Data type to capture ("conditioned" or "unconditioned")
  - **Examples**:
    - `python scripts/capture_data.py COM10 conditioned`
    - `python scripts/capture_data.py COM10 unconditioned`
  - **Features**:
    - Configurable capture size and chunk size (modify constants in script)
    - For unconditioned data: it saves separate files for raw data and certification data

- **`plot_captured_data.py`**: Real-time plotting of captured data
  - **Usage**: `python scripts/plot_captured_data.py <data_type> [filename]`
  - **Arguments**:
    - `<data_type>`: Data type to plot ("conditioned" or "unconditioned")
    - `[filename]`: Optional specific filename to plot (if not provided, it uses most recent file)
  - **Examples**:
    - `python scripts/plot_captured_data.py conditioned`
    - `python scripts/plot_captured_data.py unconditioned unconditioned_raw_data_20231201_143022.bin`
  - **Features**:
    - Supports both unconditioned (16-bit) and conditioned (8-bit) data
    - Big-endian data format handling
    - Statistics and entropy analysis
    - Real-time monitoring with automatic file updates
    - Interactive plotting with matplotlib

- **`firmware_update.py`**: Update firmware on the SparQ SOM module
  - **Usage**: `python scripts/firmware_update.py --com-port <com_port> --firmware <firmware_file> --signature <signature_file>`
  - **Arguments**:
    - `--com-port`: Serial port (e.g., COM3 on Windows, /dev/ttyUSB0 on Linux)
    - `--firmware`: Path to firmware binary file
    - `--signature`: Path to signature file
  - **Examples**:
    - `python scripts/firmware_update.py --com-port COM3 --firmware firmware.bin --signature signature.bin`
    - `python scripts/firmware_update.py --com-port /dev/ttyUSB0 --firmware app.bin --signature sig.bin`

### 4. Configuration
Most scripts use command line arguments for configuration, but some parameters can still be modified in the script files:

```python
# In capture_data.py - modify these constants as needed
TOTAL_CAPTURE_SIZE = 1000000  # Total samples to capture
CHUNK_SIZE = 10000  # Number of samples to request in each chunk
MAX_ERROR_COUNT = 30  # Number of errors to tolerate before stopping
```

### 5. Creating Custom Scripts
Here's how to create a new evaluation script using the utility functions:

```python
#!/usr/bin/env python3
import sys
from common.utils import parse_arguments, create_serial_connection, send_command, cleanup_serial

def main():
    # Parse command line arguments
    com_port, additional_args = parse_arguments()
    
    # # If you want to use additional args:
    # if len(additional_args) < 1:
    #     print("Usage: python my_script.py <com_port> <custom_arg>")
    #     sys.exit(1)
    # custom_arg = additional_args[0]
    
    # Create serial connection
    serial_conn = create_serial_connection(com_port)
    
    try:
        # Your hardware evaluation logic here
        response = send_command(serial_conn, "info")
        # Process response as needed
        print(f"Response: {response}")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return False
    finally:
        cleanup_serial(serial_conn, com_port)
    
    return True

if __name__ == "__main__":
    main()
```

### Available Interface Commands

The SparQ hardware interface supports the following commands for testing and data collection:

- `info` - Get system information and status
- `get-uncond <samples>` - Get unconditioned data with certification data (e.g., `get-uncond 10`)
- `get-cond <bytes>` - Get conditioned data (e.g., `get-cond 10`)

### Expected Responses

#### System Information Response
- **Command**: `info`
- **Expected Response**: System information including hardware status, firmware version, and operational parameters

#### Unconditioned Data Response
- **Command**: `get-uncond <samples>`
- **Expected Response**: 
  ```
  Unconditioned data (10 samples):
  1FD6 0B07
  204B 0B07
  2048 0B07
  1FB7 0B07
  1F7C 0B08
  2091 0B08
  202B 0B07
  1FC8 0B08
  2038 0B07
  1FDE 0B08
  ;
  ```
  - First hex pair: Raw unconditioned data (2 bytes, big-endian)
  - Second hex pair: Certification data (2 bytes, big-endian)
  - Response ends with `;` on a newline (EOT marker)

#### Conditioned Data Response
- **Command**: `get-cond <bytes>`
- **Expected Response**:
  ```
  Conditioned data (10 samples):
  D1 E1 8D 04 C4 11 A7 9C A5 D3
  ;
  ```
  - Each hex value represents one byte of conditioned data
  - Response ends with `;` on a newline (EOT marker)


### Data File Naming Convention

When capturing data, the system creates files with the following naming convention:

#### Unconditioned Data
- `unconditioned_raw_data_YYYYMMDD_HHMMSS.bin` - Raw unconditioned data (16-bit, big-endian)
- `unconditioned_cert_data_YYYYMMDD_HHMMSS.bin` - Certification data (16-bit, big-endian)

#### Conditioned Data
- `conditioned_data_YYYYMMDD_HHMMSS.bin` - Conditioned data (8-bit, big-endian)

All files contain binary data and are created with the same timestamp for correlation.

### Data Format Specifications

#### Unconditioned Data
- **Format**: 16-bit unsigned integers (big-endian)
- **Range**: 0 to 65535
- **File Structure**: Each sample consists of 2 bytes representing raw data and 2 bytes representing certification data

#### Conditioned Data
- **Format**: 8-bit unsigned integers (big-endian)
- **Range**: 0 to 255
- **File Structure**: Each sample consists of 1 byte representing conditioned data

### Error Handling

The capture scripts include robust error handling:
- **Configurable error tolerance**: `MAX_ERROR_COUNT` parameter controls how many errors to tolerate
- **Automatic retry**: Scripts continue operation after encountering malformed data
- **Progress reporting**: Real-time progress updates during capture
- **Graceful termination**: Scripts stop cleanly when error limits are reached

