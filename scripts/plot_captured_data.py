#!/usr/bin/env python3
#TODO: 
# 2. Add the certification data (in entropy bits representation) to the unconditioned data plot. 
# 2. Remove parameters like p2p voltage, skewness, kurtosis, duration, and the two bottom plots. 
# 3. Add a plot for the conditioned data. 


import os
import glob
import time
import sys
import numpy as np
import matplotlib.pyplot as plt

def read_unconditioned_data(file_path):
    """Read unconditioned data file and return 16-bit integer array"""
    with open(file_path, 'rb') as f:
        raw_data = f.read()
    
    if len(raw_data) == 0:
        raise Exception("File is empty")
    
    # Convert to 16-bit integers (unconditioned data)
    data_values = np.frombuffer(raw_data, dtype='>u2')
    
    if len(data_values) == 0:
        raise Exception("No data values extracted from file")
    
    return data_values

def read_conditioned_data(file_path):
    """Read conditioned data file and return 8-bit integer array"""
    with open(file_path, 'rb') as f:
        raw_data = f.read()
    
    if len(raw_data) == 0:
        raise Exception("File is empty")
    
    # Convert to 8-bit integers (conditioned data)
    data_values = np.frombuffer(raw_data, dtype=np.uint8)
    
    if len(data_values) == 0:
        raise Exception("No data values extracted from file")
    
    return data_values

def main():
    # Parse command line arguments
    if len(sys.argv) < 2:
        print("Usage: python plot_captured_data.py <data_type> [filename]")
        print("Example: python plot_captured_data.py conditioned conditioned_data_20231201_143022.bin")
        print("Data type options: 'conditioned' or 'unconditioned'")
        print("If filename is not provided, the most recent file of the specified type will be used")
        sys.exit(1)
    
    DATA_TYPES = ["conditioned", "unconditioned"]
    data_type = sys.argv[1].lower()
    if data_type not in DATA_TYPES:
        print(f"Error: Invalid data type '{data_type}'. Must be {DATA_TYPES[0]} or {DATA_TYPES[1]}")
        sys.exit(1)
    
    # Get filename if provided, otherwise will use most recent file
    if len(sys.argv) > 2:
        filename = sys.argv[2]
        if not os.path.exists(filename):
            print(f"Error: File '{filename}' not found")
            sys.exit(1)
        print(f"Using specified file: {filename}")
    else:
        filename = None
        print("Using most recent file")

    
    try:
        # Find the most recent data file
        stream_data_dir = "stream_data"
        if not os.path.exists(stream_data_dir):
            raise Exception(f"Stream data directory '{stream_data_dir}' not found")
        
        if data_type == DATA_TYPES[1]:
            data_files = glob.glob(os.path.join(stream_data_dir, "unconditioned_raw_data_*.bin"))
            data_label = "Unconditioned Data"
            y_label = "Unconditioned Data Value"
        else:
            data_files = glob.glob(os.path.join(stream_data_dir, "conditioned_data_*.bin"))
            data_label = "Conditioned Data"
            y_label = "Conditioned Data Value"
        
        if not data_files:
            raise Exception(f"No {data_type} data files found")
        
        previous_file = max(data_files, key=os.path.getmtime)
        print(f"Starting real-time plot monitoring for {data_type} data")
        
        # Initialize the plot
        plt.ion()  # Turn on interactive mode
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 12))
        fig.suptitle(f'Real-time {data_label} Monitor', fontsize=14)
        
        last_file_time = 0
        last_file_size = 0
        
        try:
            while True:
                # Process matplotlib events to keep window responsive
                plt.pause(0.01)  # This processes events and keeps window alive
                
                # Find latest data file
                if data_type == DATA_TYPES[1]:
                    data_files = glob.glob(os.path.join(stream_data_dir, "unconditioned_raw_data_*.bin"))
                else:
                    data_files = glob.glob(os.path.join(stream_data_dir, "conditioned_data_*.bin"))
                
                if not data_files:
                    time.sleep(1)
                    continue
                
                # Use specific file if provided, otherwise use most recent
                if filename:
                    current_file = filename
                else:
                    current_file = max(data_files, key=os.path.getmtime)
                current_file_time = os.path.getmtime(current_file)
                current_file_size = os.path.getsize(current_file)
                
                # Check if file has been updated
                if (current_file != previous_file or 
                    current_file_time > last_file_time or 
                    current_file_size != last_file_size):
                    
                    # Read and process data
                    try:
                        if data_type == DATA_TYPES[1]:
                            data_values = read_unconditioned_data(current_file)
                        else:
                            data_values = read_conditioned_data(current_file)
                        
                        if len(data_values) == 0:
                            time.sleep(0.5)
                            continue
                        
                        # Create sample axis
                        sample_axis = np.arange(len(data_values))
                        
                        # Clear and update plots
                        ax1.clear()
                        ax2.clear()
                        
                        # Plot time series
                        ax1.plot(sample_axis, data_values, 'b-', linewidth=0.5, alpha=0.8)
                        ax1.set_title(f'{data_label} Stream - {os.path.basename(current_file)}')
                        ax1.set_xlabel('Sample Number')
                        ax1.set_ylabel(y_label)
                        ax1.grid(True, alpha=0.3)
                        
                        # Add statistics
                        stats_text = f'Samples: {len(data_values):,}\n'
                        stats_text += f'Mean: {np.mean(data_values):.0f}\n'
                        stats_text += f'Std: {np.std(data_values):.0f}\n'
                        stats_text += f'Min: {np.min(data_values)}\n'
                        stats_text += f'Max: {np.max(data_values)}'
                        
                        ax1.text(0.02, 0.98, stats_text, transform=ax1.transAxes, 
                                verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
                        
                        # Plot histogram
                        ax2.hist(data_values, bins=256, alpha=0.7, color='green', edgecolor='black')
                        ax2.set_title(f'{data_label} Value Distribution')
                        ax2.set_xlabel(y_label)
                        ax2.set_ylabel('Frequency')
                        ax2.grid(True, alpha=0.3)
                        
                        ax2.text(0.02, 0.98, f'Unique Values: {len(np.unique(data_values))}', 
                                transform=ax2.transAxes, verticalalignment='top', 
                                bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.8))
                        
                        plt.tight_layout()
                        fig.canvas.draw()
                        fig.canvas.flush_events()
                        
                        # Update tracking variables
                        previous_file = current_file
                        last_file_time = current_file_time
                        last_file_size = current_file_size
                    
                    except Exception as e:
                        print(f"Error reading file: {e}")
                        time.sleep(1)
                        continue
                
                # Check if window is still open
                if not plt.get_fignums():
                    print("Plot window closed, exiting...")
                    break
                
                # Small delay to prevent excessive CPU usage
                time.sleep(1)
                
        except KeyboardInterrupt:
            print("Interrupted by user")
        except Exception as e:
            print(f"Error in monitoring loop: {e}")
        finally:
            plt.ioff()  # Turn off interactive mode
            plt.close('all')
        
        print("Real-time monitoring stopped")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return False
    
    return True

if __name__ == "__main__":
    main() 