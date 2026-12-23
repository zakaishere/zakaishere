"""Render a daily contribution calendar from GitHub's public GraphQL data."""
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape
import json
import os
import urllib.request

QUERY = """query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel weekday } }
      }
    }
  }
}"""
LEVELS = {"NONE":0, "FIRST_QUARTILE":1, "SECOND_QUARTILE":2, "THIRD_QUARTILE":3, "FOURTH_QUARTILE":4}
COLORS = ["#25202a","#641d30","#a82440","#e63d55","#ff7184"]

def fetch():
    payload = json.dumps({"query":QUERY,"variables":{"login":os.environ["PROFILE_LOGIN"]}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=payload, headers={
      "Authorization":"Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type":"application/json", "User-Agent":"profile-calendar"
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        data=json.load(resp)
    if data.get("errors"):
        raise RuntimeError("GitHub GraphQL returned an error: " + str(data["errors"][0].get("message","unknown")))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def render(calendar):
    weeks=calendar["weeks"]
    days=[d for w in weeks for d in w["contributionDays"]]
    if not 50 <= len(weeks) <= 54 or not 360 <= len(days) <= 371:
        raise ValueError("Unexpected contribution calendar date range; retaining previous chart")
    if len({d["date"] for d in days})!=len(days):
        raise ValueError("Duplicate contribution dates")
    if sum(d["contributionCount"] for d in days)!=calendar["totalContributions"]:
        raise ValueError("Inconsistent contribution total")
    total=calendar["totalContributions"]
    active=sum(d["contributionCount"]>0 for d in days)
    end=days[-1]["date"]
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="226" viewBox="0 0 1000 226" role="img" aria-labelledby="title desc">',
         '<title id="title">GitHub contribution calendar</title>',
         f'<desc id="desc">{total} contributions on {active} active days over the last year, ending {end}. Brighter red indicates greater activity.</desc>',
         '<rect x="1" y="1" width="998" height="224" rx="13" fill="#0b0b0f" stroke="#5e2432" stroke-width="2"/>',
         '<path d="M13 28V13H75" stroke="#ff4058" stroke-width="2" fill="none"/>',
         '<g font-family="monospace">',
         '<text x="30" y="28" font-size="14" font-weight="bold" fill="#ff5268">DAILY CONTRIBUTIONS / LAST 12 MONTHS</text>',
         f'<text x="30" y="50" font-size="15" fill="#e6dce0">{total:,} contributions   ·   {active} active days</text>',
         f'<text x="970" y="50" text-anchor="end" font-size="12" fill="#c0a9b0">THROUGH {end}</text>']
    oldmonth=None
    for wi,w in enumerate(weeks):
        for d in w["contributionDays"]:
            day=date.fromisoformat(d["date"])
            x=56 + wi*16.5
            y=83+d["weekday"]*16
            if day.day<=7 and day.month!=oldmonth:
                out.append(f'<text x="{x:.1f}" y="75" font-size="10" fill="#c0a9b0">{day:%b}</text>')
                oldmonth=day.month
            value=d["contributionCount"]
            fill=COLORS[LEVELS[d["contributionLevel"]]]
            out.append(f'<rect x="{x:.1f}" y="{y}" width="13" height="13" rx="2" fill="{fill}"><title>{escape(str(day))}: {value} contributions</title></rect>')
    for row, name in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:
        out.append(f'<text x="18" y="{93+row*16}" font-size="10" fill="#c0a9b0">{name}</text>')
    out.append('<text x="30" y="207" font-size="11" fill="#b5a1a8">GitHub contribution calendar · daily refresh</text>')
    out.append('<text x="807" y="207" font-size="11" fill="#c0a9b0">Less</text>')
    for i,c in enumerate(COLORS):
        out.append(f'<rect x="{843+i*17}" y="196" width="13" height="13" rx="2" fill="{c}"/>')
    out.append('<text x="934" y="207" font-size="11" fill="#c0a9b0">More</text></g></svg>')
    return "\n".join(out)+"\n"

if __name__=="__main__":
    svg=render(fetch())
    Path("assets/contributions.svg").write_text(svg, encoding="utf-8")
