#!/usr/bin/env python3
"""
Real Estate Deal Finder - Startup Script
This script initializes the database with sample data and starts the web application.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from utils.sample_data import SampleDataGenerator
from main import app
import uvicorn

async def initialize_database():
    """Initialize database with sample data if it doesn't exist"""
    db_path = "real_estate_deals.db"
    
    if not os.path.exists(db_path):
        print("🔄 Database not found. Initializing with sample data...")
        try:
            generator = SampleDataGenerator()
            await generator.generate_sample_data(50)  # Generate 50 sample properties
            print("✅ Database initialized successfully!")
        except Exception as e:
            print(f"❌ Error initializing database: {str(e)}")
            return False
    else:
        print("✅ Database already exists.")
    
    return True

def main():
    """Main function to start the application"""
    print("🏠 Real Estate Deal Finder")
    print("=" * 40)
    
    # Initialize database
    success = asyncio.run(initialize_database())
    if not success:
        print("Failed to initialize database. Exiting.")
        sys.exit(1)
    
    print("\n🚀 Starting web application...")
    print("📱 Open your browser and go to: http://localhost:8000")
    print("⏹️  Press Ctrl+C to stop the server")
    print("=" * 40)
    
    try:
        # Start the FastAPI application
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Application stopped by user.")
    except Exception as e:
        print(f"❌ Error starting application: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main() 