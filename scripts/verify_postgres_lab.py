"""Isolated loopback PostgreSQL acceptance. Never accepts an existing database URL."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime,timedelta,timezone
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import subprocess
from tempfile import mkdtemp

class LabError(RuntimeError):
    pass


ROOT=Path(__file__).resolve().parents[1]
TABLES=("demo_workspace_binding","demo_case","demo_history","demo_draft","demo_draft_decision",
        "demo_case_actor","demo_draft_actor","demo_review_actor","demo_case_request")


def verify_transaction_timeouts(database, url, require):
    """Exercise only the fresh cluster created by run_lab, never an operator DSN."""
    import psycopg
    from time import perf_counter
    observations = {}
    with psycopg.connect(url) as connection:
        connection.execute("CREATE TABLE securecloud_timeout_probe(id INTEGER PRIMARY KEY, value INTEGER NOT NULL)")
        connection.execute("INSERT INTO securecloud_timeout_probe VALUES (1,0)")
    try:
        with database.connect() as connection:
            connection.execute("BEGIN")
            require("timeout_setup_preserves_repeatable_read",
                    connection.execute("SHOW transaction_isolation").fetchone()[0] == "repeatable read")
            require("application_statement_and_lock_limits",
                    connection.execute("SHOW statement_timeout").fetchone()[0] == "5s"
                    and connection.execute("SHOW lock_timeout").fetchone()[0] == "2s")
        started = perf_counter()
        try:
            with database.connect() as connection:
                connection.execute("INSERT INTO securecloud_timeout_probe VALUES (2,1)")
                connection.execute("SELECT pg_sleep(10)")
        except RuntimeError as error:
            require("server_statement_timeout", getattr(error.__context__, "sqlstate", None) == "57014")
            require("timeout_diagnostic_sanitized", str(error) ==
                    "PostgreSQL operation failed; inspect private database diagnostics")
        else:
            require("server_statement_timeout", False)
        observations["statement_cancel_seconds"] = round(perf_counter() - started, 3)
        with psycopg.connect(url) as connection:
            require("timed_out_transaction_rolled_back",
                    connection.execute("SELECT COUNT(*) FROM securecloud_timeout_probe WHERE id=2").fetchone()[0] == 0)
        with psycopg.connect(url) as holder:
            holder.execute("UPDATE securecloud_timeout_probe SET value=1 WHERE id=1")
            started = perf_counter()
            try:
                with database.connect() as waiter:
                    waiter.execute("UPDATE securecloud_timeout_probe SET value=99 WHERE id=1")
            except RuntimeError as error:
                require("server_lock_timeout", getattr(error.__context__, "sqlstate", None) == "55P03")
            else:
                require("server_lock_timeout", False)
            observations["lock_cancel_seconds"] = round(perf_counter() - started, 3)
        with database.connect() as connection:
            require("lock_waiter_did_not_write",
                    connection.execute("SELECT value FROM securecloud_timeout_probe WHERE id=1").fetchone()[0] == 1)
            connection.execute("UPDATE securecloud_timeout_probe SET value=2 WHERE id=1")
        with database.connect() as connection:
            require("new_transaction_recovers_after_timeouts",
                    connection.execute("SELECT value FROM securecloud_timeout_probe WHERE id=1").fetchone()[0] == 2)
        return observations
    finally:
        with psycopg.connect(url) as connection:
            connection.execute("DROP TABLE securecloud_timeout_probe")


def run_lab(bin_dir,output):
    import psycopg
    from psycopg import sql
    from psycopg.rows import dict_row
    from psycopg.conninfo import make_conninfo
    from fastapi.testclient import TestClient
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    import jwt
    from securecloud.app import create_app
    from securecloud.access import AccessSettings
    from securecloud.review_package import describe_package
    if output.exists():raise ValueError("Use a new acceptance output path")
    base=(ROOT/".local").resolve()
    if not base.is_relative_to(ROOT.resolve()):raise ValueError("Local lab directory must remain inside the project")
    base.mkdir(exist_ok=True)
    directory=Path(mkdtemp(prefix="postgres-lab-",dir=base)).resolve()
    assert directory.parent==base and directory.name.startswith("postgres-lab-")
    extension=".exe" if os.name=="nt" else ""
    binaries={name:Path(bin_dir).resolve()/(name+extension) for name in ("initdb","pg_ctl","pg_dump","pg_restore")}
    if not all(p.is_file() for p in binaries.values()):raise ValueError("Required PostgreSQL binaries unavailable")
    source_id=describe_package(ROOT)["content_id"]
    cluster=directory/"cluster";log=directory/"server.log";password_file=directory/"password.txt"
    password=secrets.token_urlsafe(24);password_file.write_text(password+"\n",encoding="utf-8")
    previous_password=os.environ.get("PGPASSWORD");os.environ["PGPASSWORD"]=password
    child_env={**os.environ,"PGPASSWORD":password}
    flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
    checks={};started=False;stopped=True;cleanup=False
    def command(name,args):
        # A Windows daemon can retain pipe handles after pg_ctl exits. Use files, not PIPE.
        with (directory/(name+"-command.log")).open("a",encoding="utf-8") as output_log:
            result=subprocess.run([str(binaries[name]),*map(str,args)],env=child_env,stdout=output_log,
                                  stderr=subprocess.STDOUT,creationflags=flags,timeout=60)
        if result.returncode:raise LabError("PostgreSQL lab command failed: "+name)
    def require(name,value):
        checks[name]=bool(value)
        if not value:raise LabError("PostgreSQL lab check failed: "+name)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1",0));port=listener.getsockname()[1]
    def dsn(name):
        # Database accepts a PostgreSQL URI; password stays in this lab process environment.
        return f"postgresql://securecloud_lab@127.0.0.1:{port}/{name}?sslmode=disable&connect_timeout=5"
    def pg_rows(connection):
        result={}
        for table in TABLES:
            cursor=connection.execute(sql.SQL("SELECT * FROM {}").format(sql.Identifier(table)))
            result[table]=sorted([dict(r) for r in cursor.fetchall()],key=lambda r:json.dumps(r,sort_keys=True))
        return result
    try:
        command("initdb",["-D",cluster,"--username=securecloud_lab","--pwfile",password_file,
                          "--auth=scram-sha-256","--encoding=UTF8","--no-locale"])
        started=True;stopped=False
        command("pg_ctl",["-D",cluster,"-l",log,"-o",f"-h 127.0.0.1 -p {port} -c shared_buffers=16MB -c max_connections=20 -c unix_socket_directories=''","-w","start"])
        with psycopg.connect(dsn("postgres"),autocommit=True) as admin:
            for name in ("securecloud_main","securecloud_restored"):
                admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
            engine_version=admin.execute("SHOW server_version").fetchone()[0]
        private_key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=private_key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        settings=AccessSettings("bearer",public,"urn:securecloud:postgres-lab","postgres-lab-api","GENERATED-PG-LAB")
        def headers(role="analyst",subject=None,workspace="GENERATED-PG-LAB",request_key=None,roles=None):
            now=datetime.now(timezone.utc)
            values={"Authorization":"Bearer "+jwt.encode({"sub":subject or "generated-"+role,"roles":roles or [role],"iss":settings.issuer,
                "aud":settings.audience,"iat":now,"exp":now+timedelta(minutes=5),"workspace_id":workspace},private_key,algorithm="RS256")}
            if request_key:values["Idempotency-Key"]=request_key
            return values
        def app_for(name):
            return create_app(directory/"unused.sqlite",access_settings=settings,database_url=dsn(name),allow_external_connections=True)
        def exercise(client,key_name):
            payload={"event_id":"EVT-DEMO-02","note":"Generated PostgreSQL lab record"}
            actor=headers(request_key=key_name)
            first=client.post("/api/cases",headers=actor,json=payload)
            require("case_creation_"+key_name,first.status_code==201)
            case=first.json()["id"]
            replay=client.post("/api/cases",headers=actor,json=payload)
            require("case_retry_"+key_name,replay.status_code==200 and replay.json()==first.json())
            require("payload_conflict_"+key_name,client.post("/api/cases",headers=actor,json={**payload,"note":"Different generated payload"}).status_code==409)
            require("draft_creation_"+key_name,client.post(f"/api/cases/{case}/drafts",headers=actor).status_code==201)
            body={"decision":"accepted_demo","rationale":"Generated local lab review"}
            require("self_review_denied_"+key_name,client.post(f"/api/cases/{case}/drafts/1/review",headers=headers(subject="generated-analyst",roles=["analyst","reviewer"]),json=body).status_code==403)
            require("draft_review_"+key_name,client.post(f"/api/cases/{case}/drafts/1/review",headers=headers("reviewer"),json=body).status_code==200)
            require("case_review_"+key_name,client.post(f"/api/cases/{case}/demo-review",headers=headers("reviewer"),json={"decision":"approved","rationale":"Generated local lab review"}).status_code==200)
            return first.json(),payload,actor
        sqlite_path=directory/"source.sqlite"
        with TestClient(create_app(sqlite_path,access_settings=settings,allow_external_connections=False)) as source_client:
            original,payload,actor=exercise(source_client,"sqlite-source")
            sqlite_audit=source_client.get("/api/workflow-audit",headers=headers("viewer")).json()
        with closing(sqlite3.connect(sqlite_path)) as source:
            source.row_factory=sqlite3.Row
            sqlite_rows={table:[dict(row) for row in source.execute("SELECT * FROM "+table)] for table in TABLES}
        pg_app=app_for("securecloud_main")
        from securecloud.persistence import Database
        timeout_observations=verify_transaction_timeouts(
            Database(directory/"unused.sqlite",url=dsn("securecloud_main"),allow_external=True),
            dsn("securecloud_main"),require)
        with psycopg.connect(dsn("securecloud_main"),row_factory=dict_row) as target:
            require("fresh_target_has_no_cases",target.execute("SELECT COUNT(*) AS n FROM demo_case").fetchone()["n"]==0)
            for table in reversed(TABLES):target.execute(sql.SQL("DELETE FROM {}").format(sql.Identifier(table)))
            for table in TABLES:
                for row in sqlite_rows[table]:
                    target.execute(sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(sql.Identifier(table),
                        sql.SQL(",").join(map(sql.Identifier,row)),sql.SQL(",").join(sql.Placeholder() for _ in row)),list(row.values()))
            target.execute("SELECT setval(pg_get_serial_sequence('demo_history','id'),(SELECT COALESCE(MAX(id),1) FROM demo_history),(SELECT COUNT(*)>0 FROM demo_history))")
            expected={table:sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)) for table,rows in sqlite_rows.items()}
            require("sqlite_migration_parity",pg_rows(target)==expected)
        with TestClient(pg_app) as client:
            readiness=client.get("/api/operations/readiness",headers=headers("viewer"))
            require("selected_postgres_readiness",readiness.status_code==200 and readiness.json()["database"]=={"kind":"postgresql","query_ok":True,"required_tables_present":True} and not readiness.json()["can_read_metrics"])
            require("audit_parity",client.get("/api/workflow-audit",headers=headers("viewer")).json()==sqlite_audit)
            migrated=client.post("/api/cases",headers=actor,json=payload)
            require("migrated_receipt_replays",migrated.status_code==200 and migrated.json()==original)
            second,second_payload,second_actor=exercise(client,"postgres-case")
            require("bound_workspace_enforced",client.get("/api/cases",headers=headers(workspace="OTHER-WORKSPACE")).status_code==401)
            require("viewer_write_denied",client.post("/api/cases",headers=headers("viewer"),json=payload).status_code==403)
            require("case_retry_parity",client.post("/api/cases",headers=second_actor,json=second_payload).status_code==200)
            require("separate_review_enforced",checks["self_review_denied_postgres-case"] and checks["draft_review_postgres-case"])
            wrong=AccessSettings("bearer",public,settings.issuer,settings.audience,"OTHER-WORKSPACE")
            try:
                create_app(directory/"unused.sqlite",access_settings=wrong,database_url=dsn("securecloud_main"),allow_external_connections=True)
            except ValueError:
                checks["wrong_deployment_cannot_reopen"]=True
            else:
                require("wrong_deployment_cannot_reopen",False)
            race_headers=headers(request_key="postgres-race")
            with TestClient(app_for("securecloud_main")) as other,ThreadPoolExecutor(max_workers=2) as executor:
                responses=list(executor.map(lambda c:c.post("/api/cases",headers=race_headers,json=payload),[client,other]))
            require("concurrent_request_receipt",sorted(r.status_code for r in responses)==[200,201] and responses[0].json()==responses[1].json())
            original_audit=client.get("/api/workflow-audit",headers=headers("viewer")).json()
        with psycopg.connect(dsn("securecloud_main"),row_factory=dict_row) as connection:
            before_dump=pg_rows(connection)
        dump=directory/"snapshot.dump"
        command("pg_dump",["--dbname",dsn("securecloud_main"),"--format=custom","--no-owner","--no-privileges","--file",dump])
        command("pg_restore",["--dbname",dsn("securecloud_restored"),"--no-owner","--no-privileges",dump])
        restored_app=app_for("securecloud_restored")
        with psycopg.connect(dsn("securecloud_restored"),row_factory=dict_row) as connection:
            require("dump_restore_parity",pg_rows(connection)==before_dump)
        with TestClient(restored_app) as restored:
            replay=restored.post("/api/cases",headers=second_actor,json=second_payload)
            require("restored_receipt_and_audit",replay.status_code==200 and replay.json()==second and restored.get("/api/workflow-audit",headers=headers("viewer")).json()==original_audit)
            require("restored_sequence_accepts_new_case",restored.post("/api/cases",headers=headers(request_key="after-restore"),json=payload).status_code==201)
        with psycopg.connect(dsn("securecloud_main"),row_factory=dict_row) as connection:
            require("source_unchanged_by_restore",pg_rows(connection)==before_dump)
        require("selected_source_unchanged",describe_package(ROOT)["content_id"]==source_id)
        aggregate={"tables":len(TABLES),"source_cases":len(before_dump["demo_case"]),"source_receipts":len(before_dump["demo_case_request"])}
    finally:
        if started:
            try:
                command("pg_ctl",["-D",cluster,"-m","fast","-w","stop"]);stopped=True
            except Exception:
                stopped=False
        if previous_password is None:os.environ.pop("PGPASSWORD",None)
        else:os.environ["PGPASSWORD"]=previous_password
        assert directory.parent==base and directory.is_relative_to(base)
        if stopped:
            shutil.rmtree(directory);cleanup=True
    report={"format_version":1,"classification":"isolated_postgresql_acceptance","source_id":source_id,
            "recorded_at":datetime.now(timezone.utc).isoformat(),"python":__import__("platform").python_version(),
            "driver":psycopg.__version__,"engine":engine_version,"checks":checks,"aggregate":aggregate,
            "timeout_observations":timeout_observations,
            "passed":all(checks.values()) and cleanup,"production_ready":False,"temporary_cluster_retained":not cleanup,
            "existing_database_connections":0,"external_provider_connections":0,
            "scope":"Fresh password-protected loopback cluster and generated records only. No system service, existing PostgreSQL database or active application workspace is used. Local engine/migration/dump-restore evidence is not enterprise deployment or independent approval."}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("x",encoding="utf-8") as file:json.dump(report,file,indent=2)
    print(json.dumps(report),flush=True)
    return report["passed"]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin-dir",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    try:
        return 0 if run_lab(args.bin_dir,args.output) else 1
    except LabError as error:
        print(str(error),flush=True)
        return 1
    except Exception as error:
        print("Isolated PostgreSQL acceptance did not complete: "+type(error).__name__,flush=True)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
