# Create an RSA key pair for Snowflake
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

Path(".keys").mkdir(exist_ok=True)
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

Path(".keys/snowflake_key.p8").write_bytes(key.private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.PKCS8,
    serialization.NoEncryption()))

pub = key.public_key().public_bytes(
    serialization.Encoding.PEM,
    serialization.PublicFormat.SubjectPublicKeyInfo).decode()
Path(".keys/snowflake_key.pub").write_text(pub)

# Snowflake wants only the base64 body, without the BEGIN/END lines
body = "".join(pub.strip().splitlines()[1:-1])
print("Copy this line into the ALTER USER command:\n")
print(body)