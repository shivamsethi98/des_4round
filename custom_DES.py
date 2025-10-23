
from __future__ import annotations


# Weakened S-boxes
WEAK_S_BOXES = [
    [[14, 1, 6, 3, 8, 5, 7, 10, 13, 9, 15, 12, 2, 4, 11, 0],
     [15, 14, 2, 3, 4, 5, 7, 8, 6, 9, 0, 11, 12, 13, 1, 10],
     [15, 1, 5, 3, 7, 2, 8, 13, 4, 9, 6, 11, 14, 10, 12, 0],
     [4, 1, 5, 3, 8, 2, 6, 7, 10, 9, 15, 11, 12, 13, 14, 0]],
    [[4, 12, 10, 3, 5, 1, 6, 2, 8, 9, 14, 11, 0, 13, 7, 15],
     [12, 11, 9, 3, 14, 13, 6, 7, 8, 2, 10, 4, 0, 5, 1, 15],
     [5, 14, 2, 13, 6, 4, 11, 15, 12, 9, 3, 0, 1, 10, 8, 7],
     [1, 14, 2, 10, 7, 5, 6, 0, 8, 9, 12, 11, 4, 13, 3, 15]],
    [[14, 12, 6, 3, 4, 5, 2, 7, 8, 9, 15, 11, 0, 13, 1, 10],
     [0, 1, 2, 8, 13, 9, 10, 7, 3, 6, 12, 11, 4, 5, 14, 15],
     [4, 1, 5, 3, 13, 2, 11, 7, 15, 9, 12, 0, 6, 8, 14, 10],
     [0, 6, 2, 3, 7, 15, 10, 4, 13, 9, 1, 11, 14, 8, 12, 5]],
    [[12, 1, 0, 14, 4, 5, 6, 3, 10, 9, 2, 13, 8, 11, 7, 15],
     [0, 1, 2, 15, 4, 5, 8, 7, 9, 12, 10, 11, 3, 13, 14, 6],
     [3, 1, 2, 0, 9, 5, 11, 7, 6, 4, 13, 15, 14, 10, 12, 8],
     [0, 1, 9, 3, 4, 5, 2, 7, 11, 15, 10, 8, 13, 12, 6, 14]],
    [[14, 1, 7, 3, 8, 5, 6, 2, 4, 9, 10, 11, 0, 13, 12, 15],
     [2, 5, 14, 3, 9, 4, 11, 7, 8, 1, 13, 6, 15, 10, 0, 12],
     [0, 1, 5, 13, 7, 12, 10, 4, 3, 9, 2, 11, 14, 6, 8, 15],
     [12, 1, 6, 9, 2, 5, 3, 8, 13, 7, 14, 0, 4, 11, 10, 15]],
    [[0, 5, 2, 3, 8, 1, 6, 7, 4, 9, 15, 11, 12, 13, 14, 10],
     [0, 1, 14, 3, 4, 5, 11, 10, 12, 9, 7, 6, 8, 13, 2, 15],
     [12, 1, 2, 3, 4, 0, 11, 7, 6, 9, 15, 8, 5, 13, 14, 10],
     [6, 3, 2, 1, 4, 5, 10, 7, 8, 9, 14, 11, 15, 13, 0, 12]],
    [[2, 3, 1, 6, 5, 7, 4, 6, 9, 8, 11, 10, 13, 15, 14, 12],
     [1, 0, 2, 3, 5, 4, 7, 6, 10, 11, 8, 9, 15, 12, 13, 14],
     [1, 2, 3, 0, 4, 7, 5, 6, 8, 10, 9, 11, 12, 14, 15, 13],
     [2, 1, 0, 3, 5, 7, 6, 4, 8, 10, 13, 9, 13, 14, 12, 15]],
    [[12, 14, 7, 3, 9, 5, 6, 2, 10, 4, 8, 11, 1, 13, 0, 15],
     [0, 11, 7, 3, 15, 5, 6, 2, 8, 9, 10, 1, 12, 13, 14, 4],
     [0, 1, 9, 14, 4, 2, 10, 5, 13, 7, 15, 11, 12, 8, 3, 6],
     [0, 1, 2, 3, 7, 5, 6, 4, 14, 11, 13, 9, 8, 10, 12, 15]],
]

# Expansion permutation (E) table
E = [
    32, 1, 2, 3, 4, 5,
    4, 5, 6, 7, 8, 9,
    8, 9, 10, 11, 12, 13,
    12, 13, 14, 15, 16, 17,
    16, 17, 18, 19, 20, 21,
    20, 21, 22, 23, 24, 25,
    24, 25, 26, 27, 28, 29,
    28, 29, 30, 31, 32, 1,
]

# Modified permutation (P) table
P = [
    16, 7, 20, 21,
    29, 12, 28, 17,
    1, 15, 23, 26,
    5, 18, 31, 10,
    2, 8, 24, 14,
    32, 27, 3, 9,
    19, 13, 30, 6,
    22, 11, 4, 25,
]

# Key permutations (PC-1, PC-2)
PC1 = [
    57, 49, 41, 33, 25, 17, 9,
    1, 58, 50, 42, 34, 26, 18,
    10, 2, 59, 51, 43, 35, 27,
    19, 11, 3, 60, 52, 44, 36,
    63, 55, 47, 39, 31, 23, 15,
    7, 62, 54, 46, 38, 30, 22,
    14, 6, 61, 53, 45, 37, 29,
    21, 13, 5, 28, 20, 12, 4,
]

PC2 = [
    14, 17, 11, 24, 1, 5,
    3, 28, 15, 6, 21, 10,
    23, 19, 12, 4, 26, 8,
    16, 7, 27, 20, 13, 2,
    41, 52, 31, 37, 47, 55,
    30, 40, 51, 45, 33, 48,
    44, 49, 39, 56, 34, 53,
    46, 42, 50, 36, 29, 32,
]

# Left shift schedule for four rounds
SHIFT_SCHEDULE = [1, 1, 2, 2]


def to_bin(value: int, length: int) -> str:
    """Return the binary representation of value padded to length bits."""
    return bin(value)[2:].zfill(length)


def permute(bits: list[str], table: list[int]) -> list[str]:
    """Permute bits according to table (1-indexed)."""
    return [bits[i - 1] for i in table]


def left_shift(bits: list[str], n: int) -> list[str]:
    """Rotate bits left by n positions."""
    return bits[n:] + bits[:n]


def hex_to_bits(hex_string: str) -> str:
    """Convert a 16-character hex string to a 64-bit binary string."""
    if len(hex_string) != 16:
        raise ValueError("hex input must be exactly 16 characters (64 bits).")
    return ''.join(bin(int(ch, 16))[2:].zfill(4) for ch in hex_string.upper())


def bits_to_hex(bit_string: str) -> str:
    """Convert a 64-bit binary string to a 16-character uppercase hex string."""
    if len(bit_string) != 64 or any(ch not in "01" for ch in bit_string):
        raise ValueError("bit string must be exactly 64 characters of '0' or '1'.")
    return ''.join(f"{int(bit_string[i:i + 4], 2):X}" for i in range(0, 64, 4))


def _normalize_bits(value: str | list[str], length: int, label: str) -> list[str]:
    """Ensure value is a list of '0'/'1' strings of the desired length."""
    if isinstance(value, list):
        bits = value
    elif isinstance(value, str):
        bits = list(value)
    else:
        raise TypeError(f"{label} must be a str or list of bit characters.")

    if len(bits) != length or any(bit not in {"0", "1"} for bit in bits):
        raise ValueError(f"{label} must be a {length}-bit sequence.")
    return bits


def generate_subkeys(key_bits: str | list[str]) -> list[list[str]]:
    """Generate four 48-bit subkeys from the 64-bit key (with parity bits)."""
    key = _normalize_bits(key_bits, 64, "key")
    permuted_key = permute(key, PC1)
    left = permuted_key[:28]
    right = permuted_key[28:]

    subkeys: list[list[str]] = []
    for shift in SHIFT_SCHEDULE:
        left = left_shift(left, shift)
        right = left_shift(right, shift)
        combined = left + right
        subkeys.append(permute(combined, PC2))
    return subkeys


def s_box_substitution(bits: list[str]) -> list[str]:
    """Apply the eight weakened S-boxes to 48 input bits."""
    result: list[str] = []
    for box_index in range(8):
        chunk = bits[box_index * 6:(box_index + 1) * 6]
        row = int(chunk[0] + chunk[5], 2)
        col = int(''.join(chunk[1:5]), 2)
        s_value = WEAK_S_BOXES[box_index][row][col]
        result.extend(list(to_bin(s_value, 4)))
    return result


def feistel(right: list[str], subkey: list[str]) -> list[str]:
    """Feistel round function F(R, K)."""
    expanded = permute(right, E)
    xor_result = [str(int(expanded[i]) ^ int(subkey[i])) for i in range(48)]
    substituted = s_box_substitution(xor_result)
    return permute(substituted, P)


def des_encrypt(block_bits: str | list[str], key_bits: str | list[str]) -> str:
    """
    Encrypt a 64-bit block using the custom 4-round DES variant.

    Inputs may be bit strings or lists of bit characters. Returns a 64-bit string.
    """
    block = _normalize_bits(block_bits, 64, "plaintext")
    subkeys = generate_subkeys(key_bits)

    left = block[:32]
    right = block[32:]
    for subkey in subkeys:
        f_out = feistel(right, subkey)
        new_right = [str(int(left[i]) ^ int(f_out[i])) for i in range(32)]
        left, right = right, new_right

    return ''.join(right + left)


def des_decrypt(block_bits: str | list[str], key_bits: str | list[str]) -> str:
    """Decrypt a 64-bit block with the custom 4-round DES variant."""
    block = _normalize_bits(block_bits, 64, "ciphertext")
    subkeys = list(reversed(generate_subkeys(key_bits)))

    left = block[:32]
    right = block[32:]
    for subkey in subkeys:
        f_out = feistel(right, subkey)
        new_right = [str(int(left[i]) ^ int(f_out[i])) for i in range(32)]
        left, right = right, new_right

    return ''.join(right + left)


def des_encrypt_hex(plaintext_hex: str, key_hex: str) -> str:
    """Encrypt a hex-encoded block with a hex-encoded key."""
    return bits_to_hex(
        des_encrypt(hex_to_bits(plaintext_hex), hex_to_bits(key_hex))
    )


def des_decrypt_hex(ciphertext_hex: str, key_hex: str) -> str:
    """Decrypt a hex-encoded block with a hex-encoded key."""
    return bits_to_hex(
        des_decrypt(hex_to_bits(ciphertext_hex), hex_to_bits(key_hex))
    )


if __name__ == "__main__":
    sample_key_hex = "133457799BBCDFF1"
    sample_pt_hex = "0123456789ABCDEF"
    ct_hex = des_encrypt_hex(sample_pt_hex, sample_key_hex)
    recovered_pt_hex = des_decrypt_hex(ct_hex, sample_key_hex)

    print("Plaintext :", sample_pt_hex)
    print("Ciphertext:", ct_hex)
    print("Decrypted :", recovered_pt_hex)
