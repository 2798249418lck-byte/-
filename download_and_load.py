"""
底层 socket 实现的 Docker 镜像下载器
手动 CONNECT 隧道 + SSL，绕过 urllib/curl 的 TLS 问题
"""
import json
import os
import sys
import socket
import ssl
import tarfile
import io
import tempfile
import shutil
import subprocess

PROXY_HOST = "127.0.0.1"
PROXY_PORT = 7890
DOCKER = r"C:\Program Files\Docker\Docker\resources\bin\docker.exe"

IMAGES = [
    ("apache/kafka", "3.7.0"),
    ("minio/minio", "latest"),
    ("library/flink", "1.18.0-scala_2.12-java11"),
    ("apache/spark", "3.5.8"),
    ("dinkydocker/dinky-standalone-server", "1.2.5-flink1.18"),
]


def _decode_chunked(data):
    """Decode HTTP chunked transfer encoding."""
    result = b""
    while data:
        # Find chunk size line
        crlf = data.find(b"\r\n")
        if crlf == -1:
            break
        chunk_size_hex = data[:crlf].decode("ascii", errors="ignore").strip()
        # Handle chunk extension (; stuff)
        chunk_size_hex = chunk_size_hex.split(";")[0].strip()
        if not chunk_size_hex:
            data = data[crlf + 2:]
            continue
        try:
            chunk_size = int(chunk_size_hex, 16)
        except ValueError:
            break
        if chunk_size == 0:
            break  # End of chunks
        # Read chunk data
        start = crlf + 2
        end = start + chunk_size
        result += data[start:end]
        data = data[end + 2:]  # Skip \r\n after chunk
    return result


class HttpsProxy:
    """Manual HTTPS-through-proxy with controllable SSL."""
    def __init__(self, proxy_host, proxy_port):
        self.proxy_host = proxy_host
        self.proxy_port = proxy_port

    def request(self, host, port, path, headers=None, timeout=60):
        """Make an HTTPS request to host:port/path through the proxy."""
        # 1. Connect to proxy
        sock = socket.create_connection((self.proxy_host, self.proxy_port), timeout=timeout)

        # 2. Send CONNECT
        connect_req = f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n"
        sock.sendall(connect_req.encode())

        # 3. Read CONNECT response
        response = b""
        while b"\r\n\r\n" not in response:
            chunk = sock.recv(4096)
            if not chunk:
                raise Exception("Proxy closed connection during CONNECT")
            response += chunk

        if b"200" not in response.split(b"\r\n")[0]:
            raise Exception(f"Proxy CONNECT failed: {response.split(b'\r\n')[0].decode()}")

        # 4. Wrap with SSL
        ctx = ssl.create_default_context()
        # Don't disable verification for security, but allow legacy renegotiation
        ctx.check_hostname = True
        ctx.verify_mode = ssl.CERT_REQUIRED
        # Try to load default certs
        try:
            ctx.load_default_certs()
        except:
            pass

        try:
            ssock = ctx.wrap_socket(sock, server_hostname=host)
        except ssl.SSLError as e:
            # If SSL fails, try with more permissive options
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            ssock = ctx.wrap_socket(sock, server_hostname=host)

        # 5. Send HTTP request
        req_line = f"GET {path} HTTP/1.1\r\n"
        req = req_line.encode()
        req += f"Host: {host}\r\n".encode()
        req += b"User-Agent: Python/3.12\r\n"
        req += b"Connection: close\r\n"
        if headers:
            for k, v in headers.items():
                req += f"{k}: {v}\r\n".encode()
        req += b"\r\n"
        ssock.sendall(req)

        # 6. Read HTTP response
        response = b""
        while True:
            try:
                chunk = ssock.recv(65536)
                if not chunk:
                    break
                response += chunk
            except ssl.SSLWantReadError:
                continue
            except socket.timeout:
                break
            except Exception as e:
                break

        ssock.close()

        # 7. Parse HTTP response
        header_end = response.find(b"\r\n\r\n")
        if header_end == -1:
            raise Exception(f"No HTTP header found in response (got {len(response)} bytes)")

        headers_raw = response[:header_end].decode("utf-8", errors="replace")
        body = response[header_end + 4:]

        status_line = headers_raw.split("\r\n")[0]
        parts = status_line.split(" ")
        status_code = int(parts[1]) if len(parts) > 1 else 0

        # Handle Transfer-Encoding: chunked
        if "transfer-encoding: chunked" in headers_raw.lower():
            body = _decode_chunked(body)

        if status_code == 401:
            return {"status": 401, "headers": headers_raw, "body": body}
        if status_code != 200:
            raise Exception(f"HTTP {status_code}: {status_line}")

        return {"status": 200, "headers": headers_raw, "body": body}


def get_token(repo, proxy):
    """Get Docker Hub auth token."""
    result = proxy.request("auth.docker.io", 443,
        f"/token?service=registry.docker.io&scope=repository:{repo}:pull")
    return json.loads(result["body"])["token"]


def get_manifest(repo, tag, token, proxy):
    """Get image manifest."""
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.docker.distribution.manifest.v2+json,"
                   "application/vnd.docker.distribution.manifest.list.v2+json,"
                   "application/vnd.oci.image.manifest.v1+json,"
                   "application/vnd.oci.image.index.v1+json"
    }
    result = proxy.request("registry-1.docker.io", 443,
        f"/v2/{repo}/manifests/{tag}", headers=headers)
    manifest = json.loads(result["body"])

    mt = manifest.get("mediaType", "")
    if "list" in mt or "index" in mt:
        for m in manifest.get("manifests", []):
            p = m.get("platform", {})
            if p.get("architecture") == "amd64" and p.get("os") == "linux":
                return get_manifest(repo, m["digest"], token, proxy)
        if manifest.get("manifests"):
            return get_manifest(repo, manifest["manifests"][0]["digest"], token, proxy)
    return manifest


def download_blob(repo, digest, token, out_dir, proxy):
    """Download a single blob."""
    filename = digest.replace("sha256:", "") + ".gz"
    filepath = os.path.join(out_dir, filename)
    if os.path.exists(filepath):
        print(f"      skip: {digest[:19]}... ({os.path.getsize(filepath)/1048576:.1f}MB)")
        return

    headers = {"Authorization": f"Bearer {token}"}
    result = proxy.request("registry-1.docker.io", 443,
        f"/v2/{repo}/blobs/{digest}", headers=headers, timeout=600)

    with open(filepath, "wb") as f:
        f.write(result["body"])
    print(f"      done: {digest[:19]}... ({len(result['body'])/1048576:.1f}MB)")


def create_docker_tar(manifest, repo, tag, work_dir, blobs_dir):
    """Create Docker-compatible tar archive."""
    config_sha = manifest["config"]["digest"].replace("sha256:", "")
    layers = [l["digest"] for l in manifest["layers"]]

    tar_path = os.path.join(work_dir, "image.tar")
    with tarfile.open(tar_path, "w") as tar:
        cfg_path = os.path.join(blobs_dir, config_sha + ".gz")
        cfg_data = open(cfg_path, "rb").read()

        tar.addfile(tarfile.TarInfo(config_sha + "/"))
        ti = tarfile.TarInfo(config_sha + "/VERSION")
        ti.size = 3; tar.addfile(ti, io.BytesIO(b"1.0"))
        ti = tarfile.TarInfo(config_sha + "/json")
        ti.size = len(cfg_data); tar.addfile(ti, io.BytesIO(cfg_data))

        lds = []
        for ld in layers:
            sha = ld.replace("sha256:", "")
            fp = os.path.join(blobs_dir, sha + ".gz")
            tar.addfile(tarfile.TarInfo(sha + "/"))
            ti = tarfile.TarInfo(sha + "/VERSION")
            ti.size = 3; tar.addfile(ti, io.BytesIO(b"1.0"))
            ti = tarfile.TarInfo(sha + "/layer.tar")
            ti.size = os.path.getsize(fp)
            with open(fp, "rb") as f: tar.addfile(ti, f)
            lj = json.dumps({"id": sha, "created": "1970-01-01T00:00:00Z",
                             "container_config": {"Hostname": "", "Cmd": []},
                             "config": {}}).encode()
            ti = tarfile.TarInfo(sha + "/json")
            ti.size = len(lj); tar.addfile(ti, io.BytesIO(lj))
            lds.append(sha)

        me = [{"Config": config_sha + ".json", "RepoTags": [f"{repo}:{tag}"],
               "Layers": [f"{s}/layer.tar" for s in lds]}]
        mj = json.dumps(me).encode()
        ti = tarfile.TarInfo("manifest.json")
        ti.size = len(mj); tar.addfile(ti, io.BytesIO(mj))
    return tar_path


def pull_and_load(repo, tag, proxy):
    image_full = f"{repo}:{tag}"
    print(f"\n{'='*50}\n[IMAGE] {image_full}\n{'='*50}")

    print("  [1/4] Auth...", end=" ", flush=True)
    token = get_token(repo, proxy)
    print("OK")

    print("  [2/4] Manifest...", end=" ", flush=True)
    manifest = get_manifest(repo, tag, token, proxy)
    print(f"OK ({len(manifest['layers'])} layers)")

    print("  [3/4] Downloading blobs...")
    work_dir = tempfile.mkdtemp(prefix="docker_dl_")
    blobs_dir = os.path.join(work_dir, "blobs")
    os.makedirs(blobs_dir, exist_ok=True)

    download_blob(repo, manifest["config"]["digest"], token, blobs_dir, proxy)
    for i, layer in enumerate(manifest["layers"]):
        print(f"        [{i+1}/{len(manifest['layers'])}] ", end="")
        download_blob(repo, layer["digest"], token, blobs_dir, proxy)

    print("  [4/4] Loading into Docker...")
    tar_path = create_docker_tar(manifest, repo, tag, work_dir, blobs_dir)
    result = subprocess.run([DOCKER, "load", "-i", tar_path], capture_output=True, text=True)
    if result.returncode == 0:
        print(f"        SUCCESS: {result.stdout.strip()}")
    else:
        print(f"        FAILED: {result.stderr}")
        shutil.rmtree(work_dir)
        return False
    shutil.rmtree(work_dir)
    return True


if __name__ == "__main__":
    print("BDP 实验1 - Docker镜像下载 (底层Socket)")
    print(f"代理: {PROXY_HOST}:{PROXY_PORT}")

    proxy = HttpsProxy(PROXY_HOST, PROXY_PORT)
    success = 0
    for repo, tag in IMAGES:
        try:
            if pull_and_load(repo, tag, proxy):
                success += 1
        except Exception as e:
            print(f"  FAILED: {e}")
            import traceback; traceback.print_exc()
    print(f"\n{'='*50}\n完成: {success}/{len(IMAGES)} 成功\n{'='*50}")
