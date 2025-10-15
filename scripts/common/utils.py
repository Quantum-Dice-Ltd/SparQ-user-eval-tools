import sys
import time
import serial

def parse_arguments():
    """Parse command line arguments for COM port and additional arguments"""
    if len(sys.argv) < 2:
        print("Usage: python script.py <com_port> [additional_args...]")
        print("Example: python script.py COM10")
        sys.exit(1)
    
    com_port = sys.argv[1]
    additional_args = sys.argv[2:] if len(sys.argv) > 2 else []
    
    return com_port, additional_args

def create_serial_connection(com_port, baud_rate=115200, timeout=0.1):
    """Create and return a serial connection"""
    try:
        serial_conn = serial.Serial(
            port=com_port,
            baudrate=baud_rate,
            timeout=timeout
        )
        print(f"Serial port {com_port} opened successfully")
        return serial_conn
    except Exception as e:
        print(f"Failed to open serial port: {str(e)}")
        sys.exit(1)

def send_command(serial_conn, command):
    """Send command and return response"""
    serial_conn.reset_input_buffer()
    serial_conn.write(f"{command}\n".encode())
    # print(f"Sent command: {command}")

def send_command_raw(serial_conn, command):
    """Send command and return raw response"""
    print(f"Sending command: {command}")
    serial_conn.write(f"{command}\n".encode())
    time.sleep(0.1)  # Wait for response
    
    # Read all available data
    response = b""
    while serial_conn.in_waiting:
        response += serial_conn.read(serial_conn.in_waiting)
        time.sleep(0.01)  # Small delay to allow more data to arrive

    return response

def get_all_response(serial_conn):
    """Get all response from serial connection"""
    response = ""
    time.sleep(0.01) # Little delay to allow more data to arrive
    while serial_conn.in_waiting:
        response += serial_conn.read(serial_conn.in_waiting).decode()
        time.sleep(0.01)

    return response

def get_all_lines_until(serial_conn, stop_line=";", timeout_sec=2):
    """Get all lines from serial connection until stop string"""
    response = []
    error_count = 0
    start_time = time.time()
    while time.time() - start_time < timeout_sec:
        response_line = get_next_line(serial_conn)
        if not response_line:
            error_count += 1
            time.sleep(0.01)
            continue

        if response_line == stop_line:
            break

        response.append(response_line)

    return response

def get_next_line(serial_conn):
    """Get next line from serial connection"""
    return serial_conn.readline().decode().strip()

def cleanup_serial(serial_conn, com_port):
    """Clean up serial connection"""
    try:
        if serial_conn and serial_conn.is_open:
            serial_conn.close()
            print(f"Closed serial port {com_port}")
    except Exception as e:
        print(f"Error closing serial port: {str(e)}")

def extract_protocol_vars(line_str, var_names):
    """
    Extract variables from a protocol line string.
    
    Args:
        line_str: The protocol line as a string
        var_names: List of variable names to extract (e.g., ['channel', 'max_bytes'])
    
    Returns:
        dict: Dictionary with extracted variables and their values
    """
    result = {}
    for var_name in var_names:
        if var_name in line_str:
            start = line_str.find(var_name + "=") + len(var_name) + 1
            end = line_str.find(",", start)
            if end == -1:
                end = len(line_str)
            try:
                result[var_name] = int(line_str[start:end])
            except ValueError:
                result[var_name] = line_str[start:end]  # Keep as string if not numeric
    return result
