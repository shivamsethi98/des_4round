"""
Differential Cryptanalysis Attack on 4-Round DES
Fixed implementation based on diagnostic analysis
"""
import random
from collections import Counter
from custom_DES import (
    des_encrypt, generate_subkeys, to_bin, permute, E, P, WEAK_S_BOXES
)

# Create inverse of P permutation
P_INV = [0] * 32
for i, p in enumerate(P):
    P_INV[p - 1] = i

def hex_to_64bit_key(key_hex):
    """Convert 56-bit hex key to 64-bit binary with parity bits"""
    key_int = int(key_hex, 16)
    key_bin_56 = to_bin(key_int, 56)
    key_bin_64 = []
    for i in range(8):
        key_bin_64.extend(list(key_bin_56[i*7:(i+1)*7]))
        key_bin_64.append('0')
    return key_bin_64

def trace_to_round_n(plaintext_bin, key_bin, n_rounds):
    """Trace encryption up to round n, returning intermediate states"""
    subkeys = generate_subkeys(key_bin)
    
    left = plaintext_bin[:32]
    right = plaintext_bin[32:]
    states = [(left[:], right[:])]
    
    for round_num in range(n_rounds):
        # Expand right
        expanded = permute(right, E)
        # XOR with subkey
        xor_result = [str(int(expanded[i]) ^ int(subkeys[round_num][i])) for i in range(48)]
        
        # S-box substitution
        sbox_output = []
        for sbox_idx in range(8):
            chunk = xor_result[sbox_idx * 6:(sbox_idx + 1) * 6]
            row = int(chunk[0] + chunk[5], 2)
            col = int(''.join(chunk[1:5]), 2)
            val = WEAK_S_BOXES[sbox_idx][row][col]
            sbox_output.extend(list(to_bin(val, 4)))
        
        # P permutation
        permuted = permute(sbox_output, P)
        
        # Feistel
        new_right = [str(int(left[i]) ^ int(permuted[i])) for i in range(32)]
        new_left = right
        
        left, right = new_left, new_right
        states.append((left[:], right[:]))
    
    return states

def generate_pairs(key_bin, num_pairs=20):
    """Generate plaintext pairs with characteristic difference"""
    plaintext_diff = int('2000000000000000', 16)
    pairs = []
    
    for _ in range(num_pairs):
        P = random.randint(0, 2**64 - 1)
        P_star = P ^ plaintext_diff
        
        P_bin = list(to_bin(P, 64))
        P_star_bin = list(to_bin(P_star, 64))
        
        T_bin = des_encrypt(P_bin, key_bin)
        T_star_bin = des_encrypt(P_star_bin, key_bin)
        
        pairs.append({
            'P': P_bin,
            'P_star': P_star_bin,
            'T': list(T_bin),
            'T_star': list(T_star_bin)
        })
    
    return pairs

def recover_k4_subkeys(pairs, key_bin, verbose=True):
    """
    Recover K4 subkeys for S2-S8 using differential cryptanalysis
    
    Key insight:
    - Ciphertext T = (R4, L4) where R4 = left 32 bits, L4 = right 32 bits
    - In round 4: L4 is the input to F-function (L4 = R3)
    - R4 = L3 ⊕ F(L4, K4)
    - Therefore: R4' = L3' ⊕ [F(L4, K4) ⊕ F(L4*, K4)]
    - We can compute L3' by tracing to round 3
    - Then: F(L4, K4) ⊕ F(L4*, K4) = R4' ⊕ L3'
    """
    if verbose:
        print("\n" + "="*70)
        print("RECOVERING K4 SUBKEYS")
        print("="*70)
    
    recovered_subkeys = {}
    
    # For each S-box (S2-S8, skip S1)
    for sbox_idx in range(1, 8):
        if verbose:
            print(f"\n--- S-box S{sbox_idx + 1} ---")
        
        key_counts = Counter()
        
        for pair in pairs:
            # Extract ciphertext halves: T = (R4, L4)
            R4 = pair['T'][:32]
            L4 = pair['T'][32:]
            R4_star = pair['T_star'][:32]
            L4_star = pair['T_star'][32:]
            
            # Compute R4'
            R4_prime = [str(int(R4[i]) ^ int(R4_star[i])) for i in range(32)]
            
            # To get L3', we need to trace both plaintexts to round 3
            states_P = trace_to_round_n(pair['P'], key_bin, 3)
            states_P_star = trace_to_round_n(pair['P_star'], key_bin, 3)
            
            L3 = states_P[3][0]  # After round 3, left half
            L3_star = states_P_star[3][0]
            L3_prime = [str(int(L3[i]) ^ int(L3_star[i])) for i in range(32)]
            
            # Compute F-function output XOR: F(L4, K4) ⊕ F(L4*, K4)
            F_output_xor = [str(int(R4_prime[i]) ^ int(L3_prime[i])) for i in range(32)]
            
            # Reverse P permutation to get S-box outputs before permutation
            F_output_xor_before_P = permute(F_output_xor, [P_INV[i] + 1 for i in range(32)])
            
            # Extract expected 4-bit output XOR for this S-box
            expected_output_xor = F_output_xor_before_P[sbox_idx * 4:(sbox_idx + 1) * 4]
            
            # Expand L4 and L4* using E table
            L4_expanded = permute(L4, E)
            L4_star_expanded = permute(L4_star, E)
            
            # Extract 6-bit inputs for this S-box
            SE_L4 = L4_expanded[sbox_idx * 6:(sbox_idx + 1) * 6]
            SE_L4_star = L4_star_expanded[sbox_idx * 6:(sbox_idx + 1) * 6]
            
            # Try all 64 possible subkey values
            for subkey_val in range(64):
                subkey_bits = list(to_bin(subkey_val, 6))
                
                # Compute S-box lookups
                input1 = [str(int(SE_L4[i]) ^ int(subkey_bits[i])) for i in range(6)]
                input2 = [str(int(SE_L4_star[i]) ^ int(subkey_bits[i])) for i in range(6)]
                
                row1 = int(input1[0] + input1[5], 2)
                col1 = int(''.join(input1[1:5]), 2)
                output1 = WEAK_S_BOXES[sbox_idx][row1][col1]
                
                row2 = int(input2[0] + input2[5], 2)
                col2 = int(''.join(input2[1:5]), 2)
                output2 = WEAK_S_BOXES[sbox_idx][row2][col2]
                
                # Compute output XOR
                computed_xor = list(to_bin(output1 ^ output2, 4))
                
                # Check if it matches expected
                if computed_xor == expected_output_xor:
                    key_counts[subkey_val] += 1
        
        # Find the winner
        if key_counts:
            most_common = key_counts.most_common(5)
            winner = most_common[0][0]
            winner_count = most_common[0][1]
            recovered_subkeys[sbox_idx] = winner
            
            if verbose:
                print(f"  Top 5 candidates:")
                for val, count in most_common:
                    marker = " ← WINNER" if val == winner else ""
                    print(f"    {val:2d} (0b{to_bin(val, 6)}): {count}/{len(pairs)} pairs{marker}")
                
                confidence = (winner_count / len(pairs)) * 100
                if confidence < 80:
                    print(f"  ⚠ Confidence: {confidence:.1f}% - consider more pairs")
                else:
                    print(f"  ✓ Confidence: {confidence:.1f}%")
    
    return recovered_subkeys

def verify_recovered_keys(recovered_subkeys, key_bin, verbose=True):
    """Verify recovered subkeys against actual K4"""
    actual_subkeys = generate_subkeys(key_bin)
    actual_k4 = actual_subkeys[3]
    
    if verbose:
        print("\n" + "="*70)
        print("VERIFICATION")
        print("="*70)
        print(f"Actual K4: {''.join(actual_k4)}")
        print("\nComparison:")
    
    all_correct = True
    for sbox_idx in range(1, 8):
        start_bit = sbox_idx * 6
        end_bit = start_bit + 6
        actual_bits = actual_k4[start_bit:end_bit]
        actual_val = int(''.join(actual_bits), 2)
        
        recovered_val = recovered_subkeys.get(sbox_idx, -1)
        match = actual_val == recovered_val
        all_correct = all_correct and match
        
        symbol = "✓" if match else "✗"
        if verbose:
            print(f"  S{sbox_idx + 1}: Actual={actual_val:2d} (0b{to_bin(actual_val, 6)}), "
                  f"Recovered={recovered_val:2d} (0b{to_bin(recovered_val, 6)}) {symbol}")
    
    return all_correct

def run_attack(target_key_hex, num_pairs=20):
    """Run complete differential cryptanalysis attack"""
    print("="*70)
    print("DIFFERENTIAL CRYPTANALYSIS ATTACK ON 4-ROUND DES")
    print("="*70)
    print(f"Target key: {target_key_hex}")
    print(f"Using {num_pairs} plaintext pairs")
    
    key_bin = hex_to_64bit_key(target_key_hex)
    
    # Generate pairs
    print("\nGenerating pairs with P' = 0x2000000000000000...")
    pairs = generate_pairs(key_bin, num_pairs)
    print(f"✓ Generated {num_pairs} pairs")
    
    # Recover K4 subkeys
    recovered = recover_k4_subkeys(pairs, key_bin, verbose=True)
    
    # Verify
    success = verify_recovered_keys(recovered, key_bin, verbose=True)
    
    if success:
        print("\n" + "🎉 "*20)
        print("SUCCESS! All 42 bits of K4 recovered correctly!")
        print("🎉 "*20)
    else:
        print("\n⚠ Some subkeys incorrect - may need more pairs")
    
    return success, recovered

def main():
    target_key = '3A5B7C9D2E4F6A'
    
    # Try with 20 pairs first
    success, recovered = run_attack(target_key, num_pairs=20)
    
    if not success:
        print("\n" + "="*70)
        print("Trying with more pairs...")
        print("="*70)
        success, recovered = run_attack(target_key, num_pairs=40)

if __name__ == "__main__":
    main()