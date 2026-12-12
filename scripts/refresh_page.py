"""Keep the bridge alt text and date in the independent website in sync."""
from pathlib import Path
import json
import re
from xml.etree import ElementTree as ET

repo = Path(__file__).resolve().parent.parent
stats = json.loads((repo / "scripts/stats.json").read_text(encoding="utf8"))
summary = None
for mode in ("day", "night"):
    for suffix in ("", "-mobile"):
        image = ET.parse(repo / f"assets/metrics-{mode}{suffix}.svg").getroot()
        title = image.findtext("{*}title")
        if not title or (summary is not None and title != summary):
            raise ValueError("Missing or inconsistent bridge summary")
        summary = title
        daily = image.findall('.//{*}rect[@width="12"]')
        if not 364 <= len(daily) <= 378:
            raise ValueError("Missing or incomplete calendar")
path = repo / "index.html"
html = path.read_text(encoding="utf8")
html, n = re.subn(r'(id="viaduct" role="img" aria-label=")[^"]+(")',r"\g<1>"+summary+r"\g<2>",html)
html, m = re.subn(r'(<span class="stamp">贡献日历 &nbsp; )\d{4}-\d\d-\d\d',r"\g<1>"+stats["as_of"],html)
if (n,m)!=(1,1):
    raise ValueError("Could not locate the accessible summary and date")
path.write_text(html,encoding="utf8",newline="\n")
