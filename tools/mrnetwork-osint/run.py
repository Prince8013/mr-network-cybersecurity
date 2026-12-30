#!/usr/bin/env python3
"""أمر واحد: python3 run.py  →  يفتح الواجهة العربية على 127.0.0.1"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mrnetwork_osint.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
