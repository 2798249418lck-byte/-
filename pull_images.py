"""
Docker Image Puller via Windows Proxy
BDP 实验1 - 通过系统代理拉取 Docker 镜像并加载
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import urllib.error
import ssl
import shutil

PROXY = "http://127.0.0.1:7890"
REGISTRY = "https://registry-1.docker.io"
DOCKER_BIN = "C:/Program Files/Docker/Docker/resources/bin/docker.exe"

IMAGES = [
    "apache/kafka:3.7.0",
    "minio/minio:latest",
    "flink:1.18.0-scala_2.12-java11",
    "apache/spark:3.5.8",
    "dinkydocker/dinky-standalone-server:1.2.5-flink1.18",
    "hello-world:latest",
]

# SSL context that doesn't verify (we proxy through local Clash)
SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

PROXY_HANDLER = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
HTTPS_HANDLER = urllib.request.HTTPSHandler(context=SSL_CTX)
OPENER = urllib.request.build_opener(PROXY_HANDLER, HTTPS_HANDLER)


def registry_request(path, method="GET", headers=None):
    """Make a request to Docker Hub through the proxy."""
    url = REGISTRY + path
    req = urllib.request.Request(url, method=method)
    if headers:
        for k, v in headers.items():
            req.add_header(k, v)
    try:
        return OPENER.open(req, timeout=60)
    except urllib.error.HTTPError as e:
        return e


def get_token(image):
    """Get anonymous auth token for Docker Hub."""
    resp = registry_request(f"/token?service=registry.docker.io&scope=repository:{image}:pull")
    data = json.loads(resp.read())
    return data.get("token")


def get_manifest(image, tag, token):
    """Get image manifest."""
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.docker.distribution.manifest.v2+json, "
                   "application/vnd.docker.distribution.manifest.list.v2+json, "
                   "application/vnd.oci.image.manifest.v1+json, "
                   "application/vnd.oci.image.index.v1+json",
    }
    resp = registry_request(f"/v2/{image}/manifests/{tag}", headers=headers)
    return json.loads(resp.read()), resp.headers.get("Docker-Content-Digest", "")


def download_blob(image, digest, token, output_dir):
    """Download a single blob/layer."""
    filepath = os.path.join(output_dir, digest.replace(":", "_"))
    if os.path.exists(filepath):
        print(f"    [skip] {digest[:19]}...")
        return filepath

    headers = {"Authorization": f"Bearer {token}"}
    resp = registry_request(f"/v2/{image}/blobs/{digest}", headers=headers)
    total = int(resp.headers.get("Content-Length", 0))
    downloaded = 0
    with open(filepath, "wb") as f:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            f.write(chunk)
            downloaded += len(chunk)
            if total:
                pct = downloaded * 100 // total
                print(f"\r    {digest[:19]}... {pct}% ({downloaded}/{total})", end="", flush=True)
    print(f"\r    {digest[:19]}... done ({downloaded})")
    return filepath


def create_oci_layout(output_dir):
    """Create OCI image layout directory structure."""
    # Create necessary directories
    os.makedirs(os.path.join(output_dir, "blobs", "sha256"), exist_ok=True)
    with open(os.path.join(output_dir, "oci-layout"), "w") as f:
        json.dump({"imageLayoutVersion": "1.0.0"}, f)


def create_index_json(output_dir, manifest_digest, image_name, tag):
    """Create OCI index.json referencing the manifest."""
    index = {
        "schemaVersion": 2,
        "mediaType": "application/vnd.oci.image.index.v1+json",
        "manifests": [
            {
                "mediaType": "application/vnd.oci.image.manifest.v1+json",
                "digest": manifest_digest,
                "size": os.path.getsize(
                    os.path.join(output_dir, "blobs", "sha256",
                                 manifest_digest.replace("sha256:", ""))
                ),
                "annotations": {
                    "org.opencontainers.image.ref.name": f"{image_name}:{tag}"
                }
            }
        ]
    }
    with open(os.path.join(output_dir, "index.json"), "w") as f:
        json.dump(index, f, indent=2)


def pull_and_save(image_full):
    """Pull a single image and save to temp directory."""
    parts = image_full.split(":")
    image_name = parts[0]
    tag = parts[1] if len(parts) > 1 else "latest"

    if "/" not in image_name:
        image_name = "library/" + image_name

    print(f"\n[Pulling] {image_name}:{tag}")

    # Get auth token
    token = get_token(image_name)
    if not token:
        print(f"  ERROR: Could not get auth token")
        return None

    # Get manifest
    manifest, manifest_digest = get_manifest(image_name, tag, token)
    media_type = manifest.get("mediaType", "")
    print(f"  Manifest: {media_type}")

    # Handle manifest list (multi-arch)
    if media_type in ("application/vnd.docker.distribution.manifest.list.v2+json",
                      "application/vnd.oci.image.index.v1+json"):
        # Pick linux/amd64 manifest
        for m in manifest.get("manifests", []):
            if m.get("platform", {}).get("architecture") == "amd64" and \
               m.get("platform", {}).get("os") == "linux":
                digest = m["digest"]
                manifest, manifest_digest = get_manifest(image_name, digest, token)
                break
        else:
            # Fallback to first manifest
            if manifest.get("manifests"):
                digest = manifest["manifests"][0]["digest"]
                manifest, manifest_digest = get_manifest(image_name, digest, token)

    if not manifest_digest:
        print("  ERROR: No manifest digest")
        return None

    # Create temp structure
    output_dir = tempfile.mkdtemp(prefix="docker_pull_")
    blobs_dir = os.path.join(output_dir, "blobs", "sha256")
    os.makedirs(blobs_dir, exist_ok=True)

    # Save the manifest blob
    manifest_json = json.dumps(manifest, indent=2).encode()
    manifest_sha = manifest_digest.replace("sha256:", "")
    manifest_path = os.path.join(blobs_dir, manifest_sha)
    with open(manifest_path, "wb") as f:
        f.write(manifest_json)

    # Save config blob
    config_digest = manifest.get("config", {}).get("digest", "")
    if config_digest:
        print(f"  Config: {config_digest[:19]}...")
        download_blob(image_name, config_digest, token, blobs_dir)

    # Save layer blobs
    layers = manifest.get("layers", [])
    print(f"  Layers: {len(layers)}")
    for i, layer in enumerate(layers):
        layer_digest = layer["digest"]
        print(f"  [{i + 1}/{len(layers)}] Layer: ", end="")
        download_blob(image_name, layer_digest, token, blobs_dir)

    # Create index and layout
    create_oci_layout(output_dir)
    create_index_json(output_dir, manifest_digest, image_name, tag)

    print(f"  Saved to: {output_dir}")
    return output_dir


def load_into_docker(oci_dir, image_full):
    """Use docker load (or skopeo) to import the image."""
    # Docker can't directly load OCI layouts. We need to use
    # docker buildx imagetools or convert to docker tar format.
    # Alternative: use a simple Python approach.

    print(f"  Loading into Docker: {image_full}")

    # Create a minimal Docker tar archive
    tar_path = oci_dir + ".tar"
    _create_docker_tar(oci_dir, tar_path, image_full)

    # Load with docker
    cmd = [DOCKER_BIN, "load", "-i", tar_path]
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"  {result.stdout.strip()}")
    if result.returncode != 0:
        print(f"  ERROR: {result.stderr}")
        return False
    return True


def _create_docker_tar(oci_dir, tar_path, image_full):
    """Convert OCI layout to Docker-compatible tar archive."""
    import tarfile
    import io

    blobs_sha_dir = os.path.join(oci_dir, "blobs", "sha256")
    index_file = os.path.join(oci_dir, "index.json")

    with open(index_file) as f:
        index = json.load(f)

    manifest_digest = index["manifests"][0]["digest"]
    manifest_sha = manifest_digest.replace("sha256:", "")
    manifest_path = os.path.join(blobs_sha_dir, manifest_sha)

    with open(manifest_path) as f:
        manifest = json.load(f)

    config_digest = manifest["config"]["digest"]
    config_sha = config_digest.replace("sha256:", "")

    layers = [l["digest"] for l in manifest["layers"]]
    tags = image_full.split("/")[-1]  # "kafka:3.7.0" or "flink:1.18.0-..."
    repo_name = image_full.rsplit(":", 1)[0]  # "apache/kafka"

    with tarfile.open(tar_path, "w") as tar:
        # Add each layer
        for layer_digest in [f"sha256:{config_sha}"] + layers:
            layer_sha = layer_digest.replace("sha256:", "")
            layer_path = os.path.join(blobs_sha_dir, layer_sha)

            if not os.path.exists(layer_path):
                print(f"    WARNING: missing blob {layer_sha[:12]}...")
                continue

            file_size = os.path.getsize(layer_path)

            # Create layer directory
            layer_dir = layer_sha
            tarinfo = tarfile.TarInfo(f"{layer_dir}/")
            tarinfo.type = tarfile.DIRTYPE
            tar.addfile(tarinfo)

            # Add version file
            version_content = b"1.0"
            tarinfo = tarfile.TarInfo(f"{layer_dir}/VERSION")
            tarinfo.size = len(version_content)
            tar.addfile(tarinfo, io.BytesIO(version_content))

            # Add layer.tar (the blob content)
            tarinfo = tarfile.TarInfo(f"{layer_dir}/layer.tar")
            tarinfo.size = file_size
            with open(layer_path, "rb") as f:
                tar.addfile(tarinfo, f)

            # Add json file
            if layer_digest == f"sha256:{config_sha}":
                with open(layer_path, "rb") as f:
                    json_content = f.read()
            else:
                # For layers, create minimal json
                layer_json = {
                    "id": layer_sha,
                    "created": "2024-01-01T00:00:00Z",
                    "container_config": {"Cmd": []}
                }
                if layer_digest == f"sha256:{config_sha}":
                    config_data = json.loads(open(layer_path).read())
                    layer_json = config_data

                json_content = json.dumps(layer_json).encode()

            tarinfo = tarfile.TarInfo(f"{layer_dir}/json")
            tarinfo.size = len(json_content)
            tar.addfile(tarinfo, io.BytesIO(json_content))

        # Create manifest.json
        manifest_json = [{
            "Config": f"{config_sha}.json",
            "RepoTags": [tags],
            "Layers": [f"{l.replace('sha256:', '')}/layer.tar"
                       for l in layers]
        }]
        manifest_content = json.dumps(manifest_json, indent=2).encode()
        tarinfo = tarfile.TarInfo("manifest.json")
        tarinfo.size = len(manifest_content)
        tar.addfile(tarinfo, io.BytesIO(manifest_content))

        # Create repositories file
        repos_content = json.dumps({
            repo_name: {tags.split(":")[-1]: layers[-1].replace("sha256:", "")}
        }).encode()
        tarinfo = tarfile.TarInfo("repositories")
        tarinfo.size = len(repos_content)
        tar.addfile(tarinfo, io.BytesIO(repos_content))


def main():
    print("=" * 50)
    print("BDP 实验1 - Docker 镜像拉取工具")
    print(f"代理: {PROXY}")
    print(f"镜像数量: {len(IMAGES)}")
    print("=" * 50)

    for image in IMAGES:
        try:
            oci_dir = pull_and_save(image)
            if oci_dir:
                load_into_docker(oci_dir, image)
                # Cleanup
                shutil.rmtree(oci_dir)
                tar_path = oci_dir + ".tar"
                if os.path.exists(tar_path):
                    os.remove(tar_path)
        except Exception as e:
            print(f"  FAILED: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
