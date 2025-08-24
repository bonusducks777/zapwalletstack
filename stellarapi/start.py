#!/usr/bin/env python3
"""
Stellar Payment Terminal API Server
Start script for the FastAPI application
"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8001,  # Different port from TRON API
        reload=True,
        log_level="info"
    )
