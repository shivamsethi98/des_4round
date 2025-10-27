"""
Phase 4: Complete Key Recovery
From 42 bits of K4 to the full 56-bit master key

Strategy:
1. We have 42 bits of K4 (the 4th round subkey)
2. K4 is derived from the 56-bit master key through PC2 permutation
3. We need to find which master key bits map to our known K4 bits
4. Brute force the remaining ~14 unknown master key bits
5. Verify by encrypting a known plaintext and checking ciphertext
"""
from custom_DES import (
    des_encrypt, des_decrypt, generate_subkeys, 
    to_bin, PC1, PC2, SHIFT_SCHEDULE
)
from itertools import product

def hex_to_64bit_key(key_hex):
    """Convert 56-bit hex key to 64-bit binary with parity bits"""
    key_int = int(key_hex, 16)
    key_bin_56 = to_bin(key_int, 56)
    key_bin_64 = []
    for i in range(8):
        key_bin_64.extend(list(key_bin_56[i*7:(i+1)*7]))
        key_bin_64.append('0')
    return key_bin_64

def analyze_key_schedule():
    """
    Analyze which master key bits contribute to K4
    Returns mapping from K4 bit positions to original 64-bit key bit positions
    
    IMPORTANT: DES uses a 64-bit key but only 56 bits are actually used (8 parity bits).
    PC1 maps from 64-bit positions to 56-bit positions, selecting non-parity bits.
    We need to map all the way back to the original 64-bit key structure.
    """
    print("="*70)
    print("ANALYZING KEY SCHEDULE")
    print("="*70)
    
    total_shifts = sum(SHIFT_SCHEDULE[:4])
    print(f"\nRound 4: Total left shifts = {total_shifts}")
    
    k4_to_key64 = {}
    
    for k4_bit_idx in range(48):
        # PC2[k4_bit_idx] tells us which bit of (C4||D4) goes to K4[k4_bit_idx]
        cd_position = PC2[k4_bit_idx] - 1  # Convert to 0-indexed (0-55)
        
        # Reverse the left shift by shifting RIGHT
        # If we left-shifted by 6, we reverse it by shifting right by 6
        # Which is the same as: (position + shifts) % 28
        if cd_position < 28:  # C half
            original_c_pos = (cd_position + total_shifts) % 28
            # Map back through PC1: PC1[original_c_pos] gives 64-bit position
            key64_position = PC1[original_c_pos] - 1
        else:  # D half
            d_position = cd_position - 28
            original_d_pos = (d_position + total_shifts) % 28
            # Map back through PC1: PC1[28 + original_d_pos] gives 64-bit position
            key64_position = PC1[28 + original_d_pos] - 1
        
        k4_to_key64[k4_bit_idx] = key64_position
    
    return k4_to_key64

def find_unknown_key_bits(recovered_k4_subkeys, k4_to_key64):
    """
    Determine which 64-bit key bits are known and unknown
    Note: We work with 64-bit key positions, but only 56 are actual key bits
    """
    print("\n" + "="*70)
    print("MAPPING RECOVERED K4 BITS TO 64-BIT KEY")
    print("="*70)
    
    known_key64_bits = {}  # key64_bit_index -> value
    
    # For each recovered S-box subkey
    for sbox_idx in range(1, 8):  # S2-S8
        if sbox_idx not in recovered_k4_subkeys:
            continue
        
        subkey_val = recovered_k4_subkeys[sbox_idx]
        subkey_bits = list(to_bin(subkey_val, 6))
        
        # Map these 6 bits to K4 positions
        k4_start = sbox_idx * 6
        
        for i in range(6):
            k4_bit_idx = k4_start + i
            bit_value = subkey_bits[i]
            key64_bit_idx = k4_to_key64[k4_bit_idx]
            known_key64_bits[key64_bit_idx] = bit_value
            
            print(f"K4[{k4_bit_idx:2d}] = {bit_value} -> Key64 bit {key64_bit_idx:2d}")
    
    # S1 bits (K4[0:6]) are unknown
    unknown_key64_bits = []
    for k4_bit_idx in range(6):  # S1 subkey
        key64_bit_idx = k4_to_key64[k4_bit_idx]
        unknown_key64_bits.append(key64_bit_idx)
        print(f"K4[{k4_bit_idx:2d}] = ? -> Key64 bit {key64_bit_idx:2d} (UNKNOWN)")
    
    # Check which 64-bit key positions are mapped
    all_mapped = set(k4_to_key64.values())
    
    # The 64-bit key has 8 parity bits at positions 7, 15, 23, 31, 39, 47, 55, 63
    # These are NOT in PC1 mapping and don't affect encryption
    parity_positions = {7, 15, 23, 31, 39, 47, 55, 63}
    
    # Find unmapped non-parity positions
    all_positions = set(range(64))
    unmapped_bits = list((all_positions - all_mapped - parity_positions))
    
    print(f"\n Summary:")
    print(f"  Known key bits: {len(known_key64_bits)}")
    print(f"  Unknown from S1: {len(unknown_key64_bits)}")
    print(f"  Unmapped non-parity bits: {len(unmapped_bits)}")
    print(f"  Parity bits (ignored): {len(parity_positions)}")
    print(f"  Total to brute force: {len(unknown_key64_bits) + len(unmapped_bits)}")
    
    return known_key64_bits, unknown_key64_bits, unmapped_bits

def brute_force_remaining_bits(known_key64_bits, unknown_key64_bits, 
                                unmapped_bits, test_plaintext, test_ciphertext):
    """
    Brute force the unknown 64-bit key bits
    """
    print("\n" + "="*70)
    print("BRUTE FORCING REMAINING BITS")
    print("="*70)
    
    unknown_positions = unknown_key64_bits + unmapped_bits
    num_unknown = len(unknown_positions)
    
    print(f"Brute forcing {num_unknown} bits = 2^{num_unknown} = {2**num_unknown:,} keys")
    
    if num_unknown > 22:
        print("⚠ Too many bits to brute force efficiently!")
        print("This may take a while...")
    
    # Parity bit positions in 64-bit key (every 8th bit)
    parity_positions = {7, 15, 23, 31, 39, 47, 55, 63}
    
    # Try all combinations
    print(f"\nSearching...")
    
    for attempt, bits in enumerate(product('01', repeat=num_unknown)):
        # Construct candidate 64-bit key
        candidate_key64 = ['0'] * 64
        
        # Fill in known bits
        for pos, val in known_key64_bits.items():
            candidate_key64[pos] = val
        
        # Fill in guessed bits
        for i, pos in enumerate(unknown_positions):
            candidate_key64[pos] = bits[i]
        
        # Set parity bits (not checked in this implementation, set to 0)
        for pos in parity_positions:
            candidate_key64[pos] = '0'
        
        # Test encryption
        result = des_encrypt(test_plaintext, candidate_key64)
        
        if result == ''.join(test_ciphertext):
            print(f"\n✓ FOUND KEY after {attempt + 1:,} attempts!")
            print(f"Key (64 bits): {''.join(candidate_key64)}")
            
            # Extract 56-bit key (remove parity bits)
            key56 = []
            for i in range(64):
                if i not in parity_positions:
                    key56.append(candidate_key64[i])
            
            print(f"Key (56 bits): {''.join(key56)}")
            
            # Convert to hex
            key_int = int(''.join(key56), 2)
            key_hex = hex(key_int)[2:].upper().zfill(14)
            print(f"Key (hex): {key_hex}")
            
            return ''.join(candidate_key64), key_hex
        
        if (attempt + 1) % 10000 == 0:
            print(f"  Tested {attempt + 1:,} keys...")
    
    print("✗ Key not found")
    return None

def full_key_recovery(target_key_hex, recovered_k4_subkeys, test_pair):
    """
    Complete key recovery from 42 bits of K4 to full 56-bit key
    """
    print("\n" + "="*70)
    print("FULL KEY RECOVERY - PHASE 4")
    print("="*70)
    print(f"Target: {target_key_hex}")
    print(f"Recovered K4 subkeys: {recovered_k4_subkeys}")
    
    # Analyze key schedule - map to 64-bit key positions
    k4_to_key64 = analyze_key_schedule()
    
    # Find unknown bits
    known_bits, unknown_bits, unmapped_bits = find_unknown_key_bits(
        recovered_k4_subkeys, k4_to_key64
    )
    
    # Brute force
    test_plaintext = test_pair['P']
    test_ciphertext = test_pair['T']
    
    result = brute_force_remaining_bits(
        known_bits, unknown_bits, unmapped_bits,
        test_plaintext, test_ciphertext
    )
    
    if result:
        recovered_key64_bin, recovered_key_hex = result
        
        # Verify
        print("\n" + "="*70)
        print("VERIFICATION")
        print("="*70)
        print(f"Target key:    {target_key_hex}")
        print(f"Recovered key: {recovered_key_hex}")
        
        if recovered_key_hex == target_key_hex:
            print("\n" + "🎉"*20)
            print("PERFECT MATCH! Key recovery complete!")
            print("🎉"*20)
        else:
            print("\n⚠ Keys don't match - checking if functionally equivalent...")
            # Test if they produce same encryption
            key_target = hex_to_64bit_key(target_key_hex)
            test_p = list(to_bin(0x0123456789ABCDEF, 64))
            result_target = des_encrypt(test_p, key_target)
            result_recovered = des_encrypt(test_p, list(recovered_key64_bin))
            if result_target == result_recovered:
                print("✓ Keys are functionally equivalent (produce same ciphertexts)")
            else:
                print("✗ Keys produce different ciphertexts")
        
        return recovered_key_hex
    
    return None

def main():
    # Example: recovered K4 subkeys from Phase 3
    recovered_k4 = {
        1: 54,  # S2
        2: 59,  # S3
        3: 14,  # S4
        4: 15,  # S5
        5: 53,  # S6
        6: 37,  # S7
        7: 45   # S8
    }
    
    target_key = '3A5B7C9D2E4F6A'
    
    # Generate a test pair for verification
    from des_differential_attack import generate_pairs
    key_bin = hex_to_64bit_key(target_key)
    test_pairs = generate_pairs(key_bin, 1)
    
    # Run full recovery
    recovered = full_key_recovery(target_key, recovered_k4, test_pairs[0])
    
    return recovered

if __name__ == "__main__":
    main()