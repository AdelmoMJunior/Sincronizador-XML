# -*- coding: utf-8 -*-
"""Generate the application icon for Sincronizador XML."""

from PIL import Image, ImageDraw, ImageFont
import os


def create_icon():
    """Create a modern icon for the application."""
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background - rounded square (approximation)
    # Main gradient-like background (dark blue)
    draw.rounded_rectangle(
        [8, 8, size - 8, size - 8],
        radius=40,
        fill=(26, 82, 118, 255),
    )

    # Inner glow effect
    draw.rounded_rectangle(
        [16, 16, size - 16, size - 16],
        radius=35,
        fill=(30, 96, 138, 255),
    )

    # Document icon (white)
    doc_left, doc_top = 60, 40
    doc_right, doc_bottom = 196, 216
    fold_size = 35

    # Document body
    doc_points = [
        (doc_left, doc_top),
        (doc_right - fold_size, doc_top),
        (doc_right, doc_top + fold_size),
        (doc_right, doc_bottom),
        (doc_left, doc_bottom),
    ]
    draw.polygon(doc_points, fill=(240, 245, 250, 240))

    # Fold triangle
    fold_points = [
        (doc_right - fold_size, doc_top),
        (doc_right, doc_top + fold_size),
        (doc_right - fold_size, doc_top + fold_size),
    ]
    draw.polygon(fold_points, fill=(200, 215, 230, 220))

    # XML text lines
    line_color = (26, 82, 118, 180)
    line_y_start = 100
    line_gap = 22
    for i in range(5):
        y = line_y_start + i * line_gap
        width = 100 if i % 2 == 0 else 80
        x_start = 82
        draw.rounded_rectangle(
            [x_start, y, x_start + width, y + 10],
            radius=3,
            fill=line_color,
        )

    # Accent: small arrow/sync icon in the corner
    # Green checkmark circle
    circle_cx, circle_cy = 180, 186
    circle_r = 28
    draw.ellipse(
        [circle_cx - circle_r, circle_cy - circle_r,
         circle_cx + circle_r, circle_cy + circle_r],
        fill=(166, 227, 161, 255),
    )

    # Sync arrows (simplified)
    arrow_color = (26, 82, 118, 255)
    draw.arc(
        [circle_cx - 14, circle_cy - 14, circle_cx + 14, circle_cy + 14],
        start=180, end=360,
        fill=arrow_color, width=4,
    )
    draw.arc(
        [circle_cx - 14, circle_cy - 14, circle_cx + 14, circle_cy + 14],
        start=0, end=180,
        fill=arrow_color, width=4,
    )

    # Save as ICO
    script_dir = os.path.dirname(os.path.abspath(__file__))
    ico_path = os.path.join(script_dir, "icon.ico")

    # Save multiple sizes for ICO
    img_16 = img.resize((16, 16), Image.LANCZOS)
    img_32 = img.resize((32, 32), Image.LANCZOS)
    img_48 = img.resize((48, 48), Image.LANCZOS)
    img_64 = img.resize((64, 64), Image.LANCZOS)
    img_128 = img.resize((128, 128), Image.LANCZOS)

    img.save(
        ico_path,
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print("Icon saved to:", ico_path)


if __name__ == "__main__":
    create_icon()
