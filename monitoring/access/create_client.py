from datetime import datetime, timezone, timedelta
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

folder = Path("artifacts/grafana-local")
folder.mkdir(exist_ok=True)
if (folder/"client.key").exists():
    raise SystemExit("Existing certificate, no action")
now = datetime.now(timezone.utc)
def cert(name, key, signer, issuer=None):
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    c = (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer.subject if issuer else subject)
         .public_key(key.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(now-timedelta(minutes=10)).not_valid_after(now+timedelta(days=30))
         .add_extension(x509.BasicConstraints(ca=issuer is None,path_length=None),critical=True))
    if issuer:
        c=c.add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH]),critical=False)
    return c.sign(signer,hashes.SHA256())

authority=ec.generate_private_key(ec.SECP256R1())
ca=cert("Heart local CA",authority,authority)
key=ec.generate_private_key(ec.SECP256R1())
client=cert("Heart local viewer",key,authority,ca)
pem=serialization.Encoding.PEM
(folder/"client-ca.crt").write_bytes(ca.public_bytes(pem))
(folder/"client.crt").write_bytes(client.public_bytes(pem))
(folder/"client.key").write_bytes(key.private_bytes(pem,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
print("Expires",client.not_valid_after_utc)
