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


# --- Helper Functions ---

def generate_oracle_key(email: str) -> str:
    """Generate deterministic ORACLE_KEY from student email."""
    student_key = hmac.new(MASTER_SECRET, email.encode('utf-8'), hashlib.sha256).hexdigest()
    return student_key[:14].upper()  # 14 hex characters = 56 bits


def load_existing_credentials() -> Dict:
    """Load existing CF credentials if they exist."""
    if os.path.exists(CF_CREDENTIALS_FILE):
        try:
            with open(CF_CREDENTIALS_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️  Warning: Could not load {CF_CREDENTIALS_FILE}: {e}")
            return {}
    return {}


def save_credentials(credentials: Dict):
    """Save credentials to JSON file."""
    with open(CF_CREDENTIALS_FILE, 'w') as f:
        json.dump(credentials, f, indent=2)
    print(f"💾 Saved credentials to {CF_CREDENTIALS_FILE}")


def create_cf_service_token(roll_number: str) -> Optional[Tuple[str, str, str]]:
    """
    Create a Cloudflare Service Token.
    
    Args:
        roll_number: Student roll number (e.g., cs22btech11004)
    
    Returns:
        Tuple of (token_id, client_id, client_secret) or None on failure
    """
    url = f"{CF_BASE_URL}/service_tokens"
    payload = {
        "name": f"student-{roll_number}",
        "duration": "8760h"  # 1 year
    }
    
    try:
        response = requests.post(url, headers=CF_HEADERS, json=payload, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        if result.get("success"):
            token_data = result["result"]
            return (
                token_data["id"],
                token_data["client_id"],
                token_data["client_secret"]
            )
        else:
            errors = result.get("errors", [])
            print(f"  ✗ CF API error for {roll_number}: {errors}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"  ✗ Network error creating token for {roll_number}: {e}")
        return None
    except Exception as e:
        print(f"  ✗ Unexpected error for {roll_number}: {e}")
        return None


def send_credential_email(student_email: str, roll_number: str, 
                         client_id: str, client_secret: str) -> bool:
    """
    Send credentials to student via email.
    
    Args:
        student_email: Student's email address
        roll_number: Student roll number
        client_id: Cloudflare service token client ID
        client_secret: Cloudflare service token client secret
    
    Returns:
        True if email sent successfully, False otherwise
    """
    if not all([SENDER_EMAIL, SENDER_PASSWORD]):
        print(f"  ⚠️  Email not configured (skipping {student_email})")
        return False
    
    try:
        # Create message
        msg = MIMEMultipart('alternative')
        msg['From'] = SENDER_EMAIL
        msg['To'] = student_email
        msg['Subject'] = "DES Cryptanalysis Assignment - Your Access Credentials"
        
        # Email body
        text_body = f"""
Dear Student ({roll_number}),

Welcome to the DES Cryptanalysis Assignment!

Your unique access credentials are below. Keep them secure and private.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔐 CLOUDFLARE ACCESS CREDENTIALS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CF-Access-Client-Id: {client_id}
CF-Access-Client-Secret: {client_secret}

⚠️ IMPORTANT: Keep these credentials private and secure!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 YOUR ORACLE ENDPOINT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Oracle URL: https://des-oracle.bombaykettle.org/{roll_number}/api/encrypt

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📝 HOW TO USE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Add these headers to all your requests:
   
   HEADERS = {{
       'CF-Access-Client-Id': '{client_id}',
       'CF-Access-Client-Secret': '{client_secret}',
       'Content-Type': 'application/json'
   }}

2. Query your oracle:
   
   import requests
   
   url = "https://des-oracle.bombaykettle.org/{roll_number}/api/encrypt"
   payload = {{'plaintext': 'FEDCBA9876543210'}}  # 16 hex chars
   
   response = requests.post(url, headers=HEADERS, json=payload)
   result = response.json()
   print(result['ciphertext'])

3. Rate Limit: You have {RATE_LIMIT_PER_DAY} queries per 24 hours
   Use them wisely for your cryptanalysis attack!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️ SECURITY NOTES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

• DO NOT share your credentials with anyone
• These tokens are unique to you and rate-limited
• Abuse will result in token revocation
• The oracle contains a secret key - your goal is to recover it!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Good luck with your cryptanalysis!

Best regards,
Your Instructor
"""
        
        # Attach text body
        msg.attach(MIMEText(text_body, 'plain'))
        
        # Send email
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)
        
        print(f"  ✓ Email sent to {student_email}")
        return True
        
    except Exception as e:
        print(f"  ✗ Failed to send email to {student_email}: {e}")
        return False


# --- Main Functions ---

def generate_tokens():
    """Generate Cloudflare tokens for all students (idempotent)."""
    print("\n" + "="*70)
    print("🔧 STEP 1: GENERATING CLOUDFLARE SERVICE TOKENS")
    print("="*70 + "\n")
    
    # Load CSV
    try:
        df = pd.read_csv(STUDENT_FILE)
    except FileNotFoundError:
        print(f"❌ Error: {STUDENT_FILE} not found.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error reading CSV file: {e}")
        sys.exit(1)
    
    if ROLL_NUMBER_COLUMN not in df.columns:
        print(f"❌ Error: CSV file must have a '{ROLL_NUMBER_COLUMN}' column.")
        print(f"Found columns: {list(df.columns)}")
        sys.exit(1)
    
    # Load existing credentials
    existing_creds = load_existing_credentials()
    
    # Process each student
    student_configs = {}
    new_tokens_count = 0
    reused_tokens_count = 0
    
    print(f"📊 Processing {len(df)} students from {STUDENT_FILE}...\n")
    
    for index, row in df.iterrows():
        roll_number = str(row[ROLL_NUMBER_COLUMN]).strip().lower()
        if not roll_number:
            print(f"⚠️  Skipping empty roll number in row {index}")
            continue
        
        email = f"{roll_number}@{INSTITUTE_DOMAIN}"
        oracle_key = generate_oracle_key(email)
        
        print(f"[{index + 1}/{len(df)}] {roll_number}")
        
        # Check if token already exists
        if roll_number in existing_creds and "cf_client_id" in existing_creds[roll_number]:
            print(f"  ✓ Reusing existing CF token")
            student_configs[roll_number] = existing_creds[roll_number]
            reused_tokens_count += 1
        else:
            # Create new token
            print(f"  → Creating new CF token...")
            token_result = create_cf_service_token(roll_number)
            
            if token_result:
                token_id, client_id, client_secret = token_result
                student_configs[roll_number] = {
                    "email": email,
                    "oracle_key": oracle_key,
                    "cf_token_id": token_id,
                    "cf_client_id": client_id,
                    "cf_client_secret": client_secret,
                    "cf_token_name": f"student-{roll_number}",
                    "created_at": datetime.now().isoformat(),
                    "status": "active",
                    "rate_limit_per_day": RATE_LIMIT_PER_DAY
                }
                print(f"  ✓ Created new CF token")
                new_tokens_count += 1
                
                # Rate limit API calls
                time.sleep(0.5)
            else:
                print(f"  ✗ FAILED to create token")
                continue
    
    # Save credentials
    save_credentials(student_configs)
    
    # Update Terraform config (only email and oracle_key, NO CF tokens)
    terraform_config = {
        roll_number: {
            "email": creds["email"],
            "key": creds["oracle_key"]
        }
        for roll_number, creds in student_configs.items()
    }
    
    with open(TERRAFORM_OUTPUT_FILE, 'w') as f:
        json.dump({"students": terraform_config}, f, indent=2)
    print(f"💾 Updated {TERRAFORM_OUTPUT_FILE} for Terraform")
    
    # Summary
    print("\n" + "="*70)
    print("📋 GENERATION SUMMARY")
    print("="*70)
    print(f"Total students: {len(student_configs)}")
    print(f"New tokens created: {new_tokens_count}")
    print(f"Existing tokens reused: {reused_tokens_count}")
    print(f"Rate limit per student: {RATE_LIMIT_PER_DAY} queries/day")
    print("="*70 + "\n")
    
    return student_configs


def send_emails():
    """Send credential emails to all students."""
    print("\n" + "="*70)
    print("📧 STEP 2: SENDING CREDENTIAL EMAILS")
    print("="*70 + "\n")
    
    # Check email configuration
    if not all([SENDER_EMAIL, SENDER_PASSWORD]):
        print("❌ Email not configured in .env file")
        print("   Required: SENDER_EMAIL, SENDER_PASSWORD")
        print("   Skipping email step.")
        return
    
    # Load credentials
    credentials = load_existing_credentials()
    
    if not credentials:
        print("❌ No credentials found. Run 'python provision.py generate' first.")
        sys.exit(1)
    
    print(f"📊 Found {len(credentials)} students to email\n")
    
    # Confirm before sending
    print(f"⚠️  About to send {len(credentials)} emails to students.")
    confirm = input("Continue? (yes/no): ").strip().lower()
    
    if confirm not in ['yes', 'y']:
        print("❌ Email sending cancelled.")
        return
    
    # Send emails
    sent_count = 0
    failed_count = 0
    
    for roll_number, creds in credentials.items():
        email = creds.get("email")
        client_id = creds.get("cf_client_id")
        client_secret = creds.get("cf_client_secret")
        
        if not all([email, client_id, client_secret]):
            print(f"⚠️  Skipping {roll_number}: incomplete credentials")
            failed_count += 1
            continue
        
        print(f"Sending to {roll_number} ({email})...")
        
        if send_credential_email(email, roll_number, client_id, client_secret):
            sent_count += 1
        else:
            failed_count += 1
        
        # Rate limit emails
        time.sleep(1)
    
    # Summary
    print("\n" + "="*70)
    print("📧 EMAIL SUMMARY")
    print("="*70)
    print(f"Emails sent successfully: {sent_count}")
    print(f"Failed: {failed_count}")
    print("="*70 + "\n")


def show_usage():
    """Show usage instructions."""
    print("""
╔════════════════════════════════════════════════════════════════════╗
║           DES ORACLE STUDENT PROVISIONING SYSTEM                   ║
╚════════════════════════════════════════════════════════════════════╝

Usage:
    python provision.py <command> [<command> ...]

Commands:
    generate        Generate/update Cloudflare service tokens
                    (idempotent - safe to run multiple times)
    
    send-emails     Send credentials via email to all students
    
    all             Run both: generate + send-emails

Examples:
    # Generate tokens only (safe, idempotent)
    python provision.py generate
    
    # Send emails only (asks for confirmation)
    python provision.py send-emails
    
    # Do everything
    python provision.py all
    
    # Or chain commands
    python provision.py generate send-emails

Files Created:
    • students.auto.tfvars.json  - Terraform config (ORACLE_KEYs only)
    • student_cf_credentials.json - CF tokens + credentials (gitignored)

═══════════════════════════════════════════════════════════════════════
""")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        show_usage()
        sys.exit(1)
    
    commands = sys.argv[1:]
    
    # Handle 'all' command
    if 'all' in commands:
        commands = ['generate', 'send-emails']
    
    # Execute commands in order
    for command in commands:
        if command == 'generate':
            generate_tokens()
        elif command == 'send-emails':
            send_emails()
        else:
            print(f"❌ Unknown command: {command}")
            show_usage()
            sys.exit(1)
    
    print("\n✅ All done!\n")


if __name__ == "__main__":
    main()
