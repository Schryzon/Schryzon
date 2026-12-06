import io
import os
import requests
from PIL import Image, ImageDraw, ImageFont

PUBLIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public")
OUTPUT_PATH = os.path.join(PUBLIC_DIR, "og-image.png")
AVATAR_URL = "https://avatars.githubusercontent.com/u/89343611?v=4"

WIDTH = 1200
HEIGHT = 630

PALETTE = {
    "bg": "#1E1E2E",
    "panel": "#181825",
    "border": "#313244",
    "text_primary": "#CDD6F4",
    "text_secondary": "#a6adc8",
    "accent": "#b27ae4",
}

FONT_DIR = r"C:\Windows\Fonts"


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


def load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    path = os.path.join(FONT_DIR, filename)
    return ImageFont.truetype(path, size=size)


class Og_Image_Generator:
    def __init__(self, output_path: str = OUTPUT_PATH):
        self.output_path = output_path

    def verify_contrast(self) -> float:
        checks = [
            ("text_primary on bg", PALETTE["text_primary"], PALETTE["bg"]),
            ("text_secondary on bg", PALETTE["text_secondary"], PALETTE["bg"]),
            ("accent on bg", PALETTE["accent"], PALETTE["bg"]),
            ("text_primary on panel", PALETTE["text_primary"], PALETTE["panel"]),
            ("text_secondary on panel", PALETTE["text_secondary"], PALETTE["panel"]),
            ("accent on panel", PALETTE["accent"], PALETTE["panel"]),
        ]
        min_ratio = 99.0
        for label, fg, bg in checks:
            ratio = contrast_ratio(fg, bg)
            min_ratio = min(min_ratio, ratio)
            if ratio < 4.5:
                raise ValueError(f"Contrast check failed for {label}: {ratio:.2f}:1 < 4.5:1")
        return min_ratio

    def fetch_avatar(self, size: int) -> Image.Image:
        resp = requests.get(AVATAR_URL, timeout=15)
        resp.raise_for_status()
        avatar = Image.open(io.BytesIO(resp.content)).convert("RGBA")
        avatar = avatar.resize((size, size), Image.Resampling.LANCZOS)

        mask = Image.new("L", (size, size), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle([(0, 0), (size - 1, size - 1)], radius=18, fill=255)

        rounded = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        rounded.paste(avatar, (0, 0), mask)
        return rounded

    def generate(self) -> str:
        min_ratio = self.verify_contrast()

        img = Image.new("RGBA", (WIDTH, HEIGHT), PALETTE["bg"])
        draw = ImageDraw.Draw(img)

        # Outer editorial frame
        draw.rounded_rectangle(
            [(24, 24), (WIDTH - 25, HEIGHT - 25)],
            radius=16,
            fill=PALETTE["bg"],
            outline=PALETTE["border"],
            width=2,
        )

        # Top amethyst accent rule
        draw.rounded_rectangle([(76, 86), (164, 92)], radius=3, fill=PALETTE["accent"])

        # Fonts
        font_jp_title = load_font("YuGothB.ttc", 68)
        font_title = load_font("segoeuib.ttf", 72)
        font_subtitle = load_font("segoeui.ttf", 30)
        font_body = load_font("segoeui.ttf", 24)
        font_mono_sm = load_font("CascadiaMono.ttf", 21)
        font_mono_md = load_font("CascadiaMono.ttf", 24)
        font_jp_colophon = load_font("YuGothB.ttc", 30)

        # Asymmetric left display headline: align visible stroke of fullwidth bracket to x=76
        x_cursor = 42
        y_title = 128
        draw.text((x_cursor, y_title + 4), "\u300e", font=font_jp_title, fill=PALETTE["accent"])
        left_br_w = draw.textlength("\u300e", font=font_jp_title)
        x_cursor += left_br_w + 4

        draw.text((x_cursor, y_title), "Schryzon", font=font_title, fill=PALETTE["text_primary"])
        name_w = draw.textlength("Schryzon", font=font_title)
        x_cursor += name_w + 6

        draw.text((x_cursor, y_title + 4), "\u300f", font=font_jp_title, fill=PALETTE["accent"])

        # Full name and role
        draw.text((76, 232), "I Nyoman Widiyasa Jayananda", font=font_subtitle, fill=PALETTE["text_primary"])
        draw.text((76, 282), "Cloud, DevOps, Backend, and Networking", font=font_body, fill=PALETTE["text_secondary"])

        # Structural horizontal divider
        draw.line([(76, 352), (760, 352)], fill=PALETTE["border"], width=2)

        # Real factual highlights (zero fabricated metrics)
        draw.text((76, 384), "Informatics Engineering '24, Universitas Mataram", font=font_body, fill=PALETTE["text_primary"])
        draw.text((76, 426), "Python · C/C++ · Java · TypeScript · Docker · GCP", font=font_mono_sm, fill=PALETTE["text_secondary"])

        # Canonical URL footer line
        draw.text((76, 514), "schryzon.github.io/Schryzon", font=font_mono_md, fill=PALETTE["accent"])

        # Right editorial colophon panel
        panel_box = [(822, 76), (1128, 554)]
        draw.rounded_rectangle(panel_box, radius=14, fill=PALETTE["panel"], outline=PALETTE["border"], width=2)

        # Avatar inside right panel
        avatar_size = 216
        avatar = self.fetch_avatar(avatar_size)
        avatar_x = 822 + (306 - avatar_size) // 2
        avatar_y = 112
        draw.rounded_rectangle(
            [(avatar_x - 3, avatar_y - 3), (avatar_x + avatar_size + 2, avatar_y + avatar_size + 2)],
            radius=20,
            outline=PALETTE["accent"],
            width=2,
        )
        img.alpha_composite(avatar, (avatar_x, avatar_y))

        # Right panel colophon typography
        jp_text = "\u30b7\u30e9\u30a3\u30be\u30f3"
        jp_w = draw.textlength(jp_text, font=font_jp_colophon)
        draw.text((822 + (306 - jp_w) / 2, 360), jp_text, font=font_jp_colophon, fill=PALETTE["accent"])

        draw.line([(864, 412), (1086, 412)], fill=PALETTE["border"], width=1)

        meta_1 = "Mataram, Indonesia"
        m1_w = draw.textlength(meta_1, font=font_mono_sm)
        draw.text((822 + (306 - m1_w) / 2, 434), meta_1, font=font_mono_sm, fill=PALETTE["text_primary"])

        meta_2 = "github.com/Schryzon"
        m2_w = draw.textlength(meta_2, font=font_mono_sm)
        draw.text((822 + (306 - m2_w) / 2, 472), meta_2, font=font_mono_sm, fill=PALETTE["text_secondary"])

        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        img.convert("RGB").save(self.output_path, format="PNG", optimize=True)
        size_kb = os.path.getsize(self.output_path) / 1024.0
        print(f"[GENERATED] {self.output_path} ({WIDTH}x{HEIGHT}, {size_kb:.1f} KB) | min WCAG contrast: {min_ratio:.2f}:1")
        return self.output_path


def main() -> None:
    generator = Og_Image_Generator(OUTPUT_PATH)
    generator.generate()


if __name__ == "__main__":
    main()
