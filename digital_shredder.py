#!/usr/bin/env python3
"""
Digital Shredder - Secure Drive Wiping Tool
Implements DoD 5220.22-M standard for secure data destruction
"""

import os
import sys
import time
import sqlite3
import platform
import ctypes
import psutil
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Optional
from tqdm import tqdm


class DigitalShredder:
    def __init__(self):
        self.db_path = Path(__file__).parent / "shredder_logs.db"
        self.init_database()
        
    def init_database(self):
        """Initialize SQLite database for logging wipe operations"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS wipe_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_path TEXT NOT NULL,
                device_size_bytes INTEGER NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT,
                status TEXT NOT NULL,
                passes_completed INTEGER DEFAULT 0,
                error_message TEXT,
                operator TEXT,
                created_at TEXT NOT NULL
            )
        """)
        
        conn.commit()
        conn.close()
        
    def check_admin_privileges(self) -> bool:
        """Check if running with administrator/root privileges"""
        try:
            if platform.system() == "Windows":
                return ctypes.windll.shell32.IsUserAnAdmin() != 0
            else:
                return os.geteuid() == 0
        except Exception:
            return False
            
    def get_available_drives(self) -> List[Dict]:
        """Get all available drives/partitions"""
        drives = []
        
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                
                drive_info = {
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'fstype': partition.fstype,
                    'total_size': usage.total,
                    'used_size': usage.used,
                    'free_size': usage.free,
                    'size_gb': round(usage.total / (1024**3), 2)
                }
                drives.append(drive_info)
            except PermissionError:
                # Skip drives we can't access
                continue
                
        return drives
        
    def display_drives(self, drives: List[Dict]):
        """Display available drives in a formatted table"""
        print("\n" + "="*80)
        print("AVAILABLE DRIVES - DIGITAL SHREDDER")
        print("="*80)
        print(f"{'#':<3} {'Device':<15} {'Mount':<10} {'Type':<8} {'Size (GB)':<12} {'Status'}")
        print("-"*80)
        
        for i, drive in enumerate(drives, 1):
            status = "Ready" if drive['free_size'] > 0 else "Full"
            print(f"{i:<3} {drive['device']:<15} {drive['mountpoint']:<10} "
                  f"{drive['fstype']:<8} {drive['size_gb']:<12.2f} {status}")
                  
        print("-"*80)
        
    def select_drive(self) -> Optional[Dict]:
        """Allow user to select a drive for wiping"""
        drives = self.get_available_drives()
        
        if not drives:
            print("No accessible drives found.")
            return None
            
        self.display_drives(drives)
        
        while True:
            try:
                choice = input(f"\nSelect drive to wipe (1-{len(drives)}) or 'q' to quit: ").strip()
                
                if choice.lower() == 'q':
                    return None
                    
                drive_num = int(choice)
                if 1 <= drive_num <= len(drives):
                    selected_drive = drives[drive_num - 1]
                    
                    # Show warning and confirmation
                    print(f"\n{'='*60}")
                    print("⚠️  CRITICAL WARNING ⚠️")
                    print("="*60)
                    print(f"You are about to PERMANENTLY DESTROY all data on:")
                    print(f"Device: {selected_drive['device']}")
                    print(f"Mount: {selected_drive['mountpoint']}")
                    print(f"Size: {selected_drive['size_gb']} GB")
                    print(f"Type: {selected_drive['fstype']}")
                    print("\nThis action CANNOT be undone!")
                    print("="*60)
                    
                    confirmation = input("\nType 'WIPE' to confirm (case-sensitive): ").strip()
                    
                    if confirmation == 'WIPE':
                        print(f"\nConfirmed. Proceeding to wipe {selected_drive['mountpoint']}...")
                        return selected_drive
                    else:
                        print("Aborted. No action was taken.")
                        return None
                else:
                    print("Invalid selection. Please try again.")
                    
            except ValueError:
                print("Invalid input. Please enter a number or 'q' to quit.")
                
    def get_device_size(self, device_path: str) -> int:
        """Get the size of a device in bytes"""
        try:
            if platform.system() == "Windows":
                # Windows raw device access
                import msvcrt
                handle = msvcrt.get_osfhandle(os.open(device_path, os.O_RDONLY | os.O_BINARY))
                # This is a simplified approach - in production you'd use Windows API
                # For now, we'll use the partition size
                usage = psutil.disk_usage(device_path.rstrip(':') + ':')
                return usage.total
            else:
                # Linux/Unix
                with open(device_path, 'rb') as device:
                    device.seek(0, 2)  # Seek to end
                    return device.tell()
        except Exception as e:
            print(f"Error getting device size: {e}")
            return 0
            
    def log_wipe_operation(self, device_path: str, device_size: int, status: str, 
                          passes_completed: int = 0, error_message: str = None,
                          start_time: str = None, end_time: str = None) -> int:
        """Log wipe operation to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        current_time = datetime.now(timezone.utc).isoformat()
        operator = os.getenv('USER', os.getenv('USERNAME', 'Unknown'))
        
        if not start_time:
            start_time = current_time
            
        cursor.execute("""
            INSERT INTO wipe_logs 
            (device_path, device_size_bytes, start_time, end_time, status, 
             passes_completed, error_message, operator, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (device_path, device_size, start_time, end_time, status, 
              passes_completed, error_message, operator, current_time))
        
        log_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return log_id
        
    def update_wipe_log(self, log_id: int, status: str, passes_completed: int = None,
                       error_message: str = None, end_time: str = None):
        """Update existing wipe log entry"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        update_fields = ["status = ?"]
        params = [status]
        
        if passes_completed is not None:
            update_fields.append("passes_completed = ?")
            params.append(passes_completed)
            
        if error_message is not None:
            update_fields.append("error_message = ?")
            params.append(error_message)
            
        if end_time is not None:
            update_fields.append("end_time = ?")
            params.append(end_time)
            
        params.append(log_id)
        
        cursor.execute(f"""
            UPDATE wipe_logs 
            SET {', '.join(update_fields)}
            WHERE id = ?
        """, params)
        
        conn.commit()
        conn.close()

    def secure_wipe_drive(self, device_path: str) -> bool:
        """
        Securely wipe a drive using DoD 5220.22-M standard
        
        Args:
            device_path: Path to the raw block device
            
        Returns:
            bool: True if successful, False otherwise
        """
        
        # Get device size
        device_size = self.get_device_size(device_path)
        if device_size == 0:
            print(f"Error: Could not determine size of device {device_path}")
            return False
            
        print(f"\nDevice size: {device_size / (1024**3):.2f} GB")
        
        # Start logging
        start_time = datetime.now(timezone.utc).isoformat()
        log_id = self.log_wipe_operation(
            device_path=device_path,
            device_size=device_size,
            status="In Progress",
            start_time=start_time
        )
        
        # Block size for writing (1MB)
        block_size = 1024 * 1024
        total_blocks = (device_size + block_size - 1) // block_size
        
        try:
            # DoD 5220.22-M 3-pass implementation
            passes = [
                ("Pass 1: Writing zeros", b'\x00' * block_size),
                ("Pass 2: Writing ones", b'\xFF' * block_size),
                ("Pass 3: Writing random data", None)  # Random data generated per block
            ]
            
            for pass_num, (pass_name, pattern) in enumerate(passes, 1):
                print(f"\n{pass_name}...")
                
                # Open device for writing
                with open(device_path, 'r+b') as device:
                    with tqdm(total=total_blocks, desc=pass_name, unit='MB') as pbar:
                        for block_num in range(total_blocks):
                            # Calculate block size for this iteration
                            current_block_size = min(block_size, device_size - (block_num * block_size))
                            
                            if current_block_size <= 0:
                                break
                                
                            # Generate pattern for this block
                            if pattern is None:  # Random data pass
                                write_data = bytes(random.getrandbits(8) for _ in range(current_block_size))
                            else:
                                write_data = pattern[:current_block_size]
                            
                            # Write the data
                            device.write(write_data)
                            device.flush()  # Force write to disk
                            
                            pbar.update(1)
                            
                        # Force sync to ensure all data is written
                        os.fsync(device.fileno())
                
                # Update log after each pass
                self.update_wipe_log(log_id, "In Progress", passes_completed=pass_num)
                print(f"✅ {pass_name} completed")
                
            # Success - update final log
            end_time = datetime.now(timezone.utc).isoformat()
            self.update_wipe_log(
                log_id, 
                status="Completed Successfully", 
                passes_completed=3,
                end_time=end_time
            )
            
            print(f"\n🎉 Secure wipe completed successfully!")
            print(f"All 3 passes completed on {device_path}")
            print(f"Operation logged with ID: {log_id}")
            
            return True
            
        except PermissionError as e:
            error_msg = f"Permission denied: {e}. Run as administrator/root."
            print(f"\n❌ Error: {error_msg}")
            self.update_wipe_log(log_id, "Failed", error_message=error_msg, 
                               end_time=datetime.now(timezone.utc).isoformat())
            return False
            
        except Exception as e:
            error_msg = f"Unexpected error during wipe: {e}"
            print(f"\n❌ Error: {error_msg}")
            self.update_wipe_log(log_id, "Failed", error_message=error_msg,
                               end_time=datetime.now(timezone.utc).isoformat())
            return False
            
    def run(self):
        """Main application entry point"""
        print("="*60)
        print("🔥 DIGITAL SHREDDER - Secure Drive Wiper")
        print("="*60)
        print("DoD 5220.22-M Standard Implementation")
        print("⚠️  WARNING: This tool permanently destroys data!")
        print("="*60)
        
        # Check admin privileges
        if not self.check_admin_privileges():
            print("\n❌ ERROR: Administrator privileges required!")
            print("\nThis tool requires administrator permissions to access raw drives.")
            if platform.system() == "Windows":
                print("Please run this script from a terminal with 'Run as Administrator'.")
            else:
                print("Please run this script with 'sudo' or as root user.")
            sys.exit(1)
            
        print("✅ Administrator privileges confirmed")
        
        # Drive selection and wiping loop
        while True:
            selected_drive = self.select_drive()
            
            if selected_drive is None:
                print("\nExiting Digital Shredder. No drives were modified.")
                break
                
            # Perform the secure wipe
            success = self.secure_wipe_drive(selected_drive['device'])
            
            if success:
                print(f"\n✅ Successfully wiped {selected_drive['device']}")
            else:
                print(f"\n❌ Failed to wipe {selected_drive['device']}")
                
            # Ask if user wants to wipe another drive
            another = input("\nWipe another drive? (y/n): ").strip().lower()
            if another != 'y':
                break
                
        print("\nDigital Shredder session ended.")


def main():
    """Main entry point"""
    try:
        shredder = DigitalShredder()
        shredder.run()
    except KeyboardInterrupt:
        print("\n\n🛑 Operation cancelled by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()