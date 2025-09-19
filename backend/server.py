from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
import sqlite3
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# SQLite database path - same as the standalone shredder
DB_PATH = ROOT_DIR.parent / "shredder_logs.db"

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class WipeLog(BaseModel):
    id: int
    device_path: str
    device_size_bytes: int
    device_size_gb: float
    start_time: str
    end_time: Optional[str]
    status: str
    passes_completed: int
    error_message: Optional[str]
    operator: str
    created_at: str
    duration_minutes: Optional[float]

class WipeLogSummary(BaseModel):
    total_wipes: int
    successful_wipes: int
    failed_wipes: int
    in_progress_wipes: int
    total_data_wiped_gb: float

# Database helper functions
def get_db_connection():
    """Get SQLite database connection"""
    return sqlite3.connect(DB_PATH)

def init_database():
    """Initialize SQLite database if it doesn't exist"""
    conn = get_db_connection()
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

# Initialize database on startup
init_database()

# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "Digital Shredder Verification Portal API"}

@api_router.get("/wipe-logs", response_model=List[WipeLog])
async def get_wipe_logs(limit: int = 100, status: Optional[str] = None):
    """Get wipe operation logs with optional filtering"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT id, device_path, device_size_bytes, start_time, end_time, 
               status, passes_completed, error_message, operator, created_at
        FROM wipe_logs
    """
    params = []
    
    if status:
        query += " WHERE status = ?"
        params.append(status)
    
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    wipe_logs = []
    for row in rows:
        # Calculate duration if both start and end times exist
        duration_minutes = None
        if row[4]:  # end_time exists
            try:
                start = datetime.fromisoformat(row[3].replace('Z', '+00:00'))
                end = datetime.fromisoformat(row[4].replace('Z', '+00:00'))
                duration_minutes = (end - start).total_seconds() / 60
            except:
                pass
                
        wipe_log = WipeLog(
            id=row[0],
            device_path=row[1],
            device_size_bytes=row[2],
            device_size_gb=round(row[2] / (1024**3), 2),
            start_time=row[3],
            end_time=row[4],
            status=row[5],
            passes_completed=row[6],
            error_message=row[7],
            operator=row[8],
            created_at=row[9],
            duration_minutes=duration_minutes
        )
        wipe_logs.append(wipe_log)
    
    return wipe_logs

@api_router.get("/wipe-logs/{log_id}", response_model=WipeLog)
async def get_wipe_log(log_id: int):
    """Get specific wipe log by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, device_path, device_size_bytes, start_time, end_time, 
               status, passes_completed, error_message, operator, created_at
        FROM wipe_logs WHERE id = ?
    """, (log_id,))
    
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Wipe log not found")
    
    # Calculate duration if both start and end times exist
    duration_minutes = None
    if row[4]:  # end_time exists
        try:
            start = datetime.fromisoformat(row[3].replace('Z', '+00:00'))
            end = datetime.fromisoformat(row[4].replace('Z', '+00:00'))
            duration_minutes = (end - start).total_seconds() / 60
        except:
            pass
    
    return WipeLog(
        id=row[0],
        device_path=row[1],
        device_size_bytes=row[2],
        device_size_gb=round(row[2] / (1024**3), 2),
        start_time=row[3],
        end_time=row[4],
        status=row[5],
        passes_completed=row[6],
        error_message=row[7],
        operator=row[8],
        created_at=row[9],
        duration_minutes=duration_minutes
    )

@api_router.get("/wipe-summary", response_model=WipeLogSummary)
async def get_wipe_summary():
    """Get summary statistics of wipe operations"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get overall statistics
    cursor.execute("""
        SELECT 
            COUNT(*) as total_wipes,
            SUM(CASE WHEN status = 'Completed Successfully' THEN 1 ELSE 0 END) as successful_wipes,
            SUM(CASE WHEN status = 'Failed' THEN 1 ELSE 0 END) as failed_wipes,
            SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END) as in_progress_wipes,
            SUM(device_size_bytes) as total_bytes_wiped
        FROM wipe_logs
        WHERE status = 'Completed Successfully'
    """)
    
    row = cursor.fetchone()
    conn.close()
    
    total_data_wiped_gb = 0
    if row[4]:
        total_data_wiped_gb = round(row[4] / (1024**3), 2)
    
    return WipeLogSummary(
        total_wipes=row[0] or 0,
        successful_wipes=row[1] or 0,
        failed_wipes=row[2] or 0,
        in_progress_wipes=row[3] or 0,
        total_data_wiped_gb=total_data_wiped_gb
    )

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# No cleanup needed for SQLite connections as they're closed after each request
