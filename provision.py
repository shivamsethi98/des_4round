import pandas as pd
import hmac
import hashlib
import json
import os
from dotenv import load_dotenv

# --- Load .env file ---
# This loads your ORACLE_MASTER_SECRET from the .env file
load_dotenv()

# --- Configuration ---
STUDENT_FILE = "students.csv"
ROLL_NUMBER_COLUMN = "Roll Number"
INSTITUTE_DOMAIN = "iith.ac.in"
OUTPUT_FILE = "students.auto.tfvars.json" # Auto-loads into terraform

# --- Get Master Secret ---
MASTER_SECRET = os.environ.get("ORACLE_MASTER_SECRET")
if not MASTER_SECRET:
    print("Error: ORACLE_MASTER_SECRET not found in .env file or environment.")
    print("Please make sure your .env file is correct.")
    exit(1)
MASTER_SECRET = MASTER_SECRET.encode('utf-8')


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

