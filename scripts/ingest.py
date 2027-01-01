import json, sys
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend import store

manifest = json.loads((ROOT / "source-manifest.json").read_text(encoding="utf-8-sig"))
for item in manifest:
    url = item["url"]
    if urlparse(url).scheme != "https" or urlparse(url).hostname not in ("iiitm.ac.in", "www.iiitm.ac.in"):
        raise ValueError("Only official HTTPS sources are accepted")
    path = store.DATA / Path(item["file"]).name
    if not path.exists():
        with urlopen(url, timeout=30) as response:
            if urlparse(response.url).hostname not in ("iiitm.ac.in", "www.iiitm.ac.in"):
                raise ValueError("Unexpected redirect")
            content = response.read(store.MAX_BYTES + 1)
        if len(content) > store.MAX_BYTES or not content.startswith(b"%PDF-"):
            raise ValueError("Invalid or oversized download")
        path.write_bytes(content)
    try:
        print(store.ingest(path.read_bytes(), item["title"], item["category"], url, item["date"]))
    except ValueError as exc:
        print(item["title"], ":", exc)
