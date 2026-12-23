import os
import re
import requests

from urllib3.util import Retry
from requests.adapters import HTTPAdapter

ID = "coding-stats"
README = "README.md"

class Item:
    def __init__(self, data):
        self.name = data["name"]
        self.text = data["text"]
        self.percent = data["percent"]

class Stats:
    def __init__(self, data):
        self.languages = [ Item(item) for item in data["languages"] ]
        self.editors = [ Item(item) for item in data["editors"] ]

def fetch_stats(token):

    retry = Retry(total=5,
                  backoff_factor=10,
                  status_forcelist=[ 202, 429, 500, 502, 503, 504 ])
    
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=retry))
        response = session.get("https://wakatime.com/api/v1/users/current/stats/last_7_days",
                               headers={ "Authorization": f"Bearer {token}" },
                               timeout=30)
    
    response.raise_for_status()
    return Stats(response.json()["data"])

def make_row(item):
    bar = ("█" * round(item.percent / 4)).ljust(25, "░")
    return f"{ item.name[:25].ljust(25) }{ item.text.ljust(20) }{ bar }   {item.percent:05.2f} % "

def make_list(items):
    return "\n".join(map(make_row, items[:5])) or "No Activity Tracked This Week"

def make_section(stats):
    return (
        "### 📊 Weekly Coding Statistics\n\n"
        "```text\n"
        f"💬 Programming Languages: \n{ make_list(stats.languages) }\n\n"
        f"🔥 Editors: \n{ make_list(stats.editors) }\n"
        "```"
    )

def update_readme(section):

    begin, end = f"<!--BEGIN:{ID}-->", f"<!--END:{ID}-->"
    with open(README, encoding="utf-8") as file:
        content = file.read()

    pattern = f"{ re.escape(begin) }.*?{ re.escape(end) }"
    new_content, count = re.subn(pattern, lambda _: f"{ begin }\n{ section }\n{ end }",
                                 content, flags=re.DOTALL)

    with open(README, "w", encoding="utf-8") as file:
        file.write(new_content)

if __name__ == "__main__":

    token = os.environ.get("WAKATIME_API_KEY")
    stats = fetch_stats(token)
    section = make_section(stats)

    update_readme(section)