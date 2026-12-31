# Local PERO OCR

Standalone local command-line adapter for [PERO OCR](https://github.com/DCGM/pero-ocr).
It is intended to be launched as an external program; it does not add PERO or
its Python dependencies to ScanTailor's C++ build.

The adapter runs PERO's `PageParser` on one image, exports ALTO XML, then
converts the page, block, line, and word boxes to normalized JSON coordinates.
Word confidence is included only when PERO provides it; the adapter does not
invent confidence values.

## Requirements

- Python 3.12, selected by `.python-version`
- [uv](https://docs.astral.sh/uv/)
- A PERO OCR engine configuration and its model files

The project pins PyTorch 2.6.0 and torchvision 0.21.0 from the CUDA 11.8
index, matching the known-compatible setup used by the local docTR project.
This build includes kernels for Pascal GPUs such as the GTX 1060 (compute
capability 6.1); newer CUDA 13 PyTorch builds may not.

The PERO and docTR projects keep separate `.venv` environments. PERO requires
`numpy<2.5`, while the local docTR environment uses NumPy 2.5.5, so those
environments cannot safely share all installed packages. `uv` can still reuse
compatible package downloads from its shared cache.

PERO's tested engine configurations and model weights are distributed
separately from this project. Configure a local engine using PERO's
[documentation](https://github.com/DCGM/pero-ocr#available-models). Model
weights and their licenses are not bundled here.

## Install

From this directory, create the isolated Python environment:

```bash
uv sync
```

The launcher uses only this project's `.venv`; it does not install or update
dependencies automatically.

## Usage

Pass the image and the PERO engine configuration:

```bash
./pero.sh /path/to/page.png \
  --config /path/to/engine/config.ini \
  --device cpu \
  --output /tmp/pero-result.json
```

`--config` can be omitted when `PERO_CONFIG` points to the engine's `config.ini`
or when `config.ini` is placed in this project directory. Relative input,
output, and explicitly supplied config paths are resolved from the current
working directory.

The optional JSON output has the same broad page/block/line/word structure used
by ScanTailor's document OCR adapter:

- `pages[0].dimensions` is `[height, width]` in pixels.
- Each `geometry` is `[[left, top], [right, bottom]]`, normalized to `[0, 1]`.
- Words contain `value` and `geometry`; `confidence` is present only when the
  ALTO output contains a valid word confidence.
- `pero_info.version` identifies the installed PERO package.

The program also prints recognized words to stdout. Failures are reported on
stderr with a non-zero exit status.

## Test with the official model

The upstream README links the
[Czech printed-newspaper model bundle](https://nextcloud.fit.vutbr.cz/s/NtAbHTNkZFpapdJ).
After extracting it under `models/`, use its `config_cpu.ini` for a CPU smoke
test:

```bash
./pero.sh /path/to/page.tif \
  --config models/pero_eu_cz_print_newspapers_2022-09-26/config_cpu.ini \
  --device cpu \
  --output /tmp/pero-result.json
```

This confirms the OCR pipeline and output conversion, not the model's accuracy
on a document collection.

## ScanTailor integration notes

Configure `pero.sh` as an external OCR executable and pass the input image,
`--config`, and `--output` arguments. The C++ side will need a PERO-specific
result parser: PERO's optional word confidence should remain optional, and the
result must be stored under the `pero` model name rather than `doctr`.

This first version starts one Python process per image and loads the engine
for that request. It is suitable for validating the interface; for large batch
runs, a persistent worker should be considered so PERO's models are not
reloaded for every page.

## Tests

The ALTO-to-JSON conversion tests do not require PERO, model weights, or a GPU:

```bash
uv run python -m unittest -v
```

## License

The adapter project is GPL-3.0-only. PERO OCR is BSD-3-Clause; its license and
the licenses for separately downloaded models remain independent.
