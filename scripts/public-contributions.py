"""Read daily totals from the public GitHub contribution calendar."""

import json
import re
import sys
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path


class ContributionCalendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dates = {}
        self.tooltips = {}
        self.tooltip_target = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "td" and {"id", "data-date", "data-level"} <= attributes.keys():
            self.dates[attributes["id"]] = date.fromisoformat(attributes["data-date"])
        if tag == "tool-tip" and "for" in attributes:
            self.tooltip_target = attributes["for"]
            self.tooltips[self.tooltip_target] = []

    def handle_data(self, data):
        self.text.append(data)
        if self.tooltip_target is not None:
            self.tooltips[self.tooltip_target].append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tooltip_target = None


calendar = ContributionCalendar()
calendar.feed(Path(sys.argv[1]).read_text(encoding="utf-8"))
heading = re.search(r"([\d,]+)\s+contributions?\s+in the last year", " ".join(calendar.text))
if not heading or not 365 <= len(calendar.dates) <= 372:
    sys.exit("GitHub did not return a complete contribution calendar.")

counts = {}
for target, day in calendar.dates.items():
    tooltip = "".join(calendar.tooltips.get(target, [])).strip()
    match = re.match(r"^(No|[\d,]+) contributions? on\b", tooltip)
    if not match or day in counts:
        sys.exit(f"Could not confirm the public contribution count for {day}.")
    amount = match.group(1)
    counts[day] = 0 if amount == "No" else int(amount.replace(",", ""))

reported = int(heading.group(1).replace(",", ""))
if sum(counts.values()) != reported:
    sys.exit("Daily counts do not add up to the public calendar total.")

dates = sorted(counts)[-365:]
if dates[-1] - dates[0] != timedelta(days=364):
    sys.exit("The contribution calendar has missing dates.")

days = [{"date": day.isoformat(), "count": counts[day]} for day in dates]
print(json.dumps({
    "source": "https://github.com/users/abhiishek-sharma/contributions",
    "total": sum(counts[day] for day in dates),
    "days": days,
}, separators=(",", ":")))
