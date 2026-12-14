"""Print a new Ed25519 signing key for AGNOHIRE_LICENSE_SIGNING_KEY and its public key (PEM).

    docker compose exec platform-api python -m scripts.generate_license_key

Keep the private line secret (it signs every exported license). The public key is what a self-hosted
install uses to verify a license file; it is also served at GET /api/v1/platform/license-public-key.
"""

import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

key = Ed25519PrivateKey.generate()
seed = key.private_bytes(
    serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()
)
print("AGNOHIRE_LICENSE_SIGNING_KEY=" + base64.urlsafe_b64encode(seed).decode("ascii"))
print(
    key.public_key()
    .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    .decode("ascii")
)
