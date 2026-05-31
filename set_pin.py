#!/usr/bin/env python3
"""Set (or change) the owner PIN that unlocks device tools.
Usage: python3 set_pin.py"""
import getpass
from bot import auth

def main():
    print("Set your Kohinoor owner PIN (used to unlock Files / Tasks).")
    p1 = getpass.getpass("New PIN: ")
    if len(p1) < 4:
        print("PIN should be at least 4 characters."); return
    p2 = getpass.getpass("Confirm PIN: ")
    if p1 != p2:
        print("PINs do not match."); return
    auth.set_pin(p1)
    print("✅ PIN saved (stored as a salted hash — the raw PIN is never written to disk).")

if __name__ == "__main__":
    main()
