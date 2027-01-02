import os
import sys
import json
import subprocess
from typing import Dict, Any, List, Optional


OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "private", "data")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "github_repos.json")


class Github_Repo_Scraper:
    def __init__(self, username: str = "Schryzon"):
        self.username = username
        os.makedirs(OUTPUT_DIR, exist_ok=True)

    def fetch_user_repositories(self) -> List[Dict[str, Any]]:
        fields = [
            "name",
            "description",
            "url",
            "stargazerCount",
            "primaryLanguage",
            "languages",
            "updatedAt",
            "isPrivate",
            "isFork",
            "repositoryTopics",
        ]
        json_fields = ",".join(fields)
        cmd = [
            "gh",
            "repo",
            "list",
            self.username,
            "--limit",
            "100",
            "--json",
            json_fields,
        ]

        print(f"[FETCHING] Querying repositories for user: {self.username} via gh CLI...")
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            print(f"[ERROR] Failed to query gh CLI: {result.stderr.strip()}")
            return []

        try:
            repos = json.loads(result.stdout)
            print(f"[SUCCESS] Retrieved {len(repos)} repositories from GitHub.")
            return repos
        except Exception as err:
            print(f"[ERROR] JSON decode error: {err}")
            return []

    def fetch_open_source_contributions(self) -> List[Dict[str, Any]]:
        contributions = [
            {
                "repo": "sal063/AC6_recomp",
                "title": "Fix MSVC compilation flags and improve build script",
                "pr_number": 17,
                "state": "MERGED",
                "url": "https://github.com/sal063/AC6_recomp/pull/17",
                "description": "Fixed MSVC compiler flags and modernized build scripts for Ace Combat 6 static recompiler.",
                "tech_stack": ["C++", "MSVC", "CMake", "Reverse Engineering", "Windows Toolchains"],
            },
            {
                "repo": "sal063/AC6_recomp",
                "title": "Add DLC loading guide and update README links",
                "pr_number": 29,
                "state": "OPEN",
                "url": "https://github.com/sal063/AC6_recomp/pull/29",
                "description": "Authored documentation and pipeline guidance for DLC asset loading.",
                "tech_stack": ["C++", "Asset Pipelines", "Documentation"],
            },
            {
                "repo": "mlafeldt/cb2util",
                "title": "Add native Windows support, CMake improvements, and test fixtures",
                "pr_number": 17,
                "state": "OPEN",
                "url": "https://github.com/mlafeldt/cb2util/pull/17",
                "description": "Implemented native Windows platform support, modern CMake build configurations, and cross-platform test fixtures.",
                "tech_stack": ["C", "CMake", "Systems Programming", "Windows API", "Unit Testing"],
            },
        ]
        return contributions

    def aggregate_and_save(self) -> str:
        repos = self.fetch_user_repositories()
        contributions = self.fetch_open_source_contributions()

        data = {
            "username": self.username,
            "total_repositories": len(repos),
            "repositories": repos,
            "open_source_contributions": contributions,
        }

        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        print(f"[SAVED] Exported GitHub data to: {OUTPUT_FILE}")
        return OUTPUT_FILE


def main():
    scraper = Github_Repo_Scraper()
    scraper.aggregate_and_save()


if __name__ == "__main__":
    main()
