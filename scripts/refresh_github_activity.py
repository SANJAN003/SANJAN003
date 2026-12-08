"""Refresh the profile's dated activity summary from GitHub's public calendar."""

from dataclasses import dataclass
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
CALENDAR_URL = "https://github.com/users/SANJAN003/contributions"
START = "<!-- github-activity:start -->"
END = "<!-- github-activity:end -->"
COLORS = ("#223128", "#25583c", "#377d54", "#5bb77c", "#a1edba")


@dataclass(frozen=True)
class Day:
    day: date
    count: int
    level: int


class GitHubCalendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.tooltips = {}
        self.heading = ""
        self.capture = None
        self.text = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "td" and "ContributionCalendar-day" in attrs.get("class", "").split():
            if attrs["id"] in self.cells:
                raise ValueError("GitHub returned a duplicate calendar cell.")
            self.cells[attrs["id"]] = (
                date.fromisoformat(attrs["data-date"]),
                int(attrs["data-level"]),
            )
        elif tag == "tool-tip" and attrs.get("for", "").startswith("contribution-day-component-"):
            self.capture = (tag, attrs["for"])
            self.text = []
        elif tag == "h2" and attrs.get("id") == "js-contribution-activity-description":
            self.capture = (tag, None)
            self.text = []

    def handle_data(self, data):
        if self.capture is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if self.capture is None or tag != self.capture[0]:
            return
        text = " ".join("".join(self.text).split())
        if tag == "h2":
            self.heading = text
        else:
            self.tooltips[self.capture[1]] = text
        self.capture = None


def parse_days(html):
    parser = GitHubCalendar()
    parser.feed(html)
    parser.close()
    headline = re.fullmatch(r"([\d,]+)\s+contributions?\s+in the last year", parser.heading)
    if not headline or not 350 <= len(parser.cells) <= 374:
        raise ValueError("GitHub did not return the expected yearly contribution calendar.")

    days = []
    for cell_id, (day, level) in parser.cells.items():
        match = re.match(r"(No|[\d,]+)\s+contributions?\b", parser.tooltips.get(cell_id, ""))
        if match is None:
            raise ValueError(f"The daily contribution count is missing for {day}.")
        label = match[1]
        count = 0 if label == "No" else int(label.replace(",", ""))
        if not 0 <= level < len(COLORS) or (level == 0) != (count == 0):
            raise ValueError(f"The calendar intensity does not match the count for {day}.")
        days.append(Day(day, count, level))

    days.sort(key=lambda entry: entry.day)
    if any(right.day - left.day != timedelta(days=1) for left, right in zip(days, days[1:])):
        raise ValueError("The dates in GitHub's calendar are not consecutive.")
    if sum(entry.count for entry in days) != int(headline[1].replace(",", "")):
        raise ValueError("The sum of the daily counts differs from GitHub's yearly total.")
    return days


def streaks(days):
    run = longest = 0
    for entry in days:
        run = run + 1 if entry.count else 0
        longest = max(longest, run)

    # The final date may still be in progress. Yesterday can keep a streak active.
    end = len(days) if days[-1].count else len(days) - 1
    current = 0
    for entry in reversed(days[:end]):
        if not entry.count:
            break
        current += 1
    return current, longest


def activity_summary(days):
    total = sum(entry.count for entry in days)
    active = sum(entry.count > 0 for entry in days)
    current, longest = streaks(days)
    period = " – ".join(
        f"{entry.day.day} {entry.day:%b %Y}" for entry in (days[0], days[-1])
    )
    contribution = "contribution" if total == 1 else "contributions"
    active_day = "day" if active == 1 else "days"
    return (
        f"**{total:,} {contribution}** · {active} active {active_day}  \n"
        f"{current}-day current streak · {longest}-day longest streak\n\n"
        f"*Public snapshot · {period}*"
    )


def render_calendar(days):
    first, last = days[0].day, days[-1].day
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    labels = []
    squares = []
    last_label_x = -100
    last_month = None

    for entry in days:
        week, weekday = divmod((entry.day - sunday).days, 7)
        x = 55 + week * 13.4
        y = 38 + weekday * 13.4
        month = entry.day.month
        if month != last_month and x - last_label_x >= 35:
            labels.append(f'    <text x="{x:.1f}" y="25">{entry.day:%b}</text>')
            last_label_x = x
            last_month = month
        squares.append(
            f'    <rect x="{x:.1f}" y="{y:.1f}" width="10.4" height="10.4" '
            f'rx="2" fill="{COLORS[entry.level]}"/>'
        )

    legend = "\n".join(
        f'    <rect x="{670 + index * 13.4:.1f}" y="143" width="10.4" height="10.4" '
        f'rx="2" fill="{color}"/>'
        for index, color in enumerate(COLORS)
    )
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="172" '
        'viewBox="0 0 820 172" role="img" aria-labelledby="title description">',
        '  <title id="title">Public GitHub contribution calendar</title>',
        f'  <desc id="description">Daily GitHub contributions from {first} to {last}. '
        'Brighter green means more contributions.</desc>',
        '  <rect x=".5" y=".5" width="819" height="171" rx="15" fill="#101914" stroke="#354c3e"/>',
        '  <g font-family="Inter, Segoe UI, sans-serif" font-size="13" fill="#b2c5b8">',
        *labels,
        '    <text x="18" y="60">Mon</text>',
        '    <text x="18" y="87">Wed</text>',
        '    <text x="18" y="114">Fri</text>',
        '    <text x="631" y="153">Less</text>',
        '    <text x="744" y="153">More</text>',
        '  </g>',
        '  <g>',
        *squares,
        legend,
        '  </g>',
        '</svg>',
        '',
    ])


def write_snapshot(days):
    summary = activity_summary(days)
    svg = render_calendar(days)
    readme = ROOT / "README.md"
    graph = ROOT / "assets" / "contributions.svg"
    lock = ROOT / ".github-activity-refresh.lock"
    lock.touch(exist_ok=False)
    try:
        current = readme.read_text(encoding="utf-8")
        if current.count(START) != 1 or current.count(END) != 1 or current.index(START) > current.index(END):
            raise ValueError("Expected a single activity summary block in README.md.")
        before, _, rest = current.partition(START)
        _, _, after = rest.partition(END)
        updated = f"{before}{START}\n{summary}\n{END}{after}"

        with TemporaryDirectory(dir=ROOT, prefix=".github-activity-") as directory:
            staged_readme = Path(directory) / "README.md"
            staged_graph = Path(directory) / "contributions.svg"
            backup = Path(directory) / "previous.svg"
            staged_readme.write_text(updated, encoding="utf-8", newline="\n")
            staged_graph.write_text(svg, encoding="utf-8", newline="\n")
            if graph.exists():
                backup.write_bytes(graph.read_bytes())
            staged_graph.replace(graph)
            try:
                staged_readme.replace(readme)
            except OSError:
                if backup.exists():
                    backup.replace(graph)
                else:
                    graph.unlink()
                raise
    finally:
        lock.unlink()


def main():
    request = Request(
        CALENDAR_URL,
        headers={"User-Agent": "GitHub-profile-calendar-refresh", "Accept-Language": "en-US"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            days = parse_days(response.read().decode("utf-8"))
        write_snapshot(days)
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Activity refresh failed: {error}") from error
    print(f"Refreshed the public GitHub calendar through {days[-1].day}.")


if __name__ == "__main__":
    main()
