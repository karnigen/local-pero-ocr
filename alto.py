from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from typing import Any


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _normalized_box(element: ET.Element, image_width: int, image_height: int) -> list[list[float]] | None:
    try:
        left = float(element.attrib["HPOS"])
        top = float(element.attrib["VPOS"])
        width = float(element.attrib["WIDTH"])
        height = float(element.attrib["HEIGHT"])
    except (KeyError, ValueError) as error:
        raise ValueError(f"ALTO {_local_name(element.tag)} has invalid box coordinates.") from error

    if not all(math.isfinite(value) for value in (left, top, width, height)) or width <= 0 or height <= 0:
        raise ValueError(f"ALTO {_local_name(element.tag)} has invalid box coordinates.")

    right = left + width
    bottom = top + height
    left = min(max(left, 0.0), float(image_width))
    right = min(max(right, 0.0), float(image_width))
    top = min(max(top, 0.0), float(image_height))
    bottom = min(max(bottom, 0.0), float(image_height))
    if right <= left or bottom <= top:
        return None

    return [
        [left / image_width, top / image_height],
        [right / image_width, bottom / image_height],
    ]


def _union_box(boxes: list[list[list[float]]]) -> list[list[float]]:
    left = min(box[0][0] for box in boxes)
    top = min(box[0][1] for box in boxes)
    right = max(box[1][0] for box in boxes)
    bottom = max(box[1][1] for box in boxes)
    return [[left, top], [right, bottom]]


def _confidence(element: ET.Element) -> float | None:
    value = element.attrib.get("WC")
    if value is None:
        return None

    try:
        confidence = float(value)
    except ValueError as error:
        raise ValueError("ALTO word has an invalid confidence.") from error
    if not math.isfinite(confidence) or not 0 <= confidence <= 1:
        raise ValueError("ALTO word confidence must be between 0 and 1.")
    return confidence


def convert_alto_xml(alto_xml: bytes, image_width: int, image_height: int) -> dict[str, Any]:
    if image_width <= 0 or image_height <= 0:
        raise ValueError("Input image dimensions must be positive.")
    try:
        root = ET.fromstring(alto_xml)
    except ET.ParseError as error:
        raise ValueError(f"PERO returned invalid ALTO XML: {error}") from error

    page = next((element for element in root.iter() if _local_name(element.tag) == "Page"), None)
    if page is None:
        raise ValueError("PERO ALTO output contains no Page element.")
    try:
        alto_width = int(page.attrib["WIDTH"])
        alto_height = int(page.attrib["HEIGHT"])
    except (KeyError, ValueError) as error:
        raise ValueError("PERO ALTO Page has invalid dimensions.") from error
    if (alto_width, alto_height) != (image_width, image_height):
        raise ValueError(
            f"PERO ALTO dimensions {alto_width}x{alto_height} do not match "
            f"the input image {image_width}x{image_height}."
        )

    blocks: list[dict[str, Any]] = []
    for block_element in (element for element in page.iter() if _local_name(element.tag) == "TextBlock"):
        lines: list[dict[str, Any]] = []
        for line_element in (element for element in block_element.iter() if _local_name(element.tag) == "TextLine"):
            words: list[dict[str, Any]] = []
            for word_element in line_element:
                if _local_name(word_element.tag) != "String":
                    continue
                text = word_element.attrib.get("CONTENT", "").strip()
                if not text:
                    continue
                geometry = _normalized_box(word_element, image_width, image_height)
                if geometry is None:
                    continue
                word: dict[str, Any] = {"value": text, "geometry": geometry}
                confidence = _confidence(word_element)
                if confidence is not None:
                    word["confidence"] = confidence
                words.append(word)

            if not words:
                continue
            geometry = _normalized_box(line_element, image_width, image_height)
            lines.append({"geometry": geometry or _union_box([word["geometry"] for word in words]), "words": words})

        if not lines:
            continue
        geometry = _normalized_box(block_element, image_width, image_height)
        blocks.append(
            {"geometry": geometry or _union_box([line["geometry"] for line in lines]), "lines": lines}
        )

    return {
        "pages": [{"dimensions": [image_height, image_width], "blocks": blocks}],
    }
