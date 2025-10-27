# Weakened S-boxes
WEAK_S_BOXES = [
    # S1
    [[14, 1, 6, 3, 8, 5, 7, 10, 13, 9, 15, 12, 2, 4, 11, 0], 
     [15, 14, 2, 3, 4, 5, 7, 8, 6, 9, 0, 11, 12, 13, 1, 10], 
     [15, 1, 5, 3, 7, 2, 8, 13, 4, 9, 6, 11, 14, 10, 12, 0], 
     [4, 1, 5, 3, 8, 2, 6, 7, 10, 9, 15, 11, 12, 13, 14, 0]],

    # S2
    [[4, 12, 10, 3, 5, 1, 6, 2, 8, 9, 14, 11, 0, 13, 7, 15], 
     [12, 11, 9, 3, 14, 13, 6, 7, 8, 2, 10, 4, 0, 5, 1, 15], 
     [5, 14, 2, 13, 6, 4, 11, 15, 12, 9, 3, 0, 1, 10, 8, 7], 
     [1, 14, 2, 10, 7, 5, 6, 0, 8, 9, 12, 11, 4, 13, 3, 15]],

    # S3
    [[14, 12, 6, 3, 4, 5, 2, 7, 8, 9, 15, 11, 0, 13, 1, 10], 
     [0, 1, 2, 8, 13, 9, 10, 7, 3, 6, 12, 11, 4, 5, 14, 15], 
     [4, 1, 5, 3, 13, 2, 11, 7, 15, 9, 12, 0, 6, 8, 14, 10], 
     [0, 6, 2, 3, 7, 15, 10, 4, 13, 9, 1, 11, 14, 8, 12, 5]],

    # S4 
    [[12, 1, 0, 14, 4, 5, 6, 3, 10, 9, 2, 13, 8, 11, 7, 15], 
     [0, 1, 2, 15, 4, 5, 8, 7, 9, 12, 10, 11, 3, 13, 14, 6], 
     [3, 1, 2, 0, 9, 5, 11, 7, 6, 4, 13, 15, 14, 10, 12, 8], 
     [0, 1, 9, 3, 4, 5, 2, 7, 11, 15, 10, 8, 13, 12, 6, 14]],

    # S5
    [[14, 1, 7, 3, 8, 5, 6, 2, 4, 9, 10, 11, 0, 13, 12, 15], 
     [2, 5, 14, 3, 9, 4, 11, 7, 8, 1, 13, 6, 15, 10, 0, 12], 
     [0, 1, 5, 13, 7, 12, 10, 4, 3, 9, 2, 11, 14, 6, 8, 15], 
     [12, 1, 6, 9, 2, 5, 3, 8, 13, 7, 14, 0, 4, 11, 10, 15]],

    # S6
    [[0, 5, 2, 3, 8, 1, 6, 7, 4, 9, 15, 11, 12, 13, 14, 10], 
     [0, 1, 14, 3, 4, 5, 11, 10, 12, 9, 7, 6, 8, 13, 2, 15], 
     [12, 1, 2, 3, 4, 0, 11, 7, 6, 9, 15, 8, 5, 13, 14, 10], 
     [6, 3, 2, 1, 4, 5, 10, 7, 8, 9, 14, 11, 15, 13, 0, 12]],

    # S7
    [[2, 3, 1, 6, 5, 7, 4, 6, 9, 8, 11, 10, 13, 15, 14, 12], 
     [1, 0, 2, 3, 5, 4, 7, 6, 10, 11, 8, 9, 15, 12, 13, 14], 
     [1, 2, 3, 0, 4, 7, 5, 6, 8, 10, 9, 11, 12, 14, 15, 13], 
     [2, 1, 0, 3, 5, 7, 6, 4, 8, 10, 13, 9, 13, 14, 12, 15]],

    # S8
    [[12, 14, 7, 3, 9, 5, 6, 2, 10, 4, 8, 11, 1, 13, 0, 15], 
     [0, 11, 7, 3, 15, 5, 6, 2, 8, 9, 10, 1, 12, 13, 14, 4], 
     [0, 1, 9, 14, 4, 2, 10, 5, 13, 7, 15, 11, 12, 8, 3, 6], 
     [0, 1, 2, 3, 7, 5, 6, 4, 14, 11, 13, 9, 8, 10, 12, 15]]  

]



# Expansion Permutation (E) table
E = [
    32, 1, 2, 3, 4, 5,
    4, 5, 6, 7, 8, 9,
    8, 9, 10, 11, 12, 13,
    12, 13, 14, 15, 16, 17,
    16, 17, 18, 19, 20, 21,
    20, 21, 22, 23, 24, 25,
    24, 25, 26, 27, 28, 29,
    28, 29, 30, 31, 32, 1
]

# Permutation (P) table
P = [
    16, 7, 20, 21,
    29, 12, 28, 17,
    1, 15, 23, 26,
    5, 18, 31, 10,
    2, 8, 24, 14,
    32, 27, 3, 9, 
    19, 13, 30, 6, 
    22, 11, 4, 25
]

# Key Permutation (PC1) table
PC1 = [
    57, 49, 41, 33, 25, 17, 9,
    1, 58, 50, 42, 34, 26, 18,
    10, 2, 59, 51, 43, 35, 27,
    19, 11, 3, 60, 52, 44, 36,
    63, 55, 47, 39, 31, 23, 15,
    7, 62, 54, 46, 38, 30, 22,
    14, 6, 61, 53, 45, 37, 29,
    21, 13, 5, 28, 20, 12, 4
]

# Key Permutation (PC2) table
PC2 = [
    14, 17, 11, 24, 1, 5,
    3, 28, 15, 6, 21, 10,
    23, 19, 12, 4, 26, 8,
    16, 7, 27, 20, 13, 2,
    41, 52, 31, 37, 47, 55,
    30, 40, 51, 45, 33, 48,
    44, 49, 39, 56, 34, 53,
    46, 42, 50, 36, 29, 32
]

# Number of left shifts for each round (4 rounds)
SHIFT_SCHEDULE = [1, 1, 2, 2]

# Convert a number to a binary string of a fixed length
def to_bin(n, length):
    return bin(n)[2:].zfill(length)

# Permute the input using the given permutation table
def permute(input_bits, table):
    return [input_bits[i - 1] for i in table]

# Perform a left shift on a list
def left_shift(bits, n):
    return bits[n:] + bits[:n]

def generate_subkeys(key):
    
    key_bits = permute(key, PC1)
    
    left = key_bits[:28]
    right = key_bits[28:]
    subkeys = []
    for shift in SHIFT_SCHEDULE:
        
        left = left_shift(left, shift)
        right = left_shift(right, shift)
        
        combined = left + right
        subkey = permute(combined, PC2)
        subkeys.append(subkey)
    return subkeys

def s_box_substitution(bits):
    result = []
    for i in range(8):
        # Extract 6 bits for the current S-box
        chunk = bits[i * 6:(i + 1) * 6]
        
        row = int(chunk[0] + chunk[5], 2)
        col = int(''.join(chunk[1:5]), 2)
        # Get the value from the S-box
        s_box_value = WEAK_S_BOXES[i][row][col]
        # Convert to 4 bits and append to result
        result.extend(list(to_bin(s_box_value, 4)))
    return result

# Perform the Feistel function
def feistel(right, subkey):
    # Expand the right half
    expanded = permute(right, E)
    # XOR with the subkey
    xor_result = [str(int(expanded[i]) ^ int(subkey[i])) for i in range(48)]

    substituted = s_box_substitution(xor_result)
    
    permuted = permute(substituted, P)
    return permuted

# Encrypt a block of data using 4-round DES
def des_encrypt(block, key):

    subkeys = generate_subkeys(key)

    left = block[:32]
    right = block[32:]
    
    for i in range(4):
        new_left = right
        new_right = [str(int(left[j]) ^ int(feistel(right, subkeys[i])[j])) for j in range(32)]
        left, right = new_left, new_right

    # Combine without final permutation
    combined = right + left
    return ''.join(combined)

# Decrypt a block of data using 4-round DES
def des_decrypt(block, key):
    
    subkeys = generate_subkeys(key)[::-1]
    
    left = block[:32]
    right = block[32:]
    
    for i in range(4):
        new_left = right
        new_right = [str(int(left[j]) ^ int(feistel(right, subkeys[i])[j])) for j in range(32)]
        left, right = new_left, new_right

    # Combine without final permutation
    combined = right + left
    return ''.join(combined)

# Hex wrapper for encryption (for use with hex inputs/outputs)
def des_encrypt_hex(plaintext_hex: str, key_hex: str) -> str:
    # Convert hex to binary
    plaintext_int = int(plaintext_hex, 16)
    plaintext_bin = list(to_bin(plaintext_int, 64))
    
    # Pad key from 56 bits to 64 bits by adding parity bits (simple approach: add 0s)
    key_int = int(key_hex, 16)
    key_bin_56 = to_bin(key_int, 56)
    # Add 8 parity bits (every 8th bit) - for simplicity, we'll just insert 0s
    key_bin_64 = []
    for i in range(8):
        key_bin_64.extend(list(key_bin_56[i*7:(i+1)*7]))
        key_bin_64.append('0')  # Add parity bit (not checked in this implementation)
    
    # Encrypt
    ciphertext_bin = des_encrypt(plaintext_bin, key_bin_64)
    
    # Convert binary back to hex
    ciphertext_int = int(ciphertext_bin, 2)
    ciphertext_hex = hex(ciphertext_int)[2:].upper().zfill(16)
    
    return ciphertext_hex

# Hex wrapper for decryption
def des_decrypt_hex(ciphertext_hex: str, key_hex: str) -> str:
    # Convert hex to binary
    ciphertext_int = int(ciphertext_hex, 16)
    ciphertext_bin = list(to_bin(ciphertext_int, 64))
    
    # Pad key from 56 bits to 64 bits
    key_int = int(key_hex, 16)
    key_bin_56 = to_bin(key_int, 56)
    key_bin_64 = []
    for i in range(8):
        key_bin_64.extend(list(key_bin_56[i*7:(i+1)*7]))
        key_bin_64.append('0')
    
    # Decrypt
    plaintext_bin = des_decrypt(ciphertext_bin, key_bin_64)
    
    # Convert binary back to hex
    plaintext_int = int(plaintext_bin, 2)
    plaintext_hex = hex(plaintext_int)[2:].upper().zfill(16)
    
    return plaintext_hex

# ============================================================================
# KEY EXPANSION AND SELF-ENCRYPTION UTILITIES
# ============================================================================
# These functions are useful for cryptanalysis, particularly for understanding
# how the cipher behaves when the key is used as plaintext. After PC1 
# permutation, both the plaintext and key reduce to the same 56-bit value,
# creating special properties in the Feistel rounds that can be exploited.
# ============================================================================

def expand_56bit_to_64bit(key_56bit_hex: str) -> str:
    """
    Expand a 56-bit key (14 hex chars) to 64 bits (16 hex chars)
    using the same parity bit insertion as used internally for keys.
    
    This allows encrypting the key as plaintext with itself, which creates
    a scenario where after PC1 permutation, both the plaintext and key 
    reduce to the same 56-bit value. This is useful for cryptanalysis.
    
    Args:
        key_56bit_hex: 14 hex character string (56 bits)
    
    Returns:
        16 hex character string (64 bits) with parity bits inserted at 
        positions 8, 16, 24, 32, 40, 48, 56, 64
    
    Example:
        >>> expand_56bit_to_64bit('3A5B7C9D2E4F6A')
        '3A2C6E4A6A723464'
    """
    # Convert 56-bit hex to binary
    key_int = int(key_56bit_hex, 16)
    key_bin_56 = to_bin(key_int, 56)
    
    # Add 8 parity bits (same pattern as in des_encrypt_hex)
    # 7 key bits + 1 parity bit = 8 bits per byte
    key_bin_64 = []
    for i in range(8):
        # Take 7 bits from the 56-bit key
        key_bin_64.extend(list(key_bin_56[i*7:(i+1)*7]))
        # Add parity bit at position 8, 16, 24, 32, 40, 48, 56, 64
        key_bin_64.append('0')  # Parity bit (always 0 for simplicity)
    
    # Convert back to hex
    key_64bit_int = int(''.join(key_bin_64), 2)
    key_64bit_hex = hex(key_64bit_int)[2:].upper().zfill(16)
    
    return key_64bit_hex

def encrypt_key_with_itself(key_hex: str) -> str:
    """
    Encrypt a 56-bit key with itself.
    
    This function expands the key to 64 bits (as plaintext) and encrypts 
    it with the same key. After PC1 permutation, both plaintext and key 
    have the same underlying 56 bits, creating special cryptanalytic 
    properties useful for certain attacks.
    
    Args:
        key_hex: 14 hex character string (56 bits)
    
    Returns:
        Ciphertext (16 hex characters)
    
    Example:
        >>> encrypt_key_with_itself('3A5B7C9D2E4F6A')
        'A1B2C3D4E5F60718'  # Example output
    """
    # Expand key to 64-bit plaintext using same parity pattern
    plaintext_64bit = expand_56bit_to_64bit(key_hex)
    
    # Encrypt with the same key
    ciphertext = des_encrypt_hex(plaintext_64bit, key_hex)
    
    return ciphertext

if __name__ == "__main__":
    # Test with hex inputs
    key_hex = '3A5B7C9D2E4F6A'  # 14 hex chars = 56 bits
    plaintext_hex = '0123456789ABCDEF'  # 16 hex chars = 64 bits


    key = '0110100110101100011011101001111110010101011001110101001101001111'
    plaintext = '0110100110101100011011101001111110010101011001110101001101001111'

    # Encrypt
    ciphertext = des_encrypt(plaintext, key)
    print("Ciphertext:", ciphertext)

    # Decrypt
    decrypted = des_decrypt(list(ciphertext), key)
    print("Decrypted:", decrypted)

    print(f"Key (hex): {key_hex}")
    print(f"Plaintext (hex): {plaintext_hex}")
    
    # Encrypt
    ciphertext_hex = des_encrypt_hex(plaintext_hex, key_hex)
    print(f"Ciphertext (hex): {ciphertext_hex}")

    # Decrypt
    decrypted_hex = des_decrypt_hex(ciphertext_hex, key_hex)
    print(f"Decrypted (hex): {decrypted_hex}")
    
    # Verify
    if decrypted_hex == plaintext_hex:
        print("✓ Encryption/Decryption successful!")
    else:
        print("✗ Decryption failed!")
    
    print("\n" + "=" * 80)
    print("TEST: Expand 56-bit key to 64-bit and encrypt key with itself")
    print("=" * 80)
    
    # Test key expansion
    test_key = '3A5B7C9D2E4F6A'
    expanded_plaintext = expand_56bit_to_64bit(test_key)
    
    print(f"\n56-bit key:          {test_key}")
    print(f"Expanded to 64-bit:  {expanded_plaintext}")
    
    # Show the binary representation to verify parity bit placement
    key_56_bin = to_bin(int(test_key, 16), 56)
    key_64_bin = to_bin(int(expanded_plaintext, 16), 64)
    
    print(f"\n56-bit binary: {key_56_bin}")
    print(f"64-bit binary: {key_64_bin}")
    print("\nExpansion pattern (7 key bits + 1 parity bit per byte):")
    for i in range(8):
        byte_start = i * 8
        byte_end = byte_start + 8
        byte_bits = key_64_bin[byte_start:byte_end]
        key_bits = byte_bits[:7]
        parity = byte_bits[7]
        print(f"  Byte {i}: {key_bits} | {parity}")
    
    # Encrypt key with itself
    self_ciphertext = encrypt_key_with_itself(test_key)
    print(f"\nEncrypting key with itself:")
    print(f"  Key (56-bit):        {test_key}")
    print(f"  Plaintext (64-bit):  {expanded_plaintext}")
    print(f"  Ciphertext:          {self_ciphertext}")
    
    # Verify that PC1 extracts the same bits from both representations
    print("\n" + "=" * 80)
    print("VERIFICATION: PC1 extracts same 56 bits from both key and plaintext")
    print("=" * 80)
    
    # Expanded key as used for plaintext
    pt_bin_64 = list(key_64_bin)
    
    # Key as constructed internally in des_encrypt_hex
    key_int = int(test_key, 16)
    key_bin_56_internal = to_bin(key_int, 56)
    key_bin_64_internal = []
    for i in range(8):
        key_bin_64_internal.extend(list(key_bin_56_internal[i*7:(i+1)*7]))
        key_bin_64_internal.append('0')
    
    # Apply PC1 to both
    pc1_from_plaintext = permute(pt_bin_64, PC1)
    pc1_from_key = permute(key_bin_64_internal, PC1)
    
    print(f"\nPC1 output from plaintext: {''.join(pc1_from_plaintext)}")
    print(f"PC1 output from key:       {''.join(pc1_from_key)}")
    print(f"Are they identical? {pc1_from_plaintext == pc1_from_key}")
    
    if pc1_from_plaintext == pc1_from_key:
        print("\n✓ SUCCESS: Both plaintext and key reduce to the same 56 bits after PC1!")
        print("  This means the XOR operations in the Feistel rounds will have special")
        print("  properties that can be exploited for cryptanalysis.")

    
