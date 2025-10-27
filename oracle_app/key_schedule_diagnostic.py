"""
Diagnostic tool to understand the exact key schedule and verify mappings
"""
from custom_DES import (
    generate_subkeys, to_bin, PC1, PC2, SHIFT_SCHEDULE, permute
)

def hex_to_64bit_key(key_hex):
    """Convert 56-bit hex key to 64-bit binary with parity bits"""
    key_int = int(key_hex, 16)
    key_bin_56 = to_bin(key_int, 56)
    key_bin_64 = []
    for i in range(8):
        key_bin_64.extend(list(key_bin_56[i*7:(i+1)*7]))
        key_bin_64.append('0')
    return key_bin_64

def trace_key_schedule(key_hex):
    """
    Trace through the key schedule to understand the exact mapping
    """
    print("="*80)
    print("KEY SCHEDULE TRACE")
    print("="*80)
    
    # Original key
    key_int = int(key_hex, 16)
    key_bin_56 = to_bin(key_int, 56)
    print(f"\nOriginal key (hex): {key_hex}")
    print(f"Original key (56 bits): {key_bin_56}")
    
    # Convert to 64-bit with parity
    key_bin_64 = hex_to_64bit_key(key_hex)
    print(f"With parity (64 bits): {''.join(key_bin_64)}")
    print(f"  Breakdown by bytes:")
    for i in range(8):
        byte_bits = ''.join(key_bin_64[i*8:(i+1)*8])
        print(f"    Byte {i}: {byte_bits} (7 key bits + 1 parity)")
    
    # Apply PC1
    print(f"\nAfter PC1 (56 bits selected from 64):")
    after_pc1 = permute(key_bin_64, PC1)
    print(f"  {''.join(after_pc1)}")
    
    # Split into C0 and D0
    C0 = after_pc1[:28]
    D0 = after_pc1[28:]
    print(f"\nSplit into C0 and D0 (28 bits each):")
    print(f"  C0: {''.join(C0)}")
    print(f"  D0: {''.join(D0)}")
    
    # Generate subkeys
    subkeys = generate_subkeys(key_bin_64)
    
    # Trace to round 4
    C = C0[:]
    D = D0[:]
    cumulative_shifts = 0
    
    for round_num in range(4):
        shift = SHIFT_SCHEDULE[round_num]
        cumulative_shifts += shift
        
        # Left shift
        C = C[shift:] + C[:shift]
        D = D[shift:] + D[:shift]
        
        print(f"\nRound {round_num + 1}:")
        print(f"  Shift by: {shift}, Cumulative: {cumulative_shifts}")
        print(f"  C{round_num+1}: {''.join(C)}")
        print(f"  D{round_num+1}: {''.join(D)}")
        
        # Apply PC2
        CD = C + D
        K = permute(CD, PC2)
        print(f"  K{round_num+1} (48 bits): {''.join(K)}")
        
        # Verify
        print(f"  Actual K{round_num+1}:      {''.join(subkeys[round_num])}")
        if ''.join(K) == ''.join(subkeys[round_num]):
            print(f"  ✓ Match!")
        else:
            print(f"  ✗ Mismatch!")
    
    return key_bin_64, subkeys

def analyze_k4_mapping(key_hex):
    """
    Show exactly which bits of the original 64-bit key map to K4
    """
    print("\n" + "="*80)
    print("K4 BIT MAPPING TO 64-BIT KEY")
    print("="*80)
    
    key_64 = hex_to_64bit_key(key_hex)
    subkeys = generate_subkeys(key_64)
    K4 = subkeys[3]
    
    # Total shifts for round 4
    total_shifts = sum(SHIFT_SCHEDULE[:4])
    
    print(f"\nK4: {''.join(K4)}")
    print(f"\nTracing each K4 bit back to 64-bit key:")
    print(f"{'K4 bit':<8} {'Value':<6} {'PC2→CD':<8} {'Shift back':<12} {'PC1→64bit':<10} {'64-bit pos':<12} {'64-bit val':<10}")
    print("-"*80)
    
    for k4_idx in range(48):
        k4_val = K4[k4_idx]
        
        # PC2 tells us which CD position
        cd_pos = PC2[k4_idx] - 1  # 0-indexed
        
        # Reverse shift (shift RIGHT to undo left shift)
        if cd_pos < 28:  # C half
            cd_shifted_pos = (cd_pos + total_shifts) % 28
            cd_type = "C"
            pc1_idx = cd_shifted_pos  # C0 is first 28 in PC1
        else:  # D half
            cd_shifted_pos = ((cd_pos - 28) + total_shifts) % 28
            cd_type = "D"
            pc1_idx = 28 + cd_shifted_pos  # D0 is last 28 in PC1
        
        # PC1 tells us which 64-bit position
        key64_pos = PC1[pc1_idx] - 1  # 0-indexed
        key64_val = key_64[key64_pos]
        
        cd_label = f"{cd_type}{cd_shifted_pos}"
        
        print(f"{k4_idx:<8} {k4_val:<6} {cd_pos:<8} {cd_label:<12} {pc1_idx:<10} {key64_pos:<12} {key64_val:<10}")
        
        # Verify
        if k4_val != key64_val:
            print(f"  ⚠ WARNING: Mismatch! K4[{k4_idx}]={k4_val} but Key64[{key64_pos}]={key64_val}")

def test_reconstruction(key_hex, recovered_k4_subkeys):
    """
    Test if we can reconstruct the key from recovered K4 S-box subkeys
    """
    print("\n" + "="*80)
    print("TESTING KEY RECONSTRUCTION")
    print("="*80)
    
    key_64 = hex_to_64bit_key(key_hex)
    subkeys = generate_subkeys(key_64)
    actual_k4 = subkeys[3]
    
    print(f"\nTarget 64-bit key: {''.join(key_64)}")
    print(f"Actual K4:         {''.join(actual_k4)}")
    
    # Convert S-box subkeys to K4 bits
    known_k4_bits = {}
    for sbox_idx, subkey_val in recovered_k4_subkeys.items():
        subkey_bits = to_bin(subkey_val, 6)
        k4_start = sbox_idx * 6
        for i, bit in enumerate(subkey_bits):
            known_k4_bits[k4_start + i] = bit
    
    # Show recovered K4
    recovered_k4 = ['?'] * 48
    for k4_idx, bit_val in known_k4_bits.items():
        recovered_k4[k4_idx] = bit_val
    print(f"Recovered K4:      {''.join(recovered_k4)}")
    
    # Verify K4 matches
    k4_matches = sum(1 for i in range(48) if recovered_k4[i] != '?' and recovered_k4[i] == actual_k4[i])
    k4_mismatches = sum(1 for i in range(48) if recovered_k4[i] != '?' and recovered_k4[i] != actual_k4[i])
    print(f"\nK4 verification: {k4_matches} matches, {k4_mismatches} mismatches, {48-k4_matches-k4_mismatches} unknown")
    
    if k4_mismatches > 0:
        print("⚠ K4 mismatches detected!")
        return
    
    # Map known K4 bits to 64-bit key
    total_shifts = sum(SHIFT_SCHEDULE[:4])
    reconstructed = ['?'] * 64
    
    for k4_idx, k4_val_str in known_k4_bits.items():
        cd_pos = PC2[k4_idx] - 1
        
        # Reverse shift (shift RIGHT to undo left shift)
        if cd_pos < 28:
            cd_shifted_pos = (cd_pos + total_shifts) % 28
            pc1_idx = cd_shifted_pos
        else:
            cd_shifted_pos = ((cd_pos - 28) + total_shifts) % 28
            pc1_idx = 28 + cd_shifted_pos
        
        key64_pos = PC1[pc1_idx] - 1
        reconstructed[key64_pos] = k4_val_str
    
    print(f"\nReconstructed:     {''.join(reconstructed)}")
    
    # Compare
    print(f"\nComparison:")
    matches = 0
    mismatches = 0
    unknowns = 0
    
    for i in range(64):
        if reconstructed[i] == '?':
            unknowns += 1
        elif reconstructed[i] == key_64[i]:
            matches += 1
        else:
            mismatches += 1
            print(f"  Bit {i}: Reconstructed={reconstructed[i]}, Actual={key_64[i]} ✗")
    
    print(f"\nMatches: {matches}")
    print(f"Mismatches: {mismatches}")
    print(f"Unknown: {unknowns}")
    
    if mismatches == 0:
        print("\n✓ Perfect reconstruction! All known bits match.")

def main():
    key_hex = '3A5B7C9D2E4F6A'
    
    # Trace key schedule
    key_64, subkeys = trace_key_schedule(key_hex)
    
    # Analyze K4 mapping
    analyze_k4_mapping(key_hex)
    
    # Test reconstruction with recovered K4 S-box subkeys
    recovered_k4_subkeys = {
        1: 54,  # S2 = 110110
        2: 59,  # S3 = 111011
        3: 14,  # S4 = 001110
        4: 15,  # S5 = 001111
        5: 53,  # S6 = 110101
        6: 37,  # S7 = 100101
        7: 45   # S8 = 101101
    }
    
    test_reconstruction(key_hex, recovered_k4_subkeys)

if __name__ == "__main__":
    main()