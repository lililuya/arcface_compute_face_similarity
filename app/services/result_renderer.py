from __future__ import annotations

from io import BytesIO
from math import ceil

from PIL import Image, ImageDraw, ImageFont, ImageOps

from app.utils.scoring import cosine_to_percentage


class ComparisonResultRenderer:
    panel_width = 420
    panel_height = 300
    header_height = 120
    panel_spacing = 20
    outer_padding = 24
    image_box = (20, 52, 400, 232)

    def __init__(self) -> None:
        self.font = ImageFont.load_default()

    def render(self, probe_face, reference_faces, mean_similarity: float) -> bytes:
        panels = [
            self._render_panel(
                image_rgb=probe_face.image_rgb,
                bbox=probe_face.bbox,
                title=f"Generated: {probe_face.filename}",
                lines=[
                    f"det={probe_face.detection_score:.4f}",
                    "role=probe",
                ],
                accent=(52, 140, 77),
            )
        ]
        for ref in reference_faces:
            panels.append(
                self._render_panel(
                    image_rgb=ref.image_rgb,
                    bbox=ref.bbox,
                    title=f"Reference: {ref.filename}",
                    lines=[
                        f"sim={ref.cosine_similarity:.4f}",
                        f"pct={cosine_to_percentage(ref.cosine_similarity):.2f}%",
                    ],
                    accent=(30, 93, 183),
                )
            )

        columns = 2 if len(panels) <= 4 else 3
        rows = ceil(len(panels) / columns)
        width = self.outer_padding * 2 + columns * self.panel_width + (columns - 1) * self.panel_spacing
        height = (
            self.outer_padding * 2
            + self.header_height
            + rows * self.panel_height
            + (rows - 1) * self.panel_spacing
        )
        canvas = Image.new("RGB", (width, height), (241, 244, 247))
        draw = ImageDraw.Draw(canvas)

        draw.text(
            (self.outer_padding, self.outer_padding),
            "ArcFace Similarity Report",
            fill=(24, 33, 46),
            font=self.font,
        )
        draw.text(
            (self.outer_padding, self.outer_padding + 22),
            f"Mean cosine similarity: {mean_similarity:.4f}",
            fill=(51, 65, 85),
            font=self.font,
        )
        draw.text(
            (self.outer_padding, self.outer_padding + 42),
            f"Mean similarity score: {cosine_to_percentage(mean_similarity):.2f}%",
            fill=(51, 65, 85),
            font=self.font,
        )
        draw.text(
            (self.outer_padding, self.outer_padding + 62),
            f"Compared references: {len(reference_faces)}",
            fill=(51, 65, 85),
            font=self.font,
        )

        base_y = self.outer_padding + self.header_height
        for index, panel in enumerate(panels):
            row = index // columns
            col = index % columns
            x = self.outer_padding + col * (self.panel_width + self.panel_spacing)
            y = base_y + row * (self.panel_height + self.panel_spacing)
            canvas.paste(panel, (x, y))

        buffer = BytesIO()
        canvas.save(buffer, format="PNG")
        return buffer.getvalue()

    def _render_panel(self, image_rgb, bbox, title: str, lines: list[str], accent: tuple[int, int, int]) -> Image.Image:
        panel = Image.new("RGB", (self.panel_width, self.panel_height), (255, 255, 255))
        draw = ImageDraw.Draw(panel)
        draw.rounded_rectangle(
            (0, 0, self.panel_width - 1, self.panel_height - 1),
            radius=18,
            outline=(216, 222, 228),
            width=2,
            fill=(255, 255, 255),
        )
        draw.text((20, 18), title, fill=(15, 23, 42), font=self.font)

        image = Image.fromarray(image_rgb)
        content_width = self.image_box[2] - self.image_box[0]
        content_height = self.image_box[3] - self.image_box[1]
        preview = ImageOps.contain(image, (content_width, content_height))

        offset_x = self.image_box[0] + (content_width - preview.width) // 2
        offset_y = self.image_box[1] + (content_height - preview.height) // 2
        panel.paste(preview, (offset_x, offset_y))

        scale = min(content_width / image.width, content_height / image.height)
        draw.rectangle(
            (
                offset_x + bbox[0] * scale,
                offset_y + bbox[1] * scale,
                offset_x + bbox[2] * scale,
                offset_y + bbox[3] * scale,
            ),
            outline=accent,
            width=4,
        )

        for index, line in enumerate(lines):
            draw.text(
                (20, 248 + index * 16),
                line,
                fill=(71, 85, 105),
                font=self.font,
            )
        return panel

