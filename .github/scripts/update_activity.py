"""Generate the live Forest Mint Rocket Shooter GitHub Activity SVG."""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GH_USERNAME", "Shirishaaa08")
OUTPUT_PATH = Path(os.environ.get("OUTPUT_SVG", "assets/activity-05-v3.svg"))

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""

LEVEL_COLORS = {
    "NONE": "#0F1F1A",
    "FIRST_QUARTILE": "#24443A",
    "SECOND_QUARTILE": "#2F6F60",
    "THIRD_QUARTILE": "#3FAF98",
    "FOURTH_QUARTILE": "#5EEAD4",
}


def fetch_calendar(username: str, token: str) -> dict:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Shirishaaa08-Activity-Updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    """Return (current_streak, longest_streak) from chronological contribution days."""
    longest = 0
    running = 0
    for day in days:
        if day["contributionCount"] > 0:
            running += 1
            if running > longest:
                longest = running
        else:
            running = 0

    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    # Count backwards; allow today to be 0 if yesterday had a contribution
    idx = len(days) - 1
    if idx >= 0 and days[idx]["date"] == today and days[idx]["contributionCount"] == 0:
        idx -= 1
    current = 0
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1
    return current, longest


def render_svg(calendar: dict) -> str:
    all_weeks = calendar["weeks"]
    all_days = [d for w in all_weeks for d in w["contributionDays"]]
    current_streak, longest_streak = compute_streaks(all_days)
    total_contributions = calendar["totalContributions"]

    weeks = all_weeks[-27:]
    col_step = 20
    row_step = 14
    cell_size = 11

    grid_rects: list[str] = []
    # Track empty cells per column (from bottom row=6 up to row=0)
    col_empty_top: list[tuple[int, int, list[int]]] = []

    for col_idx, week in enumerate(weeks):
        x = col_idx * col_step
        days = week["contributionDays"]
        # Pad incomplete final week if needed
        col_levels = [d["contributionLevel"] for d in days]
        for row_idx, level in enumerate(col_levels):
            y = row_idx * row_step
            fill = LEVEL_COLORS.get(level, "#0F1F1A")
            if level == "NONE":
                grid_rects.append(
                    f'    <rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" rx="2.5" fill="#0F1F1A" stroke="#2A4A40" stroke-width="0.6"/>'
                )
            else:
                grid_rects.append(
                    f'    <rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" rx="2.5" fill="{fill}"/>'
                )

        # Find contiguous empty cells from the bottom of this column upward
        empty_rows: list[int] = []
        for r in range(len(col_levels) - 1, -1, -1):
            if col_levels[r] == "NONE":
                empty_rows.append(r)
            else:
                break
        if empty_rows:
            col_empty_top.append((col_idx, x, empty_rows))

    # Pick up to 5 well-spaced columns with empty spaces (preferring taller empty lanes)
    selected: list[tuple[int, int, list[int]]] = []
    if col_empty_top:
        step = max(1, len(col_empty_top) // 5)
        for i in range(0, len(col_empty_top), step):
            selected.append(col_empty_top[i])
            if len(selected) == 5:
                break

    shots_svg: list[str] = []
    ship_positions: list[str] = []
    key_times: list[str] = []

    if selected:
        n = len(selected)
        for idx, (_, col_x, empty_rows) in enumerate(selected):
            ship_x = col_x + cell_size / 2
            ship_positions.append(f"{ship_x:g} 106")
            start_t = idx / n
            mid_t = start_t + (0.12 if n >= 4 else 0.16)
            end_t = min(0.98, start_t + (0.18 if n >= 4 else 0.24))
            key_times.append(f"{start_t:.2f}")

            top_y = empty_rows[-1] * row_step
            accent = "#99F6E4" if idx % 2 == 0 else "#5EEAD4"
            laser_x = col_x + (cell_size - 2.5) / 2

            if start_t == 0:
                y_vals = f"102;{top_y};{top_y}"
                y_kt = f"0;{end_t:.2f};1"
                op_vals = "0;1;1;0;0"
                op_kt = f"0;0.02;{mid_t:.2f};{end_t:.2f};1"
            else:
                y_vals = f"102;102;{top_y};{top_y}"
                y_kt = f"0;{start_t:.2f};{end_t:.2f};1"
                op_vals = "0;0;1;1;0;0"
                op_kt = f"0;{start_t:.2f};{(start_t + 0.02):.2f};{mid_t:.2f};{end_t:.2f};1"

            shots_svg.append(
                f'    <rect x="{laser_x:g}" y="102" width="2.5" height="10" rx="1.25" fill="{accent}" opacity="0">\n'
                f'      <animate attributeName="y" values="{y_vals}" keyTimes="{y_kt}" dur="6s" repeatCount="indefinite"/>\n'
                f'      <animate attributeName="opacity" values="{op_vals}" keyTimes="{op_kt}" dur="6s" repeatCount="indefinite"/>\n'
                f"    </rect>"
            )
            shots_svg.append(
                f'    <rect x="{col_x}" y="{top_y}" width="{cell_size}" height="{cell_size}" rx="2.5" fill="{accent}" opacity="0">\n'
                f'      <animate attributeName="opacity" values="0;0;0.65;0;0" keyTimes="0;{mid_t:.2f};{end_t:.2f};{min(0.99, end_t + 0.06):.2f};1" dur="6s" repeatCount="indefinite"/>\n'
                f"    </rect>"
            )

        ship_positions.append(ship_positions[0])
        key_times.append("1")
    else:
        ship_positions = ["47 106", "467 106", "47 106"]
        key_times = ["0", "0.5", "1"]

    ship_vals = "; ".join(ship_positions)
    ship_kt = "; ".join(key_times)
    day_word = "day" if current_streak == 1 else "days"
    long_word = "day" if longest_streak == 1 else "days"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 246" width="900" height="246" role="img" aria-label="05 GitHub Activity Space Shooter — {USERNAME}">
  <rect width="900" height="246" rx="16" fill="#0F1F1A"/>
  <rect x="0.75" y="0.75" width="898.5" height="244.5" rx="15.5" fill="none" stroke="#2A4A40" stroke-width="1.5"/>

  <text x="28" y="34" fill="#5EEAD4" font-family="'Consolas', monospace" font-size="12" font-weight="bold" letter-spacing="1.4">05 / GITHUB ACTIVITY</text>
  <text x="872" y="34" text-anchor="end" fill="#A7C4BA" font-family="'Consolas', monospace" font-size="11" letter-spacing="1.2">ROCKET SHOOTER · LIVE 26 WEEKS</text>
  <line x1="28" y1="48" x2="872" y2="48" stroke="#2A4A40" stroke-width="1"/>

  <rect x="28" y="64" width="590" height="162" rx="12" fill="#18302A" stroke="#2A4A40" stroke-width="1.2"/>

  <g transform="translate(46, 76)">
{chr(10).join(grid_rects)}

{chr(10).join(shots_svg)}

    <g transform="translate({ship_positions[0]})">
      <animateTransform
        attributeName="transform"
        type="translate"
        values="{ship_vals}"
        keyTimes="{ship_kt}"
        dur="6s"
        repeatCount="indefinite"/>
      <polygon points="-3,13 0,19 3,13" fill="#99F6E4" opacity="0.85">
        <animate attributeName="opacity" values="0.9;0.4;0.9" dur="0.3s" repeatCount="indefinite"/>
      </polygon>
      <polygon points="-8,13 -3,6 -3,13" fill="#3FAF98"/>
      <polygon points="8,13 3,6 3,13" fill="#3FAF98"/>
      <polygon points="0,0 -4.5,13 4.5,13" fill="#5EEAD4"/>
      <circle cx="0" cy="7.5" r="1.8" fill="#0F1F1A"/>
    </g>

    <text x="0" y="138" fill="#A7C4BA" font-family="'Consolas', monospace" font-size="10">Less</text>
    <rect x="34" y="128" width="11" height="11" rx="2.5" fill="#0F1F1A" stroke="#2A4A40" stroke-width="0.6"/>
    <rect x="49" y="128" width="11" height="11" rx="2.5" fill="#24443A"/>
    <rect x="64" y="128" width="11" height="11" rx="2.5" fill="#2F6F60"/>
    <rect x="79" y="128" width="11" height="11" rx="2.5" fill="#3FAF98"/>
    <rect x="94" y="128" width="11" height="11" rx="2.5" fill="#5EEAD4"/>
    <text x="112" y="138" fill="#A7C4BA" font-family="'Consolas', monospace" font-size="10">More</text>
  </g>

  <g transform="translate(634, 64)">
    <rect x="0" y="0" width="238" height="48" rx="10" fill="#18302A" stroke="#2A4A40" stroke-width="1.2"/>
    <text x="16" y="29" fill="#A7C4BA" font-family="'Consolas', monospace" font-size="10" letter-spacing="0.8">CURRENT STREAK</text>
    <text x="222" y="30" text-anchor="end" fill="#5EEAD4" font-family="'Segoe UI', sans-serif" font-size="16" font-weight="800">{current_streak} {day_word}</text>

    <rect x="0" y="57" width="238" height="48" rx="10" fill="#18302A" stroke="#2A4A40" stroke-width="1.2"/>
    <text x="16" y="86" fill="#A7C4BA" font-family="'Consolas', monospace" font-size="10" letter-spacing="0.8">LONGEST STREAK</text>
    <text x="222" y="87" text-anchor="end" fill="#99F6E4" font-family="'Segoe UI', sans-serif" font-size="16" font-weight="800">{longest_streak} {long_word}</text>

    <rect x="0" y="114" width="238" height="48" rx="10" fill="#18302A" stroke="#2A4A40" stroke-width="1.2"/>
    <text x="16" y="143" fill="#A7C4BA" font-family="'Consolas', monospace" font-size="10" letter-spacing="0.8">CONTRIBUTIONS (YEAR)</text>
    <text x="222" y="144" text-anchor="end" fill="#ECFDF5" font-family="'Segoe UI', sans-serif" font-size="16" font-weight="800">{total_contributions}</text>
  </g>
</svg>
"""


def main() -> None:
    token = os.environ["GITHUB_TOKEN"]
    calendar = fetch_calendar(USERNAME, token)
    svg = render_svg(calendar)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
