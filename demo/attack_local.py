#!/usr/bin/env python3
"""Run your differential-cryptanalysis attack against the LOCAL oracle.

Reuses oracle_app/complete_key_recovery.py unchanged, but swaps its
query function so it talks to http://127.0.0.1:8000 with no Cloudflare
credentials (the original file has a real service token hard-coded; never
open it on screen).
"""
import os, sys, tempfile, time, requests

REPO = os.environ.get("DES_REPO", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
URL = os.environ.get("ORACLE_URL", "http://127.0.0.1:8000/api/encrypt")
sys.path.insert(0, os.path.join(REPO, "oracle_app"))

import complete_key_recovery as atk  # noqa: E402

QUERIES = 0

def query_oracle(plaintext_hex):
    global QUERIES
    QUERIES += 1
    r = requests.post(URL, json={"plaintext": plaintext_hex}, timeout=10)
    r.raise_for_status()
    return r.json()["ciphertext"]

atk.query_oracle = query_oracle
atk.ROLL_NUMBER = "local demo oracle"
atk.HEADERS = {"Content-Type": "application/json"}

os.chdir(tempfile.mkdtemp(prefix="des_demo_"))  # key.txt is written here, not in the repo
t0 = time.time()
key = atk.main()
print(f"\nOracle queries used: {QUERIES}   Time: {time.time() - t0:.1f} s")
sys.exit(0 if key else 1)
