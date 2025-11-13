#!/usr/bin/env python3

import serial
import time
import re
import os
import sys
from datetime import datetime
from common.utils import parse_arguments, create_serial_connection, send_command, cleanup_serial, get_next_line

# Configuration - Change these variables as needed
TOTAL_CAPTURE_SIZE = 10000000  # Total samples to capture 
CHUNK_SIZE = 10000  # Number of samples to request in each chunk
MAX_ERROR_COUNT = 30 # Number of errors to tolerate before stopping

DATA_TYPES = ["conditioned", "unconditioned"]
UNCONDITIONED_DATA_HEADER = "Unconditioned data"
CONDITIONED_DATA_HEADER = "Conditioned data"

UNCONDITIONED_RAW_DATA_FILE_PREFIX = "unconditioned_raw_data"
UNCONDITIONED_CERT_DATA_FILE_PREFIX = "unconditioned_cert_data"
CONDITIONED_DATA_FILE_PREFIX = "conditioned_data"

def capture_unconditioned_data(serial_conn, output_dir, timestamp):
    """Capture unconditioned data and save to separate raw and cert files."""
    raw_filename = f"{output_dir}/{UNCONDITIONED_RAW_DATA_FILE_PREFIX}_{timestamp}.bin"
    cert_filename = f"{output_dir}/{UNCONDITIONED_CERT_DATA_FILE_PREFIX}_{timestamp}.bin"
    raw_file = open(raw_filename, 'wb')
    cert_file = open(cert_filename, 'wb')

    samples_received = 0
    error_count = 0

    while samples_received < TOTAL_CAPTURE_SIZE and error_count < MAX_ERROR_COUNT:
        samples_left = min(TOTAL_CAPTURE_SIZE - samples_received, CHUNK_SIZE)

        send_command(serial_conn, f"get-uncond {samples_left}")
        
        # Get first line of the response and check for header
        line = get_next_line(serial_conn)
        if not line:
            print("No response from device for get-uncond command")
            error_count += 1
            time.sleep(0.01)
            continue
        if not line.startswith(UNCONDITIONED_DATA_HEADER):
            # print(f"Unexpected response header: {line}")
            error_count += 1
            time.sleep(0.01)
            continue
        
        # Read the rest of the response
        while error_count < MAX_ERROR_COUNT:
            response_sample = get_next_line(serial_conn)
            if not response_sample:
                error_count += 1
                time.sleep(0.01)
                continue

            if response_sample == ';':
                break

            # Parse the data line (format: "2019 0B0A")
            parts = response_sample.split()
            if len(parts) == 2:
                raw_hex, cert_hex = parts
                # Check if the hex values are valid (4 hex digits each)
                if re.fullmatch(r"[0-9A-Fa-f]{4}", raw_hex) and re.fullmatch(r"[0-9A-Fa-f]{4}", cert_hex):
                    # Convert hex strings to bytes (big-endian)
                    raw_file.write(int(raw_hex, 16).to_bytes(2, 'big'))
                    cert_file.write(int(cert_hex, 16).to_bytes(2, 'big'))
                    raw_file.flush()
                    cert_file.flush()
                    samples_received += 1

                    error_count = 0 # Reset error count on success
                    
                    continue

            # print(f"Skipping malformed line: '{response_sample}'") #DEBUG
            error_count += 1

        print(f"Received {samples_received} samples of {TOTAL_CAPTURE_SIZE} samples")

    raw_file.close()
    cert_file.close()
    print(f"Unconditioned raw data saved to: {raw_filename}")
    print(f"Unconditioned cert data saved to: {cert_filename}")

    if error_count >= MAX_ERROR_COUNT:
        print(f"Too many errors: {error_count}")

    return samples_received

def capture_conditioned_data(serial_conn, output_dir, timestamp):
    """Capture conditioned data and save to file."""
    filename = f"{output_dir}/{CONDITIONED_DATA_FILE_PREFIX}_{timestamp}.bin"
    data_file = open(filename, 'wb')

    bytes_received = 0
    error_count = 0

    while bytes_received < TOTAL_CAPTURE_SIZE and error_count < MAX_ERROR_COUNT:
        bytes_left = min(TOTAL_CAPTURE_SIZE - bytes_received, CHUNK_SIZE)

        send_command(serial_conn, f"get-cond {bytes_left}")
        
        # Get first line of the response and check for header
        line = get_next_line(serial_conn)
        if not line:
            print("No response from device for get-cond command")
            error_count += 1
            time.sleep(0.01)
            continue
        if not line.startswith(CONDITIONED_DATA_HEADER):
            # print(f"Unexpected response header: {line}")
            # error_count += 1
            time.sleep(0.01)
            continue
        
        # Read the rest of the response 
        while error_count < MAX_ERROR_COUNT:
            response_line = get_next_line(serial_conn)
            if not response_line:
                error_count += 1
                time.sleep(0.01)
                continue

            if response_line == ';':
                break
                
            # Parse hex bytes from the line
            for word in response_line.split():
                if re.fullmatch(r"[0-9A-Fa-f]{2}", word):
                    data_file.write(int(word, 16).to_bytes(1, 'big'))
                    data_file.flush()
                    bytes_received += 1
                else:
                    print(f"Skipping non-byte word in conditioned data: '{word}'")
                    error_count += 1
                    time.sleep(0.01)
                    continue

            print(f"Received {bytes_received} bytes of {TOTAL_CAPTURE_SIZE} bytes")

    data_file.close()
    print(f"Conditioned data saved to: {filename}")

    if error_count >= MAX_ERROR_COUNT:
        print(f"Too many errors: {error_count}")

    return bytes_received

def main():
    # Parse command line arguments
    com_port, additional_args = parse_arguments()
    
    # Parse data type from additional arguments
    if len(additional_args) < 1:
        print("Usage: python capture_data.py <com_port> <data_type>")
        print("Example: python capture_data.py COM10 conditioned")
        print("Data type options: 'conditioned' or 'unconditioned'")
        sys.exit(1)
    
    data_type = additional_args[0].lower()
    if data_type not in DATA_TYPES:
        print(f"Error: Invalid data type '{data_type}'. Must be 'conditioned' or 'unconditioned'")
        sys.exit(1)
    
    # Create serial connection
    serial_conn = create_serial_connection(com_port)
    
    try:
        # Create output directory for data files
        output_dir = "stream_data"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # Generate timestamped filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        print(f"Starting {data_type.capitalize()} data capture, {TOTAL_CAPTURE_SIZE} samples")

        # Record start time
        start_time = time.time()
        
        samples_received = 0
        if data_type == DATA_TYPES[0]:
            samples_received = capture_conditioned_data(serial_conn, output_dir, timestamp)
        else:
            samples_received = capture_unconditioned_data(serial_conn, output_dir, timestamp)

        # Record end time and calculate speed
        end_time = time.time()
        duration = end_time - start_time
        speed = samples_received / duration if duration > 0 else 0

        if samples_received >= TOTAL_CAPTURE_SIZE:
            print(f"Successfully captured {samples_received} samples of {data_type.capitalize()} data") 
        else:
            print(f"Only captured {samples_received} samples of {data_type} data") 
        
    except Exception as e:
        print(f"Data capture failed: {str(e)}")
    finally:
        cleanup_serial(serial_conn, com_port)


if __name__ == "__main__":
    main() 