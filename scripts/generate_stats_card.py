import datetime
import html
import json
import math
import os
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Tuple

GITHUB_USERNAME = os.getenv("GITHUB_USERNAME", "Schryzon")
PROFILE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profile")
OUTPUT_PATH = os.path.join(PROFILE_DIR, "stats.svg")
GRAPHQL_URL = "https://api.github.com/graphql"

PALETTE = {
    "bg": "#1E1E2E",
    "track": "#313244",
    "accent": "#b27ae4",
    "text_primary": "#CDD6F4",
    "text_secondary": "#a6adc8",
}

SANS_FONT = "'Segoe UI', system-ui, -apple-system, Ubuntu, 'Helvetica Neue', sans-serif"

OCTICON_PATHS = {
    "stars": "M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25zm0 2.445L6.615 5.5a.75.75 0 01-.564.41l-3.097.45 2.24 2.184a.75.75 0 01.216.664l-.528 3.084 2.769-1.456a.75.75 0 01.698 0l2.77 1.456-.53-3.084a.75.75 0 01.216-.664l2.24-2.183-3.096-.45a.75.75 0 01-.564-.41L8 2.694v.001z",
    "commits": "M1.643 3.143L.427 1.927A.25.25 0 000 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 00.177-.427L2.715 4.215a6.5 6.5 0 11-1.18 4.458.75.75 0 10-1.493.154 8.001 8.001 0 101.6-5.684zM7.75 4a.75.75 0 01.75.75v2.992l2.028.812a.75.75 0 01-.557 1.392l-2.5-1A.75.75 0 017 8.25v-3.5A.75.75 0 017.75 4z",
    "prs": "M7.177 3.073L9.573.677A.25.25 0 0110 .854v4.792a.25.25 0 01-.427.177L7.177 3.427a.25.25 0 010-.354zM3.75 2.5a.75.75 0 100 1.5.75.75 0 000-1.5zm-2.25.75a2.25 2.25 0 113 2.122v5.256a2.251 2.251 0 11-1.5 0V5.372A2.25 2.25 0 011.5 3.25zM11 2.5h-1V4h1a1 1 0 011 1v5.628a2.251 2.251 0 101.5 0V5A2.5 2.5 0 0011 2.5zm1 10.25a.75.75 0 111.5 0 .75.75 0 01-1.5 0zM3.75 12a.75.75 0 100 1.5.75.75 0 000-1.5z",
    "issues": "M8 1.5a6.5 6.5 0 100 13 6.5 6.5 0 000-13zM0 8a8 8 0 1116 0A8 8 0 010 8zm9 3a1 1 0 11-2 0 1 1 0 012 0zm-.25-6.25a.75.75 0 00-1.5 0v3.5a.75.75 0 001.5 0v-3.5z",
    "contribs": "M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8zM5 12.25v3.25a.25.25 0 00.4.2l1.45-1.087a.25.25 0 01.3 0L8.6 15.7a.25.25 0 00.4-.2v-3.25a.25.25 0 00-.25-.25h-3.5a.25.25 0 00-.25.25z",
}


def resolve_github_token() -> str:
    for env_key in ("GH_PAT", "PAT", "GH_TOKEN", "GITHUB_TOKEN"):
        value = os.getenv(env_key, "").strip()
        if value:
            return value

    res = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True)
    return res.stdout.strip()


def hex_to_relative_luminance(hex_color: str) -> float:
    cleaned = hex_color.lstrip("#")
    channels = [int(cleaned[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    linear = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        for c in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    lum_fg = hex_to_relative_luminance(fg_hex)
    lum_bg = hex_to_relative_luminance(bg_hex)
    lighter = max(lum_fg, lum_bg)
    darker = min(lum_fg, lum_bg)
    return (lighter + 0.05) / (darker + 0.05)


def calculate_rank(
    commits: int,
    prs: int,
    issues: int,
    reviews: int,
    stars: int,
    followers: int,
    all_commits: bool = True,
) -> Tuple[str, float]:
    commits_median = 1000.0 if all_commits else 250.0
    commits_weight = 2.0
    prs_median, prs_weight = 50.0, 3.0
    issues_median, issues_weight = 25.0, 1.0
    reviews_median, reviews_weight = 2.0, 1.0
    stars_median, stars_weight = 50.0, 4.0
    followers_median, followers_weight = 10.0, 1.0

    total_weight = (
        commits_weight
        + prs_weight
        + issues_weight
        + reviews_weight
        + stars_weight
        + followers_weight
    )

    def exp_cdf(x: float) -> float:
        return 1.0 - (2.0 ** (-x))

    def log_norm_cdf(x: float) -> float:
        return x / (1.0 + x)

    score = (
        commits_weight * exp_cdf(commits / commits_median)
        + prs_weight * exp_cdf(prs / prs_median)
        + issues_weight * exp_cdf(issues / issues_median)
        + reviews_weight * exp_cdf(reviews / reviews_median)
        + stars_weight * log_norm_cdf(stars / stars_median)
        + followers_weight * log_norm_cdf(followers / followers_median)
    ) / total_weight

    percentile = max(0.0, min(100.0, (1.0 - score) * 100.0))
    thresholds = [1.0, 12.5, 25.0, 37.5, 50.0, 62.5, 75.0, 87.5, 100.0]
    levels = ["S", "A+", "A", "A-", "B+", "B", "B-", "C+", "C"]

    level = levels[-1]
    for limit, candidate in zip(thresholds, levels):
        if percentile <= limit:
            level = candidate
            break

    return level, percentile


class Stats_Card_Generator:
    def __init__(self, username: str, token: str, output_path: str = OUTPUT_PATH):
        self.username = username
        self.token = token
        self.output_path = output_path

    def query_graphql(self, query: str, variables: Dict[str, Any]) -> Dict[str, Any]:
        payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
        req = urllib.request.Request(
            GRAPHQL_URL,
            data=payload,
            headers={
                "Authorization": f"bearer {self.token}",
                "Content-Type": "application/json",
                "User-Agent": "Schryzon-Stats-Generator/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))

        if body.get("errors"):
            raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")

        return body["data"]

    def fetch_profile_stats(self) -> Dict[str, Any]:
        base_query = """
        query($login: String!, $after: String) {
          user(login: $login) {
            name
            login
            createdAt
            followers { totalCount }
            pullRequests(first: 1) { totalCount }
            openIssues: issues(states: OPEN) { totalCount }
            closedIssues: issues(states: CLOSED) { totalCount }
            contributionsCollection {
              totalPullRequestReviewContributions
            }
            repositoriesContributedTo(
              first: 1
              contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]
            ) { totalCount }
            repositories(
              first: 100
              ownerAffiliations: OWNER
              orderBy: { direction: DESC, field: STARGAZERS }
              after: $after
            ) {
              nodes { stargazers { totalCount } }
              pageInfo { hasNextPage endCursor }
            }
          }
        }
        """

        total_stars = 0
        after_cursor = None
        user_meta: Dict[str, Any] = {}

        while True:
            data = self.query_graphql(base_query, {"login": self.username, "after": after_cursor})
            user = data["user"]
            if not user:
                raise RuntimeError(f"User '{self.username}' not found via GraphQL.")

            if not user_meta:
                user_meta = user

            repos = user["repositories"]
            total_stars += sum(node["stargazers"]["totalCount"] for node in repos["nodes"])
            if not repos["pageInfo"]["hasNextPage"]:
                break
            after_cursor = repos["pageInfo"]["endCursor"]

        created_year = int(user_meta["createdAt"][:4])
        current_year = datetime.datetime.now(datetime.timezone.utc).year

        year_fragments: List[str] = []
        for year in range(created_year, current_year + 1):
            year_fragments.append(
                f'y{year}: contributionsCollection(from: "{year}-01-01T00:00:00Z", to: "{year}-12-31T23:59:59Z") '
                "{ totalCommitContributions restrictedContributionsCount contributionCalendar { totalContributions } }"
            )

        years_query = (
            "query($login: String!) { user(login: $login) { "
            + " ".join(year_fragments)
            + " } }"
        )
        years_data = self.query_graphql(years_query, {"login": self.username})["user"]

        total_contributions = 0
        total_commits_plus_private = 0
        for year in range(created_year, current_year + 1):
            bucket = years_data[f"y{year}"]
            total_contributions += bucket["contributionCalendar"]["totalContributions"]
            total_commits_plus_private += (
                bucket["totalCommitContributions"] + bucket["restrictedContributionsCount"]
            )

        total_prs = user_meta["pullRequests"]["totalCount"]
        total_issues = (
            user_meta["openIssues"]["totalCount"] + user_meta["closedIssues"]["totalCount"]
        )
        total_reviews = user_meta["contributionsCollection"]["totalPullRequestReviewContributions"]
        contributed_to = user_meta["repositoriesContributedTo"]["totalCount"]
        followers = user_meta["followers"]["totalCount"]

        rank_level, rank_percentile = calculate_rank(
            commits=total_contributions,
            prs=total_prs,
            issues=total_issues,
            reviews=total_reviews,
            stars=total_stars,
            followers=followers,
            all_commits=True,
        )

        return {
            "display_name": user_meta.get("name") or user_meta["login"],
            "created_year": created_year,
            "current_year": current_year,
            "stars": total_stars,
            "contributions": total_contributions,
            "commits_plus_private": total_commits_plus_private,
            "prs": total_prs,
            "issues": total_issues,
            "contributed_to": contributed_to,
            "rank_level": rank_level,
            "rank_percentile": rank_percentile,
        }

    def verify_contrast(self) -> float:
        checks = [
            ("text_primary on bg", PALETTE["text_primary"], PALETTE["bg"]),
            ("text_secondary on bg", PALETTE["text_secondary"], PALETTE["bg"]),
            ("accent on bg", PALETTE["accent"], PALETTE["bg"]),
        ]
        min_ratio = 99.0
        for label, fg, bg in checks:
            ratio = contrast_ratio(fg, bg)
            min_ratio = min(min_ratio, ratio)
            if ratio < 4.5:
                raise ValueError(f"WCAG contrast failure for {label}: {ratio:.2f}:1 < 4.5:1")
        return min_ratio

    def render_svg(self, stats: Dict[str, Any]) -> str:
        safe_name = html.escape(f"{stats['display_name']}'s GitHub Stats")
        desc_text = html.escape(
            f"Total Stars Earned: {stats['stars']:,}, "
            f"Total Contributions ({stats['created_year']}-{stats['current_year']}): {stats['contributions']:,}, "
            f"Total PRs: {stats['prs']:,}, "
            f"Total Issues: {stats['issues']:,}, "
            f"Contributed to (last year): {stats['contributed_to']:,}"
        )

        rows = [
            ("stars", "Total Stars Earned:", f"{stats['stars']:,}"),
            ("commits", "Total Contributions:", f"{stats['contributions']:,}"),
            ("prs", "Total PRs:", f"{stats['prs']:,}"),
            ("issues", "Total Issues:", f"{stats['issues']:,}"),
            ("contribs", "Contributed to (last year):", f"{stats['contributed_to']:,}"),
        ]

        row_svg_parts: List[str] = []
        start_y = 70
        row_step = 24
        for idx, (key, label, value) in enumerate(rows):
            y_pos = start_y + idx * row_step
            icon_path = OCTICON_PATHS[key]
            row_svg_parts.append(
                f'  <g transform="translate(25, {y_pos})">\n'
                f'    <svg x="0" y="-12" width="16" height="16" viewBox="0 0 16 16" fill="{PALETTE["accent"]}" aria-hidden="true">\n'
                f'      <path fill-rule="evenodd" d="{icon_path}"/>\n'
                f"    </svg>\n"
                f'    <text class="label" x="25" y="0">{html.escape(label)}</text>\n'
                f'    <text class="value" x="232" y="0" data-testid="{key}">{html.escape(value)}</text>\n'
                f"  </g>"
            )

        rows_block = "\n".join(row_svg_parts)

        radius = 40.0
        circumference = 2.0 * math.pi * radius
        progress_fraction = max(0.05, min(1.0, (100.0 - stats["rank_percentile"]) / 100.0))
        dash_offset = circumference * (1.0 - progress_fraction)
        year_span = f"{stats['created_year']} - {stats['current_year']}"

        svg = f"""<svg width="467" height="195" viewBox="0 0 467 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="titleId descId">
  <title id="titleId">{safe_name}, Rank: {html.escape(stats['rank_level'])}</title>
  <desc id="descId">{desc_text}</desc>
  <style>
    .header {{ font: 600 17px {SANS_FONT}; fill: {PALETTE['accent']}; }}
    .label {{ font: 600 13.5px {SANS_FONT}; fill: {PALETTE['text_primary']}; }}
    .value {{ font: 700 13.5px {SANS_FONT}; fill: {PALETTE['text_primary']}; }}
    .rank-letter {{ font: 800 24px {SANS_FONT}; fill: {PALETTE['text_primary']}; }}
    .rank-caption {{ font: 500 11px {SANS_FONT}; fill: {PALETTE['text_secondary']}; }}
  </style>

  <rect x="0.5" y="0.5" width="466" height="194" rx="4.5" fill="{PALETTE['bg']}" stroke="none"/>

  <text class="header" x="25" y="36" data-testid="header">{safe_name}</text>

{rows_block}

  <g transform="translate(388, 108)" data-testid="rank-circle">
    <circle cx="0" cy="0" r="{radius:.0f}" fill="none" stroke="{PALETTE['track']}" stroke-width="6"/>
    <circle cx="0" cy="0" r="{radius:.0f}" fill="none" stroke="{PALETTE['accent']}" stroke-width="6" stroke-linecap="round" stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dash_offset:.2f}" transform="rotate(-90)"/>
    <text class="rank-letter" x="0" y="1" text-anchor="middle" dominant-baseline="central" data-testid="level-rank-icon">{html.escape(stats['rank_level'])}</text>
    <text class="rank-caption" x="0" y="59" text-anchor="middle">{html.escape(year_span)}</text>
  </g>
</svg>
"""
        if "\u2014" in svg:
            raise ValueError("Em dash detected in stats.svg (violates R-02).")
        ET.fromstring(svg)
        return svg

    def generate(self) -> Dict[str, Any]:
        min_ratio = self.verify_contrast()
        stats = self.fetch_profile_stats()
        svg = self.render_svg(stats)

        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        with open(self.output_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(svg)

        print(
            f"[GENERATED] {self.output_path} ({len(svg)} bytes) | "
            f"Stars={stats['stars']:,} | Contributions({stats['created_year']}-{stats['current_year']})={stats['contributions']:,} | "
            f"PRs={stats['prs']:,} | Issues={stats['issues']:,} | Rank={stats['rank_level']} | "
            f"min WCAG={min_ratio:.2f}:1"
        )
        return stats


def main() -> None:
    token = resolve_github_token()
    if not token:
        print("[ERROR] No GitHub token available (set GH_PAT, GH_TOKEN, or GITHUB_TOKEN).")
        sys.exit(1)

    generator = Stats_Card_Generator(GITHUB_USERNAME, token, OUTPUT_PATH)
    generator.generate()


if __name__ == "__main__":
    main()
