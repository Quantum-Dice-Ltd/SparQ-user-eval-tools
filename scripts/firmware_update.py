#!/usr/bin/env python3

import os
import sys
import argparse
import struct
import time
import serial
from common.utils import parse_arguments, create_serial_connection, send_command, cleanup_serial, get_all_response, get_all_lines_until

def calculate_crc(data):
    """Calculate a simple CRC by summing all bytes"""
    return sum(data) & 0xFFFFFFFF

def read_firmware_file(firmware_path):
    """Read firmware file and return bytes"""
    try:
        with open(firmware_path, 'rb') as f:
            return f.read()
    except Exception as e:
        print(f"Error reading firmware file: {e}")
        return None

def read_signature_file(signature_path):
    """Read signature file and return bytes"""
    try:
        with open(signature_path, 'rb') as f:
            return f.read()
    except Exception as e:
        print(f"Error reading signature file: {e}")
        return None

def validate_firmware_size(firmware_size):
    """Validate firmware size against device constraints"""
    # Based on the constants in user_common_constants.h
    FIRMWARE_HEADER_SIZE = 1024  # 1KB header
    MAX_FIRMWARE_SIZE = (256 * 1024) - FIRMWARE_HEADER_SIZE  # 256KB - 1KB header
    
    if firmware_size == 0:
        print("Error: Firmware file is empty")
        return False
    
    if firmware_size > MAX_FIRMWARE_SIZE:
        print(f"Error: Firmware size ({firmware_size} bytes) exceeds maximum allowed size ({MAX_FIRMWARE_SIZE} bytes)")
        return False
    
    return True

def send_fw_start(serial_conn):
    """Send fw-start command to clear download area"""
    print("Step 1: Starting firmware download...")
    send_command(serial_conn, "fw-start")
    response = get_all_lines_until(serial_conn, timeout_sec=10) # An extra 10 seconds to allow for the device to start
    
    # Check for success
    if len(response) >= 2 and "fw-start" == response[0] and response[1].startswith("Success"):
        print("✓ Firmware download started successfully")
        return True
    else:
        print(f"✗ Failed to start firmware download, response: {response}")
        return False

def send_fw_write(serial_conn, current_address, data, chunk_size=32):
    """Send fw-write commands in chunks"""
    print(f"Step 2: Writing firmware data (total size: {len(data)} bytes)...\n")
    
    for i in range(0, len(data), chunk_size):
        chunk = data[i:i + chunk_size]
        chunk_crc = calculate_crc(chunk)
        
        # Convert chunk to hex string
        hex_data = ''.join(f'{b:02x}' for b in chunk)
        
        # Send fw-write command
        command = f"fw-write {current_address} {len(chunk)} {hex(chunk_crc)} {hex_data}"
        send_command(serial_conn, command)
        response = get_all_lines_until(serial_conn)
        
        # Check for success 
        if len(response) >= 2 and "fw-write" == response[0] and response[1].startswith("Data written successfully"):
            progress = (i + len(chunk)) / len(data) * 100
            print(f"Downloading firmware... {progress:3.1f}% complete", end="\r")
        else:
            print(f"✗ Failed to write chunk to address {current_address}")
            # print(f"Command: {command}")
            print(f"Response: {response}")
            return False
        
        current_address += len(chunk)
    print("\n")
    print("✓ Firmware data written successfully")
    return True

def read_security_version(firmware_path, explicit_version=None):
    """Read security_version from --security-version or companion .ver file"""
    if explicit_version is not None:
        return explicit_version
    ver_path = firmware_path + ".ver"
    if os.path.exists(ver_path):
        with open(ver_path, 'r') as f:
            return int(f.read().strip(), 0)
    print(f"Error: security version not provided and {ver_path} not found")
    print("Re-sign firmware with updated sign_firmware.py, or pass --security-version")
    return None

def send_fw_complete(serial_conn, firmware_data, signature_data, security_version):
    """Send fw-complete with size, CRCs, signature, and security_version"""
    print("Step 3: Completing firmware download...")

    firmware_size = len(firmware_data)
    
    # Calculate CRC of the firmware data
    firmware_crc = calculate_crc(firmware_data)
    
    # Calculate CRC of the signature data
    signature_crc = calculate_crc(signature_data)
    
    # Convert signature data to hex string
    signature_hex = ''.join(f'{b:02x}' for b in signature_data)
    
    command = f"fw-complete {firmware_size} {hex(firmware_crc)} {signature_hex} {hex(signature_crc)} {security_version}"
    send_command(serial_conn, command)
    response = get_all_lines_until(serial_conn)
    
    # Check for success
    if len(response) >= 2 and "fw-complete" == response[0] and response[1].startswith("Firmware downloaded successfully"):
        print("✓ Firmware download completed successfully")
        return True
    else:
        print(f"✗ Failed to complete firmware download, response: {response}")
        # print(f"Command: {command}")
        return False

def main():
    parser = argparse.ArgumentParser(
        description='Firmware Update Tool for Spaq SOM ',
        formatter_class=argparse.RawDescriptionHelpFormatter,
                 epilog="""
 Examples:
   python firmware_update.py --com-port COM3 --firmware firmware.bin --signature signature.bin
   python firmware_update.py --com-port /dev/ttyUSB0 --firmware app.bin --signature sig.bin

         """
    )
    parser.add_argument('--com-port', required=True, help='COM port (e.g., COM3 on Windows, /dev/ttyUSB0 on Linux)')
    parser.add_argument('--firmware', required=True, help='Path to firmware binary file')
    parser.add_argument('--signature', required=True, help='Path to signature file')
    parser.add_argument('--security-version', type=lambda x: int(x, 0), default=None,
                        help='Security version uint32 (default: read from <firmware>.ver)')
    
    args = parser.parse_args()
    
    # Validate input files
    if not os.path.exists(args.firmware):
        print(f"Error: Firmware file '{args.firmware}' not found")
        return False
    
    if not os.path.exists(args.signature):
        print(f"Error: Signature file '{args.signature}' not found")
        return False
    
    # Read firmware and signature files
    firmware_data = read_firmware_file(args.firmware)
    signature_data = read_signature_file(args.signature)
    
    if firmware_data is None or signature_data is None:
        return False
    
    security_version = read_security_version(args.firmware, args.security_version)
    if security_version is None:
        return False
    
    # Validate firmware size
    if not validate_firmware_size(len(firmware_data)):
        return False
    
    print(f"Firmware size: {len(firmware_data)} bytes")
    print(f"Signature size: {len(signature_data)} bytes")
    print(f"Security version: {security_version} (0x{security_version:08X})")
    # print(f"CRC: 0x{calculate_crc(firmware_data):08x}")
    
    # Create serial connection
    # serial_conn = create_serial_connection(args.com_port)
    serial_conn = None
    
    try:
        serial_conn = wait_for_device_to_reboot(serial_conn, args.com_port)
        if serial_conn is None:
            return False
        
        # Step 1: Clear download area
        if not send_fw_start(serial_conn):
            return False

        # Step 2: Write firmware data
        # Start writing at address 0 (relative to download area)
        if not send_fw_write(serial_conn, 0, firmware_data):
            return False
        
        # Step 3: Complete firmware download
        if not send_fw_complete(serial_conn, firmware_data, signature_data, security_version):
            return False
        
        print("\n" + "="*60)
        print("FIRMWARE UPDATE COMPLETED SUCCESSFULLY!")
        print("="*60)
        print(f"✓ Firmware size: {len(firmware_data)} bytes")
        print(f"✓ Signature size: {len(signature_data)} bytes")
        print(f"✓ Security version: {security_version}")
        print("\nThe device will install the firmware on next boot.")
        print("="*60)
        
        # Keep listening and printing data from serial interface
        listen_and_print_all_data(serial_conn, args.com_port)

    except Exception as e:
        print(f"Error during firmware update: {str(e)}")
        return False
    finally:
        cleanup_serial(serial_conn, args.com_port)
    
    return True

def wait_for_device_to_reboot(serial_conn, com_port):
    print("\nWaiting for device to reboot... (Press Ctrl+C to stop)")
    print("-" * 60)
    TIMEOUT_SEC = 10
    start_time = time.time()
    is_connected = True

    while (time.time() - start_time) < TIMEOUT_SEC:
        if not is_connected or serial_conn == None or not serial_conn.is_open:
            try: 
                serial_conn = serial.Serial(port=com_port, timeout=0.1)
                is_connected = True
            except Exception as e:
                # print(f"✗ Error: Failed to reconnect to serial interface: {str(e)}")
                time.sleep(0.01)
                continue

        try: 
            send_command(serial_conn, "fw-keepalive")
            response = get_all_lines_until(serial_conn, timeout_sec=0.1)
            if response and response[0] == "fw-alive":
                print("Firmware download started successfully (after reboot)")
                return serial_conn
            else:
                # print(f"✗ Error: Failed to get fw-alive response: {response}")
                pass

        except Exception as e:
            #if there is an exception while sending, try connecting again
            # print(f"✗ Error: Failed to send fw-keepalive command: {str(e)}")
            is_connected = False

        time.sleep(0.01)
    
    print("Timeout: Failed to start firmware download (after reboot)")
    if serial_conn and serial_conn.is_open:
        serial_conn.close()
    return None



            


def listen_and_print_all_data(serial_conn, com_port):
    print("\nListening for data from serial interface... (Press Ctrl+C to stop)")
    print("-" * 60)

    TIMEOUT_SEC = 10
    start_time = time.time()
    is_connected = True
    while True:
        try:
            response = get_all_response(serial_conn)
            if response:
                print(response, end='', flush=True)
            else:
                time.sleep(0.1)
        except Exception as e:
            is_connected = False
        
        if not is_connected or serial_conn == None or not serial_conn.is_open:
            if time.time() - start_time > TIMEOUT_SEC:
                break
            try: 
                serial_conn = serial.Serial(port=com_port, timeout=0.1)
                is_connected = True
            except Exception as e:
                # print(f"✗ Error: Failed to reconnect to serial interface: {str(e)}")
                time.sleep(0.1)
            continue
        start_time = time.time()
if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 