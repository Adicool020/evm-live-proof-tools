import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from evm_live_proof import ecrecover, live_call


class KeccakTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(
            ecrecover.keccak256(b"").hex(),
            "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470",
        )

    def test_abc(self):
        self.assertEqual(
            ecrecover.keccak256(b"abc").hex(),
            "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45",
        )


class RecoverTest(unittest.TestCase):
    def test_recovers_known_vector(self):
        # personal_sign("test") by private key 1, RFC 6979 deterministic.
        # Address for key 1: 0x7e5f4552091a69125d5dfcb7b8c2659029395bdf
        msg, sig_hex = sign_for_test(b"test", 1)
        recovered = ecrecover.recover(msg, bytes.fromhex(sig_hex))
        self.assertEqual(recovered.lower(), "0x7e5f4552091a69125d5dfcb7b8c2659029395bdf")


def sign_for_test(msg, priv):
    """Deterministic ECDSA signing for test vectors only. Never use with
    real keys: the nonce derivation here is simplified for tests."""
    import hashlib
    import hmac as hmac_mod

    P = 2**256 - 2**32 - 977
    N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    G = (
        0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
        0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
    )

    def add(a, b):
        if a is None:
            return b
        if b is None:
            return a
        x1, y1 = a
        x2, y2 = b
        if x1 == x2 and (y1 + y2) % P == 0:
            return None
        slope = ((3 * x1 * x1) * pow(2 * y1, -1, P)) % P if a == b else ((y2 - y1) * pow(x2 - x1, -1, P)) % P
        x3 = (slope * slope - x1 - x2) % P
        return x3, (slope * (x1 - x3) - y1) % P

    def mul(n, point):
        result = None
        while n:
            if n & 1:
                result = add(result, point)
            point = add(point, point)
            n >>= 1
        return result

    digest = ecrecover.keccak256(b"\x19Ethereum Signed Message:\n" + str(len(msg)).encode() + msg)
    z = int.from_bytes(digest, "big")
    # RFC 6979 with HMAC-SHA256
    x = priv.to_bytes(32, "big")
    h1 = (z % N).to_bytes(32, "big")
    v = b"\x01" * 32
    k = b"\x00" * 32
    k = hmac_mod.new(k, v + b"\x00" + x + h1, hashlib.sha256).digest()
    v = hmac_mod.new(k, v, hashlib.sha256).digest()
    k = hmac_mod.new(k, v + b"\x01" + x + h1, hashlib.sha256).digest()
    v = hmac_mod.new(k, v, hashlib.sha256).digest()
    while True:
        v = hmac_mod.new(k, v, hashlib.sha256).digest()
        nonce = int.from_bytes(v, "big")
        if 1 <= nonce < N:
            break
        k = hmac_mod.new(k, v + b"\x00", hashlib.sha256).digest()
        v = hmac_mod.new(k, v, hashlib.sha256).digest()
    point = mul(nonce, G)
    r = point[0] % N
    s = (pow(nonce, -1, N) * (z + r * priv)) % N
    rec_id = point[1] & 1
    if s > N // 2:
        s = N - s
        rec_id ^= 1
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big") + bytes([27 + rec_id])
    return msg, sig.hex()


class LiveCallTest(unittest.TestCase):
    def test_only_read_only_methods_in_source(self):
        source = pathlib.Path(live_call.__file__).read_text()
        for forbidden in ("eth_sendTransaction", "eth_sendRawTransaction", "personal_sign", "eth_sign"):
            self.assertNotIn(forbidden, source)

    def test_do_eth_call_shape(self):
        seen = {}

        def fake_rpc(url, method, params, retries=3):
            seen["method"] = method
            seen["params"] = params
            return {"ok": True, "result": "0x"}

        original = live_call.rpc_call
        live_call.rpc_call = fake_rpc
        try:
            out = live_call.do_eth_call(
                "https://example.invalid",
                {"name": "probe", "to": "0x0000000000000000000000000000000000000000", "data": "0x18160ddd"},
            )
        finally:
            live_call.rpc_call = original
        self.assertEqual(seen["method"], "eth_call")
        self.assertTrue(out["ok"])
        self.assertEqual(out["name"], "probe")


if __name__ == "__main__":
    unittest.main()
