#!/usr/bin/env python3

from common.utils import parse_arguments, create_serial_connection, send_command, cleanup_serial, get_all_response

def main():
    print("This is a simple interface implementation")
    com_port, additional_args = parse_arguments()
    serial_conn = create_serial_connection(com_port)

    try:   
        send_command(serial_conn, "info")
        response = get_all_response(serial_conn)
        print(f"**Response**:\n{response}")
    except Exception as e:
        print(f"Error: {str(e)}")
        return False
    finally:
        cleanup_serial(serial_conn, com_port)
    
    return True

if __name__ == "__main__":
    main() 