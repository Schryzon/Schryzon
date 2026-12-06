import os
import sys
import xml.etree.ElementTree as ET
from typing import Dict, List, Tuple

PROFILE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profile")

SANS_FONT = "'Segoe UI', system-ui, -apple-system, Ubuntu, 'Helvetica Neue', sans-serif"
MONO_FONT = "'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "filename": "banner-dark.svg",
        "bg": "#1E1E2E",
        "surface_border": "#313244",
        "text_primary": "#CDD6F4",
        "text_secondary": "#a6adc8",
        "accent": "#b27ae4",
        "rule_muted": "#313244",
        "colophon_bg": "#181825",
    },
    "light": {
        "filename": "banner-light.svg",
        "bg": "#F8F7FC",
        "surface_border": "#DDD6EC",
        "text_primary": "#181825",
        "text_secondary": "#4c4f69",
        "accent": "#6d28d9",
        "rule_muted": "#DDD6EC",
        "colophon_bg": "#EFEBF9",
    },
}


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


class Profile_Banner_Generator:
    def __init__(self, target_dir: str = PROFILE_DIR):
        self.target_dir = target_dir
        os.makedirs(self.target_dir, exist_ok=True)

    def verify_theme_contrast(self, mode: str, theme: Dict[str, str]) -> List[Tuple[str, float]]:
        pairs = [
            ("text_primary on bg", theme["text_primary"], theme["bg"], 4.5),
            ("text_secondary on bg", theme["text_secondary"], theme["bg"], 4.5),
            ("accent on bg", theme["accent"], theme["bg"], 4.5),
            ("text_primary on colophon_bg", theme["text_primary"], theme["colophon_bg"], 4.5),
            ("text_secondary on colophon_bg", theme["text_secondary"], theme["colophon_bg"], 4.5),
            ("accent on colophon_bg", theme["accent"], theme["colophon_bg"], 4.5),
        ]
        results: List[Tuple[str, float]] = []
        for label, fg, bg, minimum in pairs:
            ratio = contrast_ratio(fg, bg)
            results.append((label, ratio))
            if ratio < minimum:
                raise ValueError(f"[{mode}] Contrast failure for {label}: {ratio:.2f}:1 < {minimum}:1")
        return results

    def build_banner_svg(self, mode: str, theme: Dict[str, str]) -> str:
        return f"""<svg width="850" height="176" viewBox="0 0 850 176" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Schryzon's Cyberspace - Cloud, DevOps, Backend, and Networking">
  <title>Schryzon's Cyberspace</title>
  <desc>Profile header for I Nyoman Widiyasa Jayananda (Schryzon): Cloud, DevOps, Backend, and Networking.</desc>
  <style>
    .sans {{ font-family: {SANS_FONT}; }}
    .mono {{ font-family: {MONO_FONT}; }}
  </style>

  <!-- Base editorial card surface -->
  <rect x="0.75" y="0.75" width="848.5" height="174.5" rx="8" fill="{theme['bg']}" stroke="{theme['surface_border']}" stroke-width="1.5"/>

  <!-- Top accent bar marking primary hierarchy anchor -->
  <rect x="36" y="30" width="44" height="3" rx="1.5" fill="{theme['accent']}"/>

  <!-- Left column: asymmetric typographic display -->
  <text class="sans" x="36" y="84" font-size="34" font-weight="700" letter-spacing="-0.4">
    <tspan fill="{theme['accent']}">&#x300E;</tspan><tspan fill="{theme['text_primary']}"> Schryzon's Cyberspace </tspan><tspan fill="{theme['accent']}">&#x300F;</tspan>
  </text>

  <text class="sans" x="38" y="116" font-size="15" font-weight="500" fill="{theme['text_secondary']}">Cloud, DevOps, Backend, and Networking</text>

  <line x1="38" y1="136" x2="540" y2="136" stroke="{theme['rule_muted']}" stroke-width="1"/>
  <text class="mono" x="38" y="156" font-size="12" fill="{theme['text_secondary']}">I Nyoman Widiyasa Jayananda (Jay) &#x00B7; Informatics '24, UNRAM</text>

  <!-- Right column: editorial colophon panel -->
  <rect x="596" y="28" width="218" height="120" rx="6" fill="{theme['colophon_bg']}" stroke="{theme['surface_border']}" stroke-width="1"/>
  <text class="sans" x="614" y="56" font-size="18" font-weight="700" fill="{theme['accent']}" letter-spacing="1">&#x30B7;&#x30E5;&#x30E9;&#x30A4;&#x30BE;&#x30F3;</text>
  <line x1="614" y1="68" x2="796" y2="68" stroke="{theme['rule_muted']}" stroke-width="1"/>
  <text class="mono" x="614" y="88" font-size="11.5" fill="{theme['text_primary']}">Mataram, Indonesia</text>
  <text class="mono" x="614" y="108" font-size="11.5" fill="{theme['text_secondary']}">Building since 2021</text>
  <text class="mono" x="614" y="132" font-size="12" font-weight="600" fill="{theme['accent']}">&#x1F41F; glub glub</text>
</svg>
"""

    def generate_all(self) -> Dict[str, str]:
        written_paths: Dict[str, str] = {}
        for mode, theme in THEMES.items():
            contrast_results = self.verify_theme_contrast(mode, theme)
            svg_content = self.build_banner_svg(mode, theme)

            if "\u2014" in svg_content:
                raise ValueError(f"[{mode}] Em dash detected in generated SVG (violates R-02).")

            ET.fromstring(svg_content)

            out_path = os.path.join(self.target_dir, theme["filename"])
            with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(svg_content)

            written_paths[mode] = out_path
            min_ratio = min(ratio for _, ratio in contrast_results)
            print(
                f"[GENERATED] {theme['filename']} ({len(svg_content)} bytes) | "
                f"min WCAG contrast: {min_ratio:.2f}:1"
            )

        return written_paths


def main() -> None:
    generator = Profile_Banner_Generator(PROFILE_DIR)
    generator.generate_all()
    print("\n[SUCCESS] Editorial dark/light banners generated, XML-checked, and WCAG AA verified.")


if __name__ == "__main__":
    main()
