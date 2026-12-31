from __future__ import annotations

import argparse
import configparser
import importlib.metadata
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from alto import convert_alto_xml


PROJECT_DIR = Path(__file__).resolve().parent


def recognize(image_path: Path, config_path: Path, device_name: str) -> dict[str, Any]:
    try:
        import cv2
        import torch
        from pero_ocr.core.layout import PageLayout
        from pero_ocr.document_ocr.page_parser import PageParser
    except ImportError as error:
        raise RuntimeError("PERO dependencies are missing; run `uv sync` in the project directory.") from error

    config = configparser.ConfigParser()
    if not config.read(config_path, encoding="utf-8"):
        raise ValueError(f"Could not read PERO config file: {config_path}")

    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Could not read input image: {image_path}")
    height, width = image.shape[:2]

    if device_name == "gpu" and not torch.cuda.is_available():
        raise RuntimeError("GPU was requested, but CUDA is unavailable in this PERO environment.")
    device = torch.device("cuda" if device_name == "gpu" else "cpu")
    page_parser = PageParser(config, config_path=str(config_path.parent), device=device)
    layout = PageLayout(id=image_path.stem, page_size=(height, width))
    layout = page_parser.process_page(image, layout)

    with tempfile.TemporaryDirectory(prefix="scantailor-pero-") as temporary_directory:
        alto_path = Path(temporary_directory) / "result.xml"
        layout.to_altoxml(str(alto_path))
        result = convert_alto_xml(alto_path.read_bytes(), width, height)

    result["pero_info"] = {"version": importlib.metadata.version("pero-ocr")}
    return result


def recognized_text(result: dict[str, Any]) -> str:
    return "\n".join(
        " ".join(word["value"] for word in line["words"])
        for block in result["pages"][0]["blocks"]
        for line in block["lines"]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run local PERO OCR on one image.")
    parser.add_argument("input", type=Path, help="Image file to recognize")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="PERO engine config.ini (default: PERO_CONFIG or config.ini in this project)",
    )
    parser.add_argument("--output", type=Path, help="Write normalized page/block/line/word JSON")
    parser.add_argument("--device", choices=("cpu", "gpu"), default="cpu")
    args = parser.parse_args()

    image_path = args.input.expanduser().resolve()
    config_value = args.config or Path(os.environ.get("PERO_CONFIG") or PROJECT_DIR / "config.ini")
    config_path = config_value.expanduser().resolve()
    output_path = args.output.expanduser().resolve() if args.output else None

    if not image_path.is_file():
        parser.error(f"Input image does not exist: {image_path}")
    if not config_path.is_file():
        parser.error(f"PERO config does not exist: {config_path}")
    if output_path in (image_path, config_path):
        parser.error("Output must not overwrite the input image or PERO config.")

    try:
        result = recognize(image_path, config_path, args.device)
        if output_path:
            output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        text = recognized_text(result)
        if text:
            print(text)
        if output_path:
            print(f"\nJSON: {output_path}")
    except (OSError, ValueError, RuntimeError, configparser.Error) as error:
        print(f"pero-ocr: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
