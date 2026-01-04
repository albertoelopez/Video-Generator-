#!/usr/bin/env python3
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

import uvicorn
from app.api import app

if __name__ == "__main__":
    uvicorn.run("app.api:app", host="0.0.0.0", port=8001, reload=True)
