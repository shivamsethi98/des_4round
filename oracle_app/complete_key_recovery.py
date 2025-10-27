"""
Complete Differential Cryptanalysis Attack on Oracle
Recovers the 56-bit key from the assigned 4-round DES oracle

Usage: python oracle_key_recovery.py
"""
import random
import requests
from collections import Counter
from custom_DES import (
    to_bin, permute, E, P, WEAK_S_BOXES, generate_subkeys, des_encrypt, PC1, PC2, SHIFT_SCHEDULE
)
from itertools import product

# Oracle Configuration
BASE_URL = "https://des-oracle.bombaykettle.org"
ROLL_NUMBER = "cs24mtech12001"
CF_CLIENT_ID = 'a1f53e3bb27056c0899ea0f905870436.access'
CF_CLIENT_SECRET = '2487d833bf7c03af6d3ab6fcb7c518aa66a4a09e90da595378451537fd89ab9b'

HEADERS = {
    'CF-Access-Client-Id': CF_CLIENT_ID,
    'CF-Access-Client-Secret': CF_CLIENT_SECRET,
    'Content-Type': 'application/json'
}

# Create inverse P permutation
P_INV = [0] * 32
for i, p in enumerate(P):
    P_INV[p - 1] = i

def query_oracle(plaintext_hex):
    """Query the oracle with a plaintext and get ciphertext"""
    url = f"{BASE_URL}/{ROLL_NUMBER}/api/encrypt"
    payload = {'plaintext': plaintext_hex}
    
    try:
        response = requests.post(url, headers=HEADERS, json=payload, timeout=15)
        response.raise_for_status()
        result = response.json()
        return result.get('ciphertext', '').upper()
    except Exception as e:
        print(f"Error querying oracle: {e}")
        return None

def generate_differential_pairs(num_pairs=25):
    """
    Generate plaintext pairs with differential P' = 0x2000000000000000
    and query the oracle for ciphertexts
    """
    print(f"\n{'='*70}")
    print(f"PHASE 1: Generating {num_pairs} Differential Pairs")
    print(f"{'='*70}")
    print(f"Using characteristic: P' = 0x2000000000000000")
    print(f"Querying oracle at: {BASE_URL}/{ROLL_NUMBER}")
    
    plaintext_diff = int('2000000000000000', 16)
    pairs = []
    
    for i in range(num_pairs):
        # Generate random plaintext
        P = random.randint(0, 2**64 - 1)
        P_star = P ^ plaintext_diff
        
        # Convert to hex
        P_hex = hex(P)[2:].upper().zfill(16)
        P_star_hex = hex(P_star)[2:].upper().zfill(16)
        
        # Query oracle
        print(f"  Pair {i+1}/{num_pairs}: Querying...")
        T_hex = query_oracle(P_hex)
        T_star_hex = query_oracle(P_star_hex)
        
        if T_hex and T_star_hex:
            # Convert to binary
            P_bin = list(to_bin(P, 64))
            P_star_bin = list(to_bin(P_star, 64))
            T_bin = list(to_bin(int(T_hex, 16), 64))
            T_star_bin = list(to_bin(int(T_star_hex, 16), 64))
            
            pairs.append({
                'P': P_bin,
                'P_star': P_star_bin,
                'T': T_bin,
                'T_star': T_star_bin,
                'P_hex': P_hex,
                'T_hex': T_hex
            })
            print(f"    ✓ P: {P_hex} → T: {T_hex}")
        else:
            print(f"    ✗ Failed to get valid response")
    
    print(f"\n✓ Successfully collected {len(pairs)} pairs")
    return pairs

def recover_k4_subkeys(pairs):
    """
    Recover K4 subkeys for S2-S8 using differential cryptanalysis
    
    Book's approach:
    - D' = a' ⊕ B' ⊕ T'_L = 0 ⊕ B' ⊕ T'_L (since a' = 0)
    - For S2-S8: B' bits are 0, so D'[S2-S8] = T'_L[corresponding positions]
    - We know input pair (d, d*) from ciphertext (T_L, T*_L) - NOTE: This is confusing!
    
    CRITICAL CORRECTION from book:
    - The ciphertext is T = (T_L, T_R) which after 4 rounds = (R4, L4)
    - Input to F-function in round 4 is the RIGHT half before swap = T_R = L4
    - So d = T_R (not T_L!)
    
    Wait, let me re-read the book notation...
    Book says: "Input to F-function (Round 4): The input d is the left half before 
    the (non-existent) final swap, which is T_L"
    
    This means in book's notation: T = (T_L, T_R) where T_L is what goes to F-function
    But in our code: T = (R4, L4) where L4 (right 32 bits) goes to F-function
    
    So: T_L (book) = L4 (our code) = T[32:64]
        T_R (book) = R4 (our code) = T[0:32]
    """
    print(f"\n{'='*70}")
    print("PHASE 2: Recovering K4 Subkeys (42 bits)")
    print(f"{'='*70}")
    print("Using deterministic approach from book:")
    print("  D' = B' ⊕ T'_L, and B'[S2-S8] = 0")
    print("  Therefore: D'[S2-S8] = T'_L[corresponding bits]")
    
    recovered_subkeys = {}
    
    # For each S-box (S2-S8, skip S1)
    for sbox_idx in range(1, 8):
        print(f"\n--- S-box S{sbox_idx + 1} ---")
        
        key_counts = Counter()
        
        for pair in pairs:
            # CRITICAL: Match book notation
            # Book: T = (T_L, T_R) where T_L goes to F-function
            # Our code: T = (R4, L4) where L4 goes to F-function
            # Therefore: book's T_L = our T[32:64], book's T_R = our T[0:32]
            
            T_L = pair['T'][32:]      # Input to F-function (book's d)
            T_L_star = pair['T_star'][32:]
            T_R = pair['T'][0:32]     # Output of round 4
            T_R_star = pair['T_star'][0:32]
            
            # Compute T'_R (book calls this T'_L, the left half output)
            T_R_prime = [str(int(T_R[i]) ^ int(T_R_star[i])) for i in range(32)]
            
            # Extract expected S-box output XOR
            # After P permutation, S-box i's 4 output bits go to specific positions
            # We need to reverse P to find them
            T_R_prime_before_P = permute(T_R_prime, [P_INV[i] + 1 for i in range(32)])
            
            # S-box output is at positions [sbox_idx*4 : sbox_idx*4+4]
            expected_output_xor = T_R_prime_before_P[sbox_idx * 4:(sbox_idx + 1) * 4]
            
            # Expand T_L (input to F-function) using E table
            T_L_expanded = permute(T_L, E)
            T_L_star_expanded = permute(T_L_star, E)
            
            # Extract 6-bit inputs for this S-box
            SE_d = T_L_expanded[sbox_idx * 6:(sbox_idx + 1) * 6]
            SE_d_star = T_L_star_expanded[sbox_idx * 6:(sbox_idx + 1) * 6]
            
            # Try all 64 possible subkey values
            for subkey_val in range(64):
                subkey_bits = list(to_bin(subkey_val, 6))
                
                # Compute S-box inputs after XOR with subkey
                input1 = [str(int(SE_d[i]) ^ int(subkey_bits[i])) for i in range(6)]
                input2 = [str(int(SE_d_star[i]) ^ int(subkey_bits[i])) for i in range(6)]
                
                # Look up S-box outputs
                row1 = int(input1[0] + input1[5], 2)
                col1 = int(''.join(input1[1:5]), 2)
                output1 = WEAK_S_BOXES[sbox_idx][row1][col1]
                
                row2 = int(input2[0] + input2[5], 2)
                col2 = int(''.join(input2[1:5]), 2)
                output2 = WEAK_S_BOXES[sbox_idx][row2][col2]
                
                # Compute output XOR
                computed_xor = list(to_bin(output1 ^ output2, 4))
                
                # Check if it matches expected (from D' = T'_L for S2-S8)
                if computed_xor == expected_output_xor:
                    key_counts[subkey_val] += 1
        
        # The correct key should match ALL pairs (probability 1 characteristic)
        most_common = key_counts.most_common(5)
        if most_common and most_common[0][1] == len(pairs):
            winner = most_common[0][0]
            recovered_subkeys[sbox_idx] = winner
            print(f"  ✓ Found unique match: {winner} (0b{to_bin(winner, 6)})")
            print(f"    Satisfied by ALL {len(pairs)} pairs")
        else:
            # Take best candidate even if not all pairs match
            winner = most_common[0][0]
            recovered_subkeys[sbox_idx] = winner
            print(f"  Top 5 candidates:")
            for val, count in most_common:
                marker = " ← BEST" if val == winner else ""
                print(f"    {val:2d} (0b{to_bin(val, 6)}): {count}/{len(pairs)} pairs{marker}")
    
    return recovered_subkeys

def brute_force_full_key(recovered_k4_subkeys, test_pair):
    """
    Brute force the remaining bits to get the full 56-bit key
    """
    print(f"\n{'='*70}")
    print("PHASE 3: Brute Forcing Remaining Bits")
    print(f"{'='*70}")
    
    # Map K4 bits to 64-bit key positions
    total_shifts = sum(SHIFT_SCHEDULE[:4])
    k4_to_key64 = {}
    
    for k4_bit_idx in range(48):
        cd_position = PC2[k4_bit_idx] - 1
        
        if cd_position < 28:
            original_c_pos = (cd_position + total_shifts) % 28
            key64_position = PC1[original_c_pos] - 1
        else:
            d_position = cd_position - 28
            original_d_pos = (d_position + total_shifts) % 28
            key64_position = PC1[28 + original_d_pos] - 1
        
        k4_to_key64[k4_bit_idx] = key64_position
    
    # Map recovered K4 bits to 64-bit key
    known_key64_bits = {}
    for sbox_idx, subkey_val in recovered_k4_subkeys.items():
        subkey_bits = list(to_bin(subkey_val, 6))
        k4_start = sbox_idx * 6
        
        for i in range(6):
            k4_bit_idx = k4_start + i
            bit_value = subkey_bits[i]
            key64_bit_idx = k4_to_key64[k4_bit_idx]
            known_key64_bits[key64_bit_idx] = bit_value
    
    # Find unknown positions
    all_mapped = set(k4_to_key64.values())
    parity_positions = {7, 15, 23, 31, 39, 47, 55, 63}
    unknown_positions = []
    
    # S1 bits
    for k4_bit_idx in range(6):
        key64_bit_idx = k4_to_key64[k4_bit_idx]
        if key64_bit_idx not in known_key64_bits:
            unknown_positions.append(key64_bit_idx)
    
    # Unmapped bits
    all_positions = set(range(64))
    unmapped = list((all_positions - all_mapped - parity_positions))
    unknown_positions.extend(unmapped)
    
    num_unknown = len(unknown_positions)
    print(f"Known bits: {len(known_key64_bits)}")
    print(f"Unknown bits: {num_unknown}")
    print(f"Brute forcing 2^{num_unknown} = {2**num_unknown:,} keys")
    
    test_plaintext = test_pair['P']
    test_ciphertext = ''.join(test_pair['T'])
    
    print(f"\nSearching...")
    for attempt, bits in enumerate(product('01', repeat=num_unknown)):
        candidate_key64 = ['0'] * 64
        
        # Fill known bits
        for pos, val in known_key64_bits.items():
            candidate_key64[pos] = val
        
        # Fill guessed bits
        for i, pos in enumerate(unknown_positions):
            candidate_key64[pos] = bits[i]
        
        # Set parity bits
        for pos in parity_positions:
            candidate_key64[pos] = '0'
        
        # Test encryption
        result = des_encrypt(test_plaintext, candidate_key64)
        
        if result == test_ciphertext:
            # Extract 56-bit key
            key56 = []
            for i in range(64):
                if i not in parity_positions:
                    key56.append(candidate_key64[i])
            
            key_hex = hex(int(''.join(key56), 2))[2:].upper().zfill(14)
            
            print(f"\n✓ FOUND KEY after {attempt + 1:,} attempts!")
            print(f"Key (56 bits): {''.join(key56)}")
            print(f"Key (hex): {key_hex}")
            
            return key_hex
        
        if (attempt + 1) % 5000 == 0:
            print(f"  Tested {attempt + 1:,} keys...")
    
    print("✗ Key not found")
    return None

def main():
    print("="*70)
    print("DIFFERENTIAL CRYPTANALYSIS ATTACK")
    print(f"Oracle: {ROLL_NUMBER}")
    print("="*70)
    
    # Phase 1: Generate pairs (using 25 pairs for good confidence)
    pairs = generate_differential_pairs(num_pairs=25)
    
    if len(pairs) < 15:
        print("\n✗ Not enough valid pairs collected. Try again.")
        return
    
    # Phase 2: Recover K4 subkeys
    recovered_k4 = recover_k4_subkeys(pairs)
    
    print(f"\n{'='*70}")
    print("RECOVERED K4 SUBKEYS")
    print(f"{'='*70}")
    for sbox_idx in range(1, 8):
        if sbox_idx in recovered_k4:
            val = recovered_k4[sbox_idx]
            print(f"  S{sbox_idx + 1}: {val:2d} (0b{to_bin(val, 6)})")
    
    # Phase 3: Brute force remaining bits
    recovered_key = brute_force_full_key(recovered_k4, pairs[0])
    
    if recovered_key:
        print(f"\n{'='*70}")
        print("SUCCESS!")
        print(f"{'='*70}")
        print(f"Recovered Key: {recovered_key}")
        
        # Save to file
        with open('key.txt', 'w') as f:
            f.write(recovered_key)
        print(f"\n✓ Key saved to key.txt")
        
        # Verify with another test
        print(f"\nVerifying key with oracle...")
        test_pt = hex(random.randint(0, 2**64-1))[2:].upper().zfill(16)
        oracle_ct = query_oracle(test_pt)
        
        if oracle_ct:
            # Encrypt with recovered key
            key_bin = []
            key_int = int(recovered_key, 16)
            key_56 = to_bin(key_int, 56)
            for i in range(8):
                key_bin.extend(list(key_56[i*7:(i+1)*7]))
                key_bin.append('0')
            
            pt_bin = list(to_bin(int(test_pt, 16), 64))
            local_ct = des_encrypt(pt_bin, key_bin)
            local_ct_hex = hex(int(local_ct, 2))[2:].upper().zfill(16)
            
            if local_ct_hex == oracle_ct:
                print(f"✓ Verification PASSED!")
                print(f"  Test PT: {test_pt}")
                print(f"  Oracle CT: {oracle_ct}")
                print(f"  Our CT: {local_ct_hex}")
            else:
                print(f"✗ Verification FAILED")
                print(f"  Oracle CT: {oracle_ct}")
                print(f"  Our CT: {local_ct_hex}")
        
        return recovered_key
    else:
        print("\n✗ Key recovery failed")
        return None

if __name__ == "__main__":
    recovered_key = main()