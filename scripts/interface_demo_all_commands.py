#!/usr/bin/env python3
from common.utils import parse_arguments, create_serial_connection, send_command, send_command_raw, cleanup_serial, get_all_response

def main():
    com_port, additional_args = parse_arguments()
    serial_conn = create_serial_connection(com_port)
    
    try:
        print("Demonstrating interface communication with all commands")
        
        # Example 1: get info
        send_command(serial_conn, "info")
        line = get_all_response(serial_conn)
        print(f"\n** Info response ** \n{line}")
        
        # Example 2: get unconditioned data
        send_command(serial_conn, "get-uncond 5")
        response = get_all_response(serial_conn)
        print(f"\n** Unconditioned data response ** \n{response}")

        # Example 3: get conditioned data
        send_command(serial_conn, "get-cond 5")
        response = get_all_response(serial_conn)
        print(f"\n** Conditioned data response ** \n{response}")
        
    except Exception as e:
        print(f"Demo failed: {str(e)}")
        return False
    finally:
        cleanup_serial(serial_conn, com_port)
    
    return True

if __name__ == "__main__":
    main() 