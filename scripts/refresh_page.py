"""Keep the bridge alt text and date in the independent website in sync."""
from pathlib import Path
import json
import re
from xml.etree import ElementTree as ET

repo = Path(__file__).resolve().parent.parent
stats = json.loads((repo / "scripts/stats.json").read_text(encoding="utf8"))
summary = (f'近一年 {stats["contributions"]} 次贡献，当前连续 {stats["current_streak"]} 天，'
           f'最长 {stats["longest_streak"]} 天，{stats["prs"]} 个 PR，{stats["merged_prs"]} 个已合并。')
for mode in ("day", "night"):
    for suffix in ("", "-mobile"):
        image = ET.parse(repo / f"assets/metrics-{mode}{suffix}.svg").getroot()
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
