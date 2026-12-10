# log in to Snowflake
import os
import snowflake.connector
from cryptography.hazmat.primitives import serialization
from dotenv import load_dotenv

load_dotenv()


def get_connection(**overrides):
    with open(os.environ["SNOWFLAKE_PRIVATE_KEY_FILE"], "rb") as f:
        key = serialization.load_pem_private_key(f.read(), password=None)
    private_key = key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    params = dict(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        private_key=private_key,
        warehouse="GEOPULSE_WH",
        database="GEOPULSE",
        schema="RAW",
    )
    params.update(overrides)
    return snowflake.connector.connect(**params)