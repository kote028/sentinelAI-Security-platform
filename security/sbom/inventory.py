from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[2] / "samples/release-tools"

def sbom():
    path = ROOT / "package.json"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = json.loads(path.read_text())
    name, version = manifest["name"], manifest["version"]
    ref = f"pkg:npm/{name}@{version}"
    return {"bomFormat":"CycloneDX", "specVersion":"1.5", "version":1,
            "serialNumber":"urn:uuid:"+str(uuid.uuid5(uuid.NAMESPACE_URL, digest)),
            "components":[{"type":"application","bom-ref":ref,"name":name,"version":version,
                           "purl":ref,"licenses":[{"license":{"id":manifest["license"]}}]}],
            "metadata":{"properties":[{"name":"sentinel:scope","value":"Bundled release-tools package manifest only"},
                                      {"name":"sentinel:manifest:sha256","value":digest}]}}

def tool_inventory():
    """Local Syft and Grype analysis of the bundled directory, using a preloaded Grype DB."""
    import os
    import tempfile
    if not all(shutil.which(t) for t in ["syft","grype"]):
        raise RuntimeError("Install Syft and Grype and populate a Grype database")
    with tempfile.TemporaryDirectory() as tmp:
        bom = Path(tmp) / "bom.json"
        subprocess.run(["syft",f"dir:{ROOT}","-o",f"cyclonedx-json={bom}"],check=True,timeout=60)
        result = subprocess.run(["grype",f"sbom:{bom}","-o","json"],check=True,timeout=90,
                                capture_output=True,env={**os.environ,"GRYPE_DB_AUTO_UPDATE":"false"})
        return {"sbom":json.loads(bom.read_bytes()),"matches":json.loads(result.stdout)["matches"]}

if __name__ == "__main__":
    print(json.dumps(tool_inventory(),indent=2))
