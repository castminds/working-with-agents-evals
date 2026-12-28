"""Package the committed static site with its Netlify response headers."""
import hashlib
import io
import subprocess
import tomllib
from zipfile import ZIP_DEFLATED, ZipFile

from scripts.export_site_data import ROOT


def git(*args):
    """Return Git output without reading untracked files."""
    return subprocess.check_output(["git", *args], cwd=ROOT)


def package(revision):
    """Copy only committed frontend assets and add headers for ZIP deploys."""
    config = tomllib.loads(git("show", revision + ":netlify.toml").decode())
    if config["build"] != {"publish": "frontend", "command": ""}:
        raise ValueError("Expected a static frontend")
    blocks = []
    for rule in config["headers"]:
        blocks.append(rule["for"])
        for name, value in rule["values"].items():
            blocks.append(f"  {name}: {value}")
    source = git("archive", "--format=zip", revision + ":frontend")
    output = io.BytesIO()
    with ZipFile(io.BytesIO(source)) as files, ZipFile(
            output, "w", compression=ZIP_DEFLATED) as bundle:
        for path in files.namelist():
            if path.startswith(".") or path.endswith((".swp", ".partial")):
                raise ValueError(f"Review unexpected path {path}")
            bundle.writestr(path, files.read(path))
        bundle.writestr("_headers", "\n".join(blocks) + "\n")
    return output.getvalue()


def main():
    """Verify the ZIP and save it locally, without contacting a host."""
    revision = git("rev-parse", "HEAD").decode().strip()
    data = package(revision)
    with ZipFile(io.BytesIO(data)) as bundle:
        if bundle.testzip() or "results.html" not in bundle.namelist():
            raise ValueError("Invalid release bundle")
    target = ROOT / "results" / f"site-{revision[:12]}.zip"
    target.parent.mkdir(exist_ok=True)
    with target.open("xb") as output:
        output.write(data)
    print(target, hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
