"""Scenario buffer cipher used by RSC item.dat."""

AUC_DATA_TABLE = bytes.fromhex(
    "af7ef5e7ddf9beeeedbecfbe9fbb7be7e75ff5eef5eebef6edfa773fe79feb3ff3f3def377ddf3e77eeeeddde7f53feb3f3f7d77fad7ebedeee77eaf9fbbf3fcdedebede7ef99ff5bdfc7df9debddbde6ffce7afbd5f7d6f7b77bdf6dbaff6b76fb7bbcf9f5ff57dfa7e7be7f5dd5fcf77ebdef55f6f779fafee7b6fcfddddbefa9fcf7dcfbe7bfcf5dbdee7eef9f9ddf3def5cf6fcfdbbbfafcf9f6e7dbfcf3b7cf6fddd7f9bb7dbddd3f5fdef67ee7fabecfe7affabefaebbeafe7bedef93ff36fcf6fb7b7eef6cff39fdb7bd7ebed3fedf377af0000004000000048000000d45aae3f040000006f000000400000004900000045000000fdfe0000090000000800000064000000640000007b7db7bdafbb3f7ddbafeeb77e7ef67777bbe7779f7bf67df5f56f5fed7edef3f5f59fdef3fcebf95faff3d7fadd5fbbebe7d7d7f3d77b7df5ebbbf57eddfacfedfafaf6eef66f007b7db7bdafbb3f7ddbafeeb77e7ef67777bbe7779f7bf67df5f56f5fed7edef3f5f59fdef3fcebf95faff3d7fadd5fbbebe7d7d7f3d77b7df5ebbbf57eddfacfedfafaf6eef66f00d0c07c00c0c07c00b4c07c00a8c07c00a0c07c0098c07c00a0317d00"
)
XOR_KEYS = bytes.fromhex(
    "00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000003f5fb77de7cffa5fdbcfafdd7eebeeed7ede77cf7ed7eeb7bd6f9f7dbee7ed6fddeddbf3dbaf3fdbeed77ddd6f9f6faf7e5f3f7efa77befa9fe7e7bbddddede7ee9f7beeaf5fafbdbb7e6f7dcff39f9fb7ddd7ed7dbbdbbbdb9fedbbbbebdeafdb5ffa6fb7cfbedeafb7ddb7af6fdeebe76f3ff3faf3bbfc7edd7ee77eb7beeefaf9b75f7bed3f7b6fb7d76ffc9f"
)


def generate_scenario_decode_key(seed: int) -> int:
    if seed == -1:
        return 0
    return 2 - (1 if seed != 1 else 0)


def decode_scenario_buffer(data: bytes, decode_key: int) -> bytes:
    """Symmetric XOR stream cipher; encoding and decoding are identical."""
    if not data:
        return b""
    table_offset = ((decode_key * 9) << 3) - decode_key
    result = bytearray(len(data))
    counter = 0
    for i, byte in enumerate(data):
        idx = counter + table_offset
        mask = (AUC_DATA_TABLE[idx % len(AUC_DATA_TABLE)] + XOR_KEYS[idx % len(XOR_KEYS)]) & 0xFF
        result[i] = byte ^ mask
        counter += 1
        if counter >= 0x47:
            counter = 0
    return bytes(result)
