import os
import sys

# Add backend/ to Python path so "app" package can be imported in tests
BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # backend/
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
