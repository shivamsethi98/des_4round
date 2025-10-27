"""
Diagnostic tool to understand the exact data flow in 4-round DES
and verify the differential attack approach
"""
from custom_DES import (
    des_encrypt, generate_subkeys, to_bin, permute, E, P, WEAK_S_BOXES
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

def trace_encryption_detailed(plaintext_bin, key_bin):
    """
    Trace through encryption step-by-step, recording all intermediate values
    """
    subkeys = generate_subkeys(key_bin)
    
    print(f"Plaintext: {''.join(plaintext_bin)}")
    print(f"  L0: {''.join(plaintext_bin[:32])}")
    print(f"  R0: {''.join(plaintext_bin[32:])}")
    print()
    
    left = plaintext_bin[:32]
    right = plaintext_bin[32:]
    
    for round_num in range(4):
        print(f"=== ROUND {round_num + 1} ===")
        print(f"Input:")
        print(f"  L{round_num}: {''.join(left)} (0x{int(''.join(left), 2):08X})")
        print(f"  R{round_num}: {''.join(right)} (0x{int(''.join(right), 2):08X})")
        
        # F-function computation
        print(f"\nF-function:")
        expanded = permute(right, E)
        print(f"  After E: {''.join(expanded)}")
        print(f"  Subkey K{round_num+1}: {''.join(subkeys[round_num])}")
        
        xor_with_key = [str(int(expanded[i]) ^ int(subkeys[round_num][i])) for i in range(48)]
        print(f"  After XOR: {''.join(xor_with_key)}")
        
        # S-box substitution
        print(f"  S-box outputs:")
        sbox_output = []
        for sbox_idx in range(8):
            chunk = xor_with_key[sbox_idx * 6:(sbox_idx + 1) * 6]
            row = int(chunk[0] + chunk[5], 2)
            col = int(''.join(chunk[1:5]), 2)
            val = WEAK_S_BOXES[sbox_idx][row][col]
            output_bits = list(to_bin(val, 4))
            sbox_output.extend(output_bits)
            print(f"    S{sbox_idx+1}: input={''.join(chunk)} (r={row},c={col}) → {val} = {''.join(output_bits)}")
        
        print(f"  Combined S-box output (32 bits): {''.join(sbox_output)}")
        
        # P permutation
        after_p = permute(sbox_output, P)
        print(f"  After P: {''.join(after_p)} (0x{int(''.join(after_p), 2):08X})")
        
        # Feistel swap
        new_right = [str(int(left[i]) ^ int(after_p[i])) for i in range(32)]
        new_left = right
        
        print(f"\nOutput:")
        print(f"  L{round_num+1}: {''.join(new_left)} (0x{int(''.join(new_left), 2):08X})")
        print(f"  R{round_num+1}: {''.join(new_right)} (0x{int(''.join(new_right), 2):08X})")
        print()
        
        left, right = new_left, new_right
    
    # Final output (no swap in this implementation)
    ciphertext = right + left
    print(f"Final ciphertext: {''.join(ciphertext)}")
    print(f"  (R4, L4) = ({''.join(right)}, {''.join(left)})")
    print(f"  As hex: 0x{int(''.join(ciphertext), 2):016X}")
    
    return ciphertext

def analyze_differential_pair(P1_hex, P2_hex, key_hex):
    """
    Analyze a differential pair in detail
    """
    print("="*80)
    print("DIFFERENTIAL PAIR ANALYSIS")
    print("="*80)
    
    # Convert to binary
    P1_bin = list(to_bin(int(P1_hex, 16), 64))
    P2_bin = list(to_bin(int(P2_hex, 16), 64))
    key_bin = hex_to_64bit_key(key_hex)
    
    P_prime = [str(int(P1_bin[i]) ^ int(P2_bin[i])) for i in range(64)]
    print(f"\nP1: {P1_hex}")
    print(f"P2: {P2_hex}")
    print(f"P': {''.join(P_prime)} = 0x{int(''.join(P_prime), 2):016X}")
    print(f"P'_L: 0x{int(''.join(P_prime[:32]), 2):08X}")
    print(f"P'_R: 0x{int(''.join(P_prime[32:]), 2):08X}")
    print()
    
    print("\n" + "="*80)
    print("ENCRYPTING P1:")
    print("="*80)
    T1_bin = trace_encryption_detailed(P1_bin, key_bin)
    
    print("\n" + "="*80)
    print("ENCRYPTING P2:")
    print("="*80)
    T2_bin = trace_encryption_detailed(P2_bin, key_bin)
    
    # Compute ciphertext difference
    T_prime = [str(int(T1_bin[i]) ^ int(T2_bin[i])) for i in range(64)]
    print("\n" + "="*80)
    print("CIPHERTEXT DIFFERENCE:")
    print("="*80)
    print(f"T': {''.join(T_prime)} = 0x{int(''.join(T_prime), 2):016X}")
    print(f"T'_L: 0x{int(''.join(T_prime[:32]), 2):08X}")
    print(f"T'_R: 0x{int(''.join(T_prime[32:]), 2):08X}")

def test_sbox_recovery_for_one_pair(P1_hex, P2_hex, key_hex):
    """
    Test S-box key recovery for a single pair
    """
    print("\n" + "="*80)
    print("TESTING S-BOX KEY RECOVERY")
    print("="*80)
    
    # Encrypt the pair
    P1_bin = list(to_bin(int(P1_hex, 16), 64))
    P2_bin = list(to_bin(int(P2_hex, 16), 64))
    key_bin = hex_to_64bit_key(key_hex)
    
    T1 = list(des_encrypt(P1_bin, key_bin))
    T2 = list(des_encrypt(P2_bin, key_bin))
    
    # Get actual K4
    subkeys = generate_subkeys(key_bin)
    actual_K4 = subkeys[3]
    
    print(f"\nActual K4: {''.join(actual_K4)}")
    print(f"Actual K4 S-box subkeys:")
    for sbox_idx in range(8):
        start = sbox_idx * 6
        end = start + 6
        bits = actual_K4[start:end]
        val = int(''.join(bits), 2)
        print(f"  S{sbox_idx+1}: {val:2d} = {''.join(bits)}")
    
    # Try to recover S2 (index 1)
    print(f"\n\nAttempting to recover S2 subkey:")
    sbox_idx = 1  # S2
    
    # Extract ciphertext components
    # Format: T = (R4, L4)
    T1_R4 = T1[:32]  # Left half of output
    T1_L4 = T1[32:]  # Right half of output
    T2_R4 = T2[:32]
    T2_L4 = T2[32:]
    
    print(f"\nT1 = (R4, L4):")
    print(f"  R4: {''.join(T1_R4)} = 0x{int(''.join(T1_R4), 2):08X}")
    print(f"  L4: {''.join(T1_L4)} = 0x{int(''.join(T1_L4), 2):08X}")
    
    print(f"\nT2 = (R4*, L4*):")
    print(f"  R4*: {''.join(T2_R4)} = 0x{int(''.join(T2_R4), 2):08X}")
    print(f"  L4*: {''.join(T2_L4)} = 0x{int(''.join(T2_L4), 2):08X}")
    
    # In round 4, the F-function takes R3 as input (which becomes R4 after round)
    # Actually, L4 = R3 (from Feistel structure)
    # And R4 = L3 ⊕ F(R3, K4) = L3 ⊕ F(L4, K4)
    
    # So to attack round 4:
    # Input to F: L4 (this is R3 before round 4)
    # We expand L4 to get S-box inputs
    
    L4_expanded = permute(T1_L4, E)
    L4_star_expanded = permute(T2_L4, E)
    
    start_bit = sbox_idx * 6
    end_bit = start_bit + 6
    SE_L4 = L4_expanded[start_bit:end_bit]
    SE_L4_star = L4_star_expanded[start_bit:end_bit]
    
    print(f"\nS2 inputs (6 bits each):")
    print(f"  From T1: {''.join(SE_L4)}")
    print(f"  From T2: {''.join(SE_L4_star)}")
    
    # Expected output XOR
    # R4' = L3' ⊕ F(L4, K4)' ⊕ F(L4*, K4)'
    # We need to isolate just the S2 output contribution
    
    R4_prime = [str(int(T1_R4[i]) ^ int(T2_R4[i])) for i in range(32)]
    print(f"\nR4' = {''.join(R4_prime)} = 0x{int(''.join(R4_prime), 2):08X}")
    
    print(f"\nNow testing all 64 possible S2 subkeys:")
    actual_subkey_val = int(''.join(actual_K4[start_bit:end_bit]), 2)
    
    for test_key in range(64):
        test_key_bits = list(to_bin(test_key, 6))
        
        # Compute S-box outputs
        input1 = [str(int(SE_L4[i]) ^ int(test_key_bits[i])) for i in range(6)]
        input2 = [str(int(SE_L4_star[i]) ^ int(test_key_bits[i])) for i in range(6)]
        
        row1 = int(input1[0] + input1[5], 2)
        col1 = int(''.join(input1[1:5]), 2)
        out1 = WEAK_S_BOXES[sbox_idx][row1][col1]
        
        row2 = int(input2[0] + input2[5], 2)
        col2 = int(''.join(input2[1:5]), 2)
        out2 = WEAK_S_BOXES[sbox_idx][row2][col2]
        
        output_xor = out1 ^ out2
        
        marker = " ← ACTUAL KEY" if test_key == actual_subkey_val else ""
        if output_xor != 0 or test_key == actual_subkey_val:  # Show non-zero XORs and actual key
            print(f"  Key={test_key:2d}: S({row1},{col1})⊕S({row2},{col2}) = {out1}⊕{out2} = {output_xor} = {to_bin(output_xor, 4)}{marker}")

def main():
    key = '3A5B7C9D2E4F6A'
    
    # Use the characteristic difference
    P1 = '87603098A0871B0A'
    P2 = 'A7603098A0871B0A'  # Differs by 0x2000000000000000
    
    # Analyze the pair in detail
    analyze_differential_pair(P1, P2, key)
    
    # Test S-box recovery
    test_sbox_recovery_for_one_pair(P1, P2, key)

if __name__ == "__main__":
    main()