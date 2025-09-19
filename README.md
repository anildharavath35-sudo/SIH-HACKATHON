# Digital Shredder - Secure Drive Wiping System

A comprehensive system for securely wiping storage drives according to DoD 5220.22-M standards, with a web-based verification portal for audit trails.

## System Overview

The Digital Shredder consists of two main components:

1. **Standalone Python Application** (`digital_shredder.py`) - The core wiping engine
2. **Web Verification Portal** - React frontend with FastAPI backend for viewing wipe logs

## 🔥 Core Wiping Engine

### Features

- **DoD 5220.22-M Compliance**: 3-pass secure wiping standard
  - Pass 1: Overwrite with zeros
  - Pass 2: Overwrite with ones  
  - Pass 3: Overwrite with random data
- **Administrator Privilege Checking**: Ensures proper permissions before execution
- **Drive Selection Interface**: Interactive CLI for selecting target drives
- **Progress Reporting**: Real-time progress bars for each pass using tqdm
- **Comprehensive Logging**: SQLite database logging of all operations
- **Cross-Platform Support**: Windows and Linux/Unix systems

### Prerequisites

- **Administrator/Root Privileges**: Required for raw drive access
- **Python 3.7+**
- **Dependencies**: `tqdm`, `psutil`

### Installation

```bash
# Install dependencies for the standalone script
pip install -r requirements_shredder.txt
```

### Usage

```bash
# Run the Digital Shredder (requires admin privileges)
sudo python digital_shredder.py  # Linux/Mac
# OR run as Administrator on Windows
python digital_shredder.py
```

### Safety Features

- **Permission Verification**: Automatically checks for admin privileges at startup
- **Interactive Confirmation**: Requires typing 'WIPE' to confirm destructive operations
- **Detailed Warnings**: Clear warnings about permanent data destruction
- **Operation Logging**: All operations logged with timestamps and outcomes

## 🌐 Web Verification Portal

### Features

- **Real-time Dashboard**: View all wipe operations and their status
- **Summary Statistics**: Total wipes, success rates, data volumes processed
- **Detailed Logs**: Complete audit trail with timestamps, operators, and error details
- **Status Filtering**: Filter logs by completion status
- **Responsive Design**: Works on desktop and mobile devices

### API Endpoints

- `GET /api/wipe-logs` - Get all wipe logs with optional status filtering
- `GET /api/wipe-logs/{id}` - Get specific wipe log by ID
- `GET /api/wipe-summary` - Get summary statistics

### Running the Web Portal

```bash
# Backend (runs on port 8001)
sudo supervisorctl restart backend

# Frontend (runs on port 3000)  
sudo supervisorctl restart frontend

# Check status
sudo supervisorctl status
```

## 📊 Database Schema

The system uses SQLite for persistent logging:

```sql
CREATE TABLE wipe_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_path TEXT NOT NULL,           -- e.g., "/dev/sdb", "\\.\E:"
    device_size_bytes INTEGER NOT NULL,  -- Device size in bytes
    start_time TEXT NOT NULL,            -- ISO format timestamp
    end_time TEXT,                       -- ISO format timestamp (NULL if in progress)
    status TEXT NOT NULL,                -- "Completed Successfully", "Failed", "In Progress"
    passes_completed INTEGER DEFAULT 0,  -- Number of DoD passes completed (0-3)
    error_message TEXT,                  -- Error details if failed
    operator TEXT,                       -- Username of operator
    created_at TEXT NOT NULL             -- Record creation timestamp
);
```

## 🧪 Testing

### Generate Test Data

```bash
# Create sample wipe log entries for testing the web portal
python test_data_generator.py
```

### Virtual Drive Testing

For safe testing, create virtual drives:

**Linux:**
```bash
# Create a 1GB virtual drive
dd if=/dev/zero of=test_drive.img bs=1M count=1024
sudo losetup /dev/loop0 test_drive.img
```

**Windows:**
```powershell
# Use Disk Management to create VHD files for testing
```

## 🔒 Security Considerations

- **Privilege Requirements**: The tool requires administrator/root privileges for raw drive access
- **Destructive Operations**: All wipe operations are irreversible
- **Audit Trail**: Complete logging ensures accountability
- **Cross-Platform**: Handles Windows and Unix-style device paths

## 📁 File Structure

```
/app/
├── digital_shredder.py          # Standalone wiping application
├── requirements_shredder.txt    # Python dependencies for shredder
├── test_data_generator.py       # Test data generator
├── shredder_logs.db            # SQLite database (created at runtime)
├── backend/
│   ├── server.py               # FastAPI backend for web portal
│   └── requirements.txt        # Backend dependencies
└── frontend/
    └── src/
        └── App.js              # React frontend for verification portal
```

## 🚀 Quick Start

1. **Install Dependencies**:
   ```bash
   pip install -r requirements_shredder.txt
   ```

2. **Generate Test Data** (optional):
   ```bash
   python test_data_generator.py
   ```

3. **Start Web Services**:
   ```bash
   sudo supervisorctl restart all
   ```

4. **Run Digital Shredder** (with admin privileges):
   ```bash
   sudo python digital_shredder.py
   ```

5. **View Results**: Open the web portal to see wipe verification logs

## ⚠️ Warnings

- **PERMANENT DATA DESTRUCTION**: All wipe operations permanently destroy data
- **ADMIN PRIVILEGES REQUIRED**: Must run with elevated permissions
- **VIRTUAL TESTING RECOMMENDED**: Test on virtual drives before production use
- **BACKUP IMPORTANT DATA**: Ensure all important data is backed up before wiping

## 🤝 Contributing

This is a specialized tool for secure data destruction. Please ensure proper testing in safe environments before any production use.
