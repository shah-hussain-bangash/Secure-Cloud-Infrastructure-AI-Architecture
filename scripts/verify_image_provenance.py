"""Check local OCI content and BuildKit provenance structure; no signature trust claim."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import tarfile
import shutil

ROOT = Path(__file__).resolve().parent.parent
SOURCE = "https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture.git"
INDEX = "application/vnd.oci.image.index.v1+json"
MANIFEST = "application/vnd.oci.image.manifest.v1+json"


class AssuranceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise AssuranceError(message)


def digest_bytes(content):
    return "sha256:" + hashlib.sha256(content).hexdigest()


PROFILES = {
    "sqlite": ("Dockerfile", ".dockerignore", "packaging/requirements-linux-amd64-py312.lock",
               "packaging/wheels-linux-amd64-py312.json"),
    "postgresql": ("Dockerfile.postgres", "Dockerfile.postgres.dockerignore",
                   "packaging/requirements-postgres-linux-amd64-py312.lock",
                   "packaging/wheels-postgres-linux-amd64-py312.json"),
}


def profile_inputs(profile, root=ROOT):
    require(profile in PROFILES, "Unsupported runtime profile")
    paths = PROFILES[profile]
    require(all((root / path).is_file() for path in paths), "Missing profile input")
    from_lines = re.findall(r"^\s*FROM\s+.*$", (root / paths[0]).read_text(), re.M | re.I)
    matches = re.findall(r"^FROM [^\s]+@(sha256:[0-9a-f]{64})$", (root / paths[0]).read_text(), re.M)
    require(len(matches) == 1 and len(from_lines) == 1, "Selected Dockerfile must have one pinned base")
    return {"profile": profile, "dockerfile": paths[0], "expected_base": matches[0],
            "input_sha256": {path: hashlib.sha256((root / path).read_bytes()).hexdigest() for path in paths}}


class OCIReader:
    def __init__(self, archive):
        self.tar = tarfile.open(archive)
        members = self.tar.getmembers()
        require(len(members) <= 256, "Too many archive members")
        require(len({m.name for m in members}) == len(members), "Duplicate archive members")
        self.members = {m.name: m for m in members}
        self.verified = {}

    def materialize(self, destination):
        destination = Path(destination)
        destination.mkdir(parents=True, exist_ok=False)
        (destination / "oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}')
        (destination / "index.json").write_bytes(self.read("index.json"))
        blob_directory = destination / "blobs/sha256"
        blob_directory.mkdir(parents=True)
        for digest in self.verified:
            name = "blobs/sha256/" + digest[7:]
            with self.tar.extractfile(self.members[name]) as source, (blob_directory / digest[7:]).open("xb") as target:
                shutil.copyfileobj(source, target)

    def close(self):
        self.tar.close()

    def read(self, name, maximum=2 * 1024 * 1024):
        member = self.members.get(name)
        require(member is not None and member.isfile() and member.size <= maximum, "Missing, linked or oversized metadata")
        with self.tar.extractfile(member) as stream:
            return stream.read(maximum + 1)

    def blob(self, descriptor, metadata=True):
        digest = descriptor.get("digest", "")
        require(re.fullmatch(r"sha256:[0-9a-f]{64}", digest), "Unsupported OCI digest")
        size = descriptor.get("size")
        require(type(size) is int and 0 <= size <= 512 * 1024 * 1024, "Invalid OCI size")
        name = "blobs/sha256/" + digest[7:]
        member = self.members.get(name)
        require(member is not None and member.isfile() and member.size == size, "Descriptor size or member mismatch")
        if digest not in self.verified:
            checksum = hashlib.sha256()
            with self.tar.extractfile(member) as stream:
                while chunk := stream.read(1024 * 1024):
                    checksum.update(chunk)
            require("sha256:" + checksum.hexdigest() == digest, "OCI content digest mismatch")
            self.verified[digest] = size
        return json.loads(self.read(name)) if metadata else None


def verify_statement(statement, image_digest, expected_revision, expected_base, expected_dockerfile=None):
    require(statement.get("_type") == "https://in-toto.io/Statement/v1", "Unsupported provenance statement")
    require(statement.get("predicateType") == "https://slsa.dev/provenance/v1", "Unsupported provenance version")
    subjects = statement.get("subject", [])
    require(len(subjects) == 1 and subjects[0].get("digest") == {"sha256": image_digest[7:]}, "Provenance subject mismatch")
    predicate = statement["predicate"]
    definition = predicate["buildDefinition"]
    require(definition.get("buildType") == "https://github.com/moby/buildkit/blob/master/docs/attestations/slsa-definitions.md", "Unexpected build type")
    declared_dockerfile = definition.get("externalParameters", {}).get("configSource", {}).get("path")
    if expected_dockerfile is not None:
        require(declared_dockerfile == expected_dockerfile, "Provenance Dockerfile profile mismatch")
    metadata = predicate["runDetails"]["metadata"]
    vcs = metadata.get("buildkit_metadata", {}).get("vcs", {})
    require(vcs.get("revision") == expected_revision, "Source revision missing, dirty or mismatched")
    require(vcs.get("source", "").removesuffix(".git") == SOURCE.removesuffix(".git"), "Source repository mismatch")
    resolved = definition.get("resolvedDependencies", [])
    require(any(d.get("uri", "").startswith("pkg:docker/python@") and d.get("digest") == {"sha256": expected_base[7:]} for d in resolved), "Pinned base absent from provenance")
    return {"declared_dockerfile": declared_dockerfile, "declared_revision": vcs["revision"], "declared_source": vcs["source"],
            "predicate_type": statement["predicateType"], "base_digest": expected_base,
            "build_started": metadata.get("startedOn"), "build_finished": metadata.get("finishedOn"),
            "resolved_dependencies_complete": metadata.get("buildkit_completeness", {}).get("resolvedDependencies") is True,
            "signature_verification": "not_performed", "builder_identity_authenticated": False}


def inspect_archive(archive, expected_revision, expected_base, materialize=None, expected_dockerfile=None):
    require(re.fullmatch(r"[0-9a-f]{40}", expected_revision), "Expected a full Git revision")
    reader = OCIReader(archive)
    try:
        root = json.loads(reader.read("index.json"))
        images, attestations = [], []
        def visit(descriptor, depth=0):
            require(depth <= 3, "OCI index nesting too deep")
            content = reader.blob(descriptor)
            if descriptor.get("mediaType") == INDEX:
                require(len(content.get("manifests", [])) <= 8, "Too many OCI descriptors")
                for child in content.get("manifests", []):
                    visit(child, depth + 1)
            elif descriptor.get("mediaType") == MANIFEST:
                if content.get("artifactType") == "application/vnd.docker.attestation.manifest.v1+json":
                    attestations.append((descriptor, content))
                else:
                    require(descriptor.get("platform") == {"architecture": "amd64", "os": "linux"}, "Expected one Linux amd64 image")
                    images.append((descriptor, content))
            else:
                raise AssuranceError("Unsupported OCI descriptor")
        require(len(root.get("manifests", [])) <= 8, "Too many root descriptors")
        for descriptor in root.get("manifests", []):
            visit(descriptor)
        require(len(images) == 1 and len(attestations) == 1, "Expected one image and one attestation")
        image_descriptor, image = images[0]
        image_digest = image_descriptor["digest"]
        config = reader.blob(image["config"])
        require(config.get("architecture") == "amd64" and config.get("os") == "linux", "Image config platform mismatch")
        for layer in image["layers"]:
            reader.blob(layer, metadata=False)
        _, attestation = attestations[0]
        require(attestation.get("subject", {}).get("digest") == image_digest, "Attestation manifest subject mismatch")
        reader.blob(attestation["config"])
        require(len(attestation.get("layers", [])) == 1, "Expected one provenance predicate")
        statement = reader.blob(attestation["layers"][0])
        details = verify_statement(statement, image_digest, expected_revision, expected_base, expected_dockerfile)
        if materialize is not None:
            reader.materialize(materialize)
        return {"classification": "local_unsigned_oci_provenance_check",
                "recorded_utc": datetime.now(timezone.utc).isoformat(),
                "image_manifest_digest": image_digest, "image_config_digest": image["config"]["digest"],
                "verified_blob_count": len(reader.verified), "verified_layer_count": len(image["layers"]),
                "archive_sha256": digest_bytes(Path(archive).read_bytes()), "provenance": details,
                "local_structure_and_content_match": True, "production_ready": False}, statement
    finally:
        reader.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=tuple(PROFILES), default="sqlite")
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--expected-revision", required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--materialize-directory", type=Path)
    args = parser.parse_args()
    inputs = profile_inputs(args.profile)
    report, statement = inspect_archive(args.archive, args.expected_revision, inputs["expected_base"], args.materialize_directory,
                                        expected_dockerfile=inputs["dockerfile"])
    report["build_inputs"] = inputs
    args.output_directory.mkdir(parents=True, exist_ok=True)
    for name, data in [("image-provenance-summary.json", report), ("image-provenance-statement.json", statement)]:
        (args.output_directory / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
