"""Owned native PostgreSQL TLS profile using existing certificate/client libraries."""
from datetime import datetime, timedelta, timezone
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from uuid import uuid4

from scripts.verify_nawa_pg_identity import need, owned_path
from scripts.verify_nawa_identity import summarize_junit


def validate_tls_candidate(plan, parent, revision, ancestor, changes, blobs, expected, dirty):
    need(type(plan["format_version"]) is int and plan["format_version"] == 1 and plan["classification"] == "owned_native_postgres_database_tls"
         and plan["postgres_major"] == 18 and plan["sslmode"] == "verify-full"
         and plan["server_hostssl_only"] is True and plan["system_trust_store_modified"] is False
         and plan["deployment_authorized"] is False, "database_tls_scope_changed")
    path = "portal/tests/integration/test_postgres_database_tls.py"
    selected = plan["source"]
    need(selected["repository"] == parent["source"]["repository"]
         and selected["parent_revision"] == parent["source"]["test_revision"]
         and revision == selected["test_revision"] and ancestor == selected["parent_revision"] and not dirty,
         "database_tls_source_changed")
    need(selected["added_test_path"] == path and changes == ["A\t" + path]
         and blobs == {**expected, path: selected["test_git_blob_sha"]}, "database_tls_reviewed_files_changed")
    return True


def database_uri(database, user, password, port, profile, *, driver=False, application="nawa_identity_observer"):
    need((re.fullmatch(r"nawa_identity_[a-f0-9]{12}", database) is not None
          or (database == "postgres" and user == "nawa_identity_admin"))
         and user in {"nawa_identity_admin", "nawa_identity_app"} and re.fullmatch(r"[a-f0-9]{48}", password) is not None
         and type(port) is int and 1024 <= port <= 65535, "database_tls_connection_scope_changed")
    ca_input = Path(profile["ca_file"])
    ca = ca_input.resolve()
    need(ca.is_file() and not ca_input.is_symlink() and profile["sslmode"] == "verify-full", "database_tls_ca_required")
    need(application in {"nawa_identity_observer", "nawa_identity_ordering_app"}, "database_tls_application_scope_changed")
    query = urlencode({"sslmode": "verify-full", "sslrootcert": ca.as_posix(),
                       "connect_timeout": "2", "application_name": application})
    protocol = "postgresql+psycopg" if driver else "postgresql"
    return f"{protocol}://{user}:{password}@127.0.0.1:{port}/{database}?" + query


def prepare_tls(private, cluster):
    owned_path(private, cluster)
    need(Path(cluster).resolve() == (Path(private) / "cluster").resolve(), "owned_cluster_required")
    # Both packages are already in the application's hash-locked development environment.
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
    directory = owned_path(private, private / "tls")
    directory.mkdir(mode=0o700)
    now = datetime.now(timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Synthetic owned PostgreSQL lab CA")])
    ca = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name).public_key(ca_key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=1))
          .not_valid_after(now+timedelta(hours=1)).add_extension(x509.BasicConstraints(ca=True, path_length=0), True)
          .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, None, None), True)
          .sign(ca_key, hashes.SHA256()))
    server = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")]))
              .issuer_name(ca_name).public_key(server_key.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(hours=1))
              .add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
              .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), False)
              .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False)
              .add_extension(x509.KeyUsage(True, False, True, False, False, False, False, None, None), True)
              .sign(ca_key, hashes.SHA256()))
    ca_file, certificate, key_file = directory / "ca.pem", directory / "server.pem", directory / "server.key"
    for path, raw in ((ca_file, ca.public_bytes(serialization.Encoding.PEM)),
                      (certificate, server.public_bytes(serialization.Encoding.PEM)),
                      (key_file, server_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                         serialization.NoEncryption()))):
        with path.open("xb") as output:
            output.write(raw)
        path.chmod(0o600)
    def literal(path):
        return "'" + path.as_posix().replace("'", "''") + "'"
    with (cluster / "postgresql.conf").open("a", encoding="utf-8") as config:
        config.write("\nssl = on\nssl_min_protocol_version = 'TLSv1.2'\nssl_cert_file = " + literal(certificate)
                     + "\nssl_key_file = " + literal(key_file) + "\n")
    (cluster / "pg_hba.conf").write_text("hostssl all all 127.0.0.1/32 scram-sha-256\n", encoding="utf-8")
    # CA signing key is never serialized. Only the server's private key is needed by this cluster.
    return {"ca_file": ca_file, "directory": directory, "sslmode": "verify-full",
            "metadata": {"ca_sha256": hashlib.sha256(ca_file.read_bytes()).hexdigest(),
                         "server_certificate_sha256": hashlib.sha256(certificate.read_bytes()).hexdigest(),
                         "certificate_lifetime_hours": 1, "server_hostssl_only": True,
                         "system_trust_store_modified": False, "certificate_profile": "synthetic_lab_only"}}


def validate_tls_result(result):
    need(result["database_tls_handshake_verified"] is True and result["database_sslmode"] == "verify-full"
         and result["negotiated_protocol"] in {"TLSv1.2", "TLSv1.3"}
         and isinstance(result["negotiated_cipher"], str) and bool(result["negotiated_cipher"])
         and all(result[key] is True for key in ("server_tls_settings_verified", "authenticated_application_request_verified",
             "session_write_and_logout_verified", "fresh_session_verified", "runtime_role_checked", "schema_checked"))
         and result["inbound_tls_handshake_verified"] is False
         and result["external_identity_provider_verified"] is False, "database_tls_acceptance_failed")
    return True


def run_tls(*, source, deployment, private, admin, uri, command, child_environment,
            admin_password, app_password, profile):
    import psycopg
    from psycopg import sql
    case = private / "case-database-tls"
    case.mkdir()
    name = "nawa_identity_" + uuid4().hex[:12]
    marker = json.loads((private / "ownership.json").read_text())["marker"]
    admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    admin.execute(sql.SQL("COMMENT ON DATABASE {} IS {}").format(sql.Identifier(name), sql.Literal(marker)))
    env = child_environment(private / "volatile" / uuid4().hex, os.environ)
    env.update(DATABASE_URL=uri(name, "nawa_identity_admin", admin_password, True),
               NAWA_IDENTITY_PG_ADMIN_URL=uri(name, "nawa_identity_admin", admin_password, True),
               NAWA_IDENTITY_PG_RUNTIME_URL=uri(name, "nawa_identity_app", app_password, True, "nawa_identity_ordering_app"),
               NAWA_IDENTITY_PG_MARKER=marker, NAWA_IDENTITY_SCHEMA_HEAD=deployment["migration"]["expected_schema"],
               NAWA_DATABASE_TLS_CA_FILE=str(profile["ca_file"]), NAWA_DATABASE_TLS_CA_SHA256=profile["metadata"]["ca_sha256"],
               NAWA_DATABASE_TLS_CASE=str(case))
    command([sys.executable, "-I", "-B", "-m", "alembic", "upgrade", "head"], cwd=source / "portal", environment=env)
    with psycopg.connect(uri(name, "nawa_identity_admin", admin_password), autocommit=True) as db:
        server_settings = (db.execute("SHOW ssl").fetchone()[0] == "on"
                           and db.execute("SHOW ssl_min_protocol_version").fetchone()[0] == "TLSv1.2")
        need(server_settings, "owned_server_tls_settings_not_applied")
        db.execute("GRANT USAGE ON SCHEMA public TO nawa_identity_app")
        db.execute("GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA public TO nawa_identity_app")
        db.execute("GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO nawa_identity_app")
    junit = case / "tls-junit.xml"
    command([sys.executable, "-I", "-B", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider",
             "--basetemp", case / "pytest", "--junitxml", junit,
             "tests/integration/test_postgres_database_tls.py"], cwd=source / "portal", environment=env)
    junit.write_text(junit.read_text(encoding="utf-8").replace(admin_password, "<redacted>").replace(app_password, "<redacted>"),
                     encoding="utf-8")
    summarize_junit(junit, 1)
    result = json.loads((case / "database-tls-result.json").read_text())
    result["server_tls_settings_verified"] = server_settings
    validate_tls_result(result)
    return {**result, "junit_sha256": hashlib.sha256(junit.read_bytes()).hexdigest()}
