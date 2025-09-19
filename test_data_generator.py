#!/usr/bin/env python3
"""
Test data generator for Digital Shredder
Creates sample wipe log entries for testing the verification portal
"""

import sqlite3
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

def generate_test_data():
    """Generate sample wipe log data for testing"""
    
    db_path = Path(__file__).parent / "shredder_logs.db"
    
    # Initialize database
    conn = sqlite3.connect(db_path)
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
    
    # Sample data
    devices = [
        ("/dev/sdb", 500 * 1024**3),  # 500GB
        ("/dev/sdc", 1000 * 1024**3), # 1TB
        ("/dev/sdd", 2000 * 1024**3), # 2TB
        ("\\\\?\\E:", 750 * 1024**3), # 750GB (Windows)
        ("\\\\?\\F:", 320 * 1024**3), # 320GB (Windows)
    ]
    
    operators = ["admin", "it_technician", "security_officer", "data_manager"]
    statuses = ["Completed Successfully", "Failed", "In Progress"]
    
    # Generate 15 sample entries
    for i in range(15):
        device_path, size_bytes = random.choice(devices)
        operator = random.choice(operators)
        status = random.choice(statuses)
        
        # Generate realistic timestamps
        days_ago = random.randint(1, 30)
        start_time = datetime.now(timezone.utc) - timedelta(days=days_ago)
        
        # Generate completion times and passes based on status
        if status == "Completed Successfully":
            # Successful wipes take 1-6 hours
            duration_hours = random.uniform(1, 6)
            end_time = start_time + timedelta(hours=duration_hours)
            passes_completed = 3
            error_message = None
        elif status == "Failed":
            # Failed wipes might take 0.5-3 hours before failing
            duration_hours = random.uniform(0.5, 3)
            end_time = start_time + timedelta(hours=duration_hours)
            passes_completed = random.randint(0, 2)
            error_messages = [
                "Permission denied: Insufficient privileges",
                "Device is busy or in use by another process",
                "I/O error: Hardware failure detected",
                "Device disconnected during operation",
                "Insufficient disk space for logging"
            ]
            error_message = random.choice(error_messages)
        else:  # In Progress
            # In progress wipes have no end time yet
            end_time = None
            passes_completed = random.randint(0, 2)
            error_message = None
            
        # Insert the record
        cursor.execute("""
            INSERT INTO wipe_logs 
            (device_path, device_size_bytes, start_time, end_time, status, 
             passes_completed, error_message, operator, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            device_path,
            size_bytes,
            start_time.isoformat(),
            end_time.isoformat() if end_time else None,
            status,
            passes_completed,
            error_message,
            operator,
            start_time.isoformat()
        ))
    
    conn.commit()
    conn.close()
    
    print("✅ Generated 15 sample wipe log entries")
    print(f"📁 Database location: {db_path}")
    print("🌐 You can now test the verification portal!")

if __name__ == "__main__":
    generate_test_data()