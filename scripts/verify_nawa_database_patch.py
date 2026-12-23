"""Bounded package/helper checks for the existing PostgreSQL reference image."""
import hashlib
import re

PACKAGES = {"busybox": "1.38.0-r12", "busybox-binsh": "1.38.0-r12",
            "ssl_client": "1.38.0-r12", "krb5-libs": "1.22.5-r0"}


def need(value, message):
    if not value:
        raise RuntimeError(message)


def package_versions(text):
    result = {}
    for line in text.splitlines():
        match = re.fullmatch(r"(.+?)-([0-9].*)", line.strip())
        need(match is not None and match[1] not in result, "invalid_apk_inventory")
        result[match[1]] = match[2]
    need(bool(result), "empty_apk_inventory")
    return result


def validate_patch(before, after, build):
    need(build["source_revision"] == "29b939aa5bd4dc588af765b8248f6e39150d2565"
         and build["go_version"] == "go1.27.5" and build["gosu_version"] == "1.20"
         and build["repeat_build_equal"] is True and build["upstream_source_clean"] is True
         and build["module_checksums_verified"] is True and build["cgo_enabled"] is False
         and build["target"] == "linux/amd64", "unapproved_database_helper_build")
    need(re.fullmatch("[a-f0-9]{64}", build["artifact_sha256"]) is not None
         and after["gosu_sha256"] == build["artifact_sha256"], "database_helper_artifact_mismatch")
    need(before["gosu_sha256"] == "b1892636c281590f34bc63c1118f058cd9de66c4ea463772e3909672d8b302ac",
         "unexpected_baseline_helper")
    need(before["postgres_version"] == after["postgres_version"] == "postgres (PostgreSQL) 17.12",
         "postgres_engine_version_changed")
    need(before["local_manifest"] == after["local_manifest"] and bool(before["local_manifest"]),
         "postgres_engine_or_entrypoint_files_changed")
    need(before["gosu_version"] == "1.20 (go1.24.6 on linux/amd64; gc)"
         and after["gosu_version"] == "1.20 (go1.27.5 on linux/amd64; gc)", "wrong_gosu_source_or_toolchain")
    old, new = before["packages"], after["packages"]
    need(set(old) == set(new), "apk_package_set_changed")
    need({key: value for key, value in new.items() if key not in PACKAGES}
         == {key: value for key, value in old.items() if key not in PACKAGES}, "unrelated_apk_package_changed")
    need(all(new.get(key) == value for key, value in PACKAGES.items()), "apk_fix_selection_mismatch")
    return {"postgres_version": after["postgres_version"], "gosu_version": after["gosu_version"],
            "gosu_sha256": after["gosu_sha256"], "postgres_files_manifest_sha256":
                hashlib.sha256(after["local_manifest"].encode()).hexdigest(),
            "only_selected_packages_and_gosu_changed": True, "packages": PACKAGES,
            "builder_identity_authenticated": False}


def owned_volume(mounts, metadata, project):
    selected = [m for m in mounts if m.get("Destination") == "/var/lib/postgresql/data"]
    need(len(selected) == 1 and selected[0].get("Type") == "volume", "database_source_must_be_owned_volume")
    name = selected[0]["Name"]
    need(metadata.get("Name") == name and metadata.get("Labels", {}).get("com.docker.compose.project") == project,
         "database_volume_ownership_mismatch")
    return name


def restore_database(docker, compose, model, override, project, identifier, private,
                     application_services=("web", "worker", "api"), target_image=None):
    """Quiesce an owned generated workload, destroy only its DB volume, restore into empty storage."""
    import json
    from time import monotonic
    backup = private / "database.dump"
    container_backup = "/tmp/nawa-owned-logical-backup.dump"
    if application_services:
        compose("stop", "--timeout", "30", *application_services, timeout=120)
    def query(container, sql):
        return docker("exec", container, "psql", "-X", "-A", "-t", "-U", "nawa", "-d", "nawa", "-c", sql)
    def fingerprint(container):
        tables = query(container, "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename").splitlines()
        need(tables and all(re.fullmatch("[a-z_][a-z0-9_]*", table) for table in tables), "unexpected_public_table_inventory")
        digest, counts = hashlib.sha256(), {}
        for table in tables:
            text = query(container, 'SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text),'
                         "'[]'::jsonb)::text FROM public.\"" + table + '" AS t')
            rows = json.loads(text)
            counts[table] = len(rows)
            digest.update(table.encode() + b"\0" + text.encode() + b"\0")
        sequences = query(container, "SELECT coalesce(jsonb_agg(to_jsonb(s) ORDER BY s.sequencename),'[]'::jsonb)::text "
                          "FROM pg_sequences s WHERE schemaname='public'")
        return {"table_row_counts": counts, "table_data_sha256": digest.hexdigest(),
                "sequence_state_sha256": hashlib.sha256(sequences.encode()).hexdigest()}
    original = fingerprint(identifier)
    docker("exec", identifier, "pg_dump", "-U", "nawa", "-d", "nawa", "--format=custom",
           "--no-owner", "--no-acl", "--file=" + container_backup)
    docker("cp", identifier + ":" + container_backup, backup)
    need(backup.is_file() and backup.stat().st_size > 0, "logical_backup_missing")
    started = monotonic()
    try:
        info = json.loads(docker("container", "inspect", identifier))[0]
        mounts = info["Mounts"]
        selected = [m for m in mounts if m.get("Destination") == "/var/lib/postgresql/data"]
        need(len(selected) == 1, "database_source_mount_missing")
        volume = owned_volume(mounts, json.loads(docker("volume", "inspect", selected[0]["Name"]))[0], project)
        compose("stop", "--timeout", "30", "db", timeout=60)
        compose("rm", "--force", "db")
        docker("volume", "rm", volume)
        need(volume not in docker("volume", "ls", "-q").splitlines(), "source_database_volume_not_removed")
        if target_image:
            model["services"]["db"]["image"] = target_image
        model.setdefault("volumes", {})["restored_database"] = {}
        model["services"]["db"]["volumes"] = [
            {"type": "volume", "source": "restored_database", "target": "/var/lib/postgresql/data"}]
        override.write_text(json.dumps(model), encoding="utf-8")
        compose("up", "-d", "--no-deps", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "120", "db", timeout=180)
        restored = compose("ps", "--quiet", "db")
        need(restored != identifier, "fresh_database_container_required")
        need(query(restored, "SELECT count(*) FROM pg_tables WHERE schemaname='public'") == "0",
             "restore_target_not_empty")
        docker("cp", backup, restored + ":" + container_backup)
        docker("exec", restored, "pg_restore", "-U", "nawa", "-d", "nawa", "--no-owner", "--no-acl",
               "--exit-on-error", container_backup)
        need(fingerprint(restored) == original, "restored_table_or_sequence_state_mismatch")
        docker("exec", restored, "rm", "-f", container_backup)
        need(docker("exec", restored, "sh", "-ec", "test ! -e " + container_backup + " && echo removed") == "removed",
             "restored_container_backup_not_removed")
        return {"source_database_volume_removed": True, "empty_target_verified": True,
                "all_table_and_sequence_state_equal": True, **original,
                "database_restore_seconds": round(monotonic() - started, 3)}
    finally:
        backup.unlink(missing_ok=True)
