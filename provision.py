#!/usr/bin/env python3
"""
Student Provisioning Script for DES Oracle Assignment

This script:
1. Generates unique ORACLE_KEY for each student (deterministic from email)
2. Creates unique Cloudflare Service Tokens (idempotent - reuses existing)
3. Saves credentials to student_cf_credentials.json
4. Optionally emails credentials to students
5. Updates students.auto.tfvars.json for Terraform

Usage:
    python provision.py generate              # Generate tokens only
    python provision.py send-emails           # Send emails only
    python provision.py generate send-emails  # Do both
"""

import pandas as pd
import hmac
import hashlib
import json
import os
import sys
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from datetime import datetime
from typing import Dict, Optional, Tuple
import time

# --- Load .env file ---
load_dotenv()

# --- Configuration ---
STUDENT_FILE = "students.csv"
ROLL_NUMBER_COLUMN = "Roll Number"
INSTITUTE_DOMAIN = "iith.ac.in"
TERRAFORM_OUTPUT_FILE = "students.auto.tfvars.json"
CF_CREDENTIALS_FILE = "student_cf_credentials.json"

# Rate limiting configuration
RATE_LIMIT_PER_DAY = 256  # 256 requests per day per student

# --- Get Secrets from Environment ---
MASTER_SECRET = os.environ.get("ORACLE_MASTER_SECRET")
CF_ACCOUNT_ID = os.environ.get("CF_ACCOUNT_ID")
CF_API_TOKEN = os.environ.get("CF_API_TOKEN")
CF_APPLICATION_ID = os.environ.get("CF_APPLICATION_ID")

# Email configuration (optional)
SMTP_SERVER = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SENDER_EMAIL = os.environ.get("SENDER_EMAIL")
SENDER_PASSWORD = os.environ.get("SENDER_PASSWORD")

# Validation
if not MASTER_SECRET:
    print("❌ Error: ORACLE_MASTER_SECRET not found in .env file")
    sys.exit(1)

if not all([CF_ACCOUNT_ID, CF_API_TOKEN, CF_APPLICATION_ID]):
    print("❌ Error: Missing Cloudflare credentials in .env file")
    print("   Required: CF_ACCOUNT_ID, CF_API_TOKEN, CF_APPLICATION_ID")
    sys.exit(1)

MASTER_SECRET = MASTER_SECRET.encode('utf-8')

# --- Cloudflare API Setup ---
CF_HEADERS = {
    "Authorization": f"Bearer {CF_API_TOKEN}",
    "Content-Type": "application/json"
}
CF_BASE_URL = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/access"


# --- Main Logic ---
try:
    df = pd.read_csv(STUDENT_FILE)
except FileNotFoundError:
    print(f"Error: {STUDENT_FILE} not found.")
    exit(1)
except Exception as e:
    print(f"Error reading CSV file: {e}")
    exit(1)

if ROLL_NUMBER_COLUMN not in df.columns:
    print(f"Error: CSV file must have a '{ROLL_NUMBER_COLUMN}' column.")
    print(f"Found columns: {list(df.columns)}")
    print(f"Please update the 'ROLL_NUMBER_COLUMN' variable in this script.")
    exit(1)

student_configs = {}
print(f"Generating configs for {len(df)} students...")

for index, row in df.iterrows():
    roll_number = str(row[ROLL_NUMBER_COLUMN]).strip().lower()
    if not roll_number:
        print(f"Skipping empty roll number in row {index}")
        continue
    
    email = f"{roll_number}@{INSTITUTE_DOMAIN}"
    username = roll_number # This is the key for our map (e.g., "cs22btech11004")
    
    student_key = hmac.new(MASTER_SECRET, email.encode('utf-8'), hashlib.sha256).hexdigest()
    oracle_key = student_key[:14].upper()  # 14 hex characters = 56 bits
    
    # We now create a simpler object, with no subdomain
    student_configs[username] = {
        "email": email,
        "key": oracle_key
    }

with open(OUTPUT_FILE, 'w') as f:
    json.dump({"students": student_configs}, f, indent=2)

print(f"\nSuccessfully generated {OUTPUT_FILE} for {len(student_configs)} students.")
if student_configs:
    # Get the last username for example
    example_username = list(student_configs.keys())[-1]
    print(f"Example for '{example_username}':")
    print(f"  Email: {student_configs[example_username]['email']}")
    print(f"  Key: ...{student_configs[example_username]['key'][-4:]}")
else:
    print("No students found in CSV. Exiting.")
    exit(0)


# --- [START] NEW SECTION: Generate Cloudflare Service Tokens ---

print("\nStarting Cloudflare Service Token generation...")

# 1. Load Cloudflare credentials from .env
CF_API_TOKEN = os.environ.get("CF_API_TOKEN")
CF_ACCOUNT_ID = os.environ.get("CF_ACCOUNT_ID")
CF_APP_UID = os.environ.get("CF_APP_UID")

if not all([CF_API_TOKEN, CF_ACCOUNT_ID, CF_APP_UID]):
    print("\nError: Cloudflare API credentials (CF_API_TOKEN, CF_ACCOUNT_ID, CF_APP_UID) not found in .env file.")
    print("Skipping token generation. Please update your .env file.")
    exit(1)

# 2. Prepare for API calls
cf_url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/access/applications/{CF_APP_UID}/service_tokens"
cf_headers = {
    "Authorization": f"Bearer {CF_API_TOKEN}",
    "Content-Type": "application/json"
}

student_cf_tokens = {}
created_count = 0
TOKEN_OUTPUT_FILE = "student_cf_credentials.json"

print(f"Connecting to Cloudflare API to create {len(student_configs)} tokens...")

# 3. Loop through students and create tokens
for username in student_configs.keys():
    token_name = f"Token for {username}"
    
    api_payload = {
        "name": token_name
        # "duration": "4380h" # Optional: 6-month duration
    }
    
    try:
        print(f"  Creating token for {username}...")
        response = requests.post(cf_url, headers=cf_headers, json=api_payload, timeout=10)
        
        response.raise_for_status() # Raise an error for bad responses (4xx, 5xx)
        
        token_data = response.json()
        
        if token_data.get("success"):
            result = token_data["result"]
            student_cf_tokens[username] = {
                "name": result["name"],
                "client_id": result["client_id"],
                "client_secret": result["client_secret"] # This is only shown ONCE!
            }
            created_count += 1
            print(f"  ✓ Success: Created token for {username}")
        else:
            errors = token_data.get('errors', 'Unknown error')
            print(f"  ✗ FAILED for {username}: {errors}")

    except requests.exceptions.HTTPError as e:
        print(f"  ✗ HTTP Error for {username}: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        print(f"  ✗ Connection Error for {username}: {e}")

# 4. Save the new credentials to a file
with open(TOKEN_OUTPUT_FILE, 'w') as f:
    json.dump(student_cf_tokens, f, indent=2)

print(f"\nSuccessfully created {created_count} Cloudflare service tokens.")
print(f"Credentials saved to {TOKEN_OUTPUT_FILE}.")
print("\n!!! ACTION REQUIRED !!!")
print("1. Distribute the new credentials from student_cf_credentials.json to each student.")
print("2. Update your Cloudflare Access Policy to accept ALL the new client_id's.")

# --- [END] NEW SECTION ---