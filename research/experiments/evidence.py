"""Shared deterministic exports for retrospective experiments."""

import argparse
import hashlib
import json
import platform
import time
from pathlib import Path
from xml.sax.saxutils import escape

import duckdb
import numpy as np
import pandas as pd

DB = {"threads": 1, "memory_limit": "512MB"}


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def panels(title, subtitle, charts):
    """Horizontal bars with panel-specific scales and direct labels."""
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="440" '
        'viewBox="0 0 1100 440" role="img">',
        f'<title>{escape(title)}</title><rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial,sans-serif" font-size="15" fill="#19344d">',
        f'<text x="30" y="42" font-size="25" font-weight="bold">{escape(title)}</text>',
        f'<text x="30" y="74">{escape(subtitle)}</text>',
    ]
    for j, (heading, labels, values, fmt) in enumerate(charts):
        left = 30 + 540 * j
        svg.append(f'<text x="{left}" y="125" font-size="18">{escape(heading)}</text>')
        scale = 235 / max(max(abs(v) for v in values), 1e-12)
        for i, (label, value) in enumerate(zip(labels, values, strict=True)):
            y = 170 + i * 235 / len(labels)
            color = "#285979" if not i else "#007568"
            w = abs(value) * scale
            svg.append(f'<text x="{left}" y="{y+16}">{escape(label)}</text>')
            svg.append(
                f'<rect x="{left+160}" y="{y}" width="{w:.3f}" height="21" ' f'fill="{color}"/>'
            )
            svg.append(f'<text x="{left+170+w:.3f}" y="{y+16}">{value:{fmt}}</text>')
    return "\n".join(svg + ["</g></svg>"])


def cli(script, study):
    name = Path(script).stem
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("research/configs") / (name + ".json"))
    parser.add_argument("--output", type=Path, default=Path("reports") / name)
    args = parser.parse_args()
    start = time.perf_counter()
    cfg = json.loads(args.config.read_text())
    np.random.seed(cfg["seed"])
    tables, chart, inputs, extra = study(cfg)
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for key, frame in tables.items():
        path = out / (key + ".csv")
        frame.to_csv(path, index=False, float_format="%.12f")
        files.append(path)
    key, svg = chart
    path = out / (key + ".svg")
    path.write_text(svg)
    files.append(path)
    manifest = dict(
        config=cfg,
        code_sha256=digest(script),
        helper_sha256=digest(__file__),
        config_sha256=digest(args.config),
        duckdb_settings=DB,
        python=platform.python_version(),
        versions={m.__name__: m.__version__ for m in (duckdb, np, pd)},
        input_sha256={str(p): digest(p) for p in [*inputs, "poetry.lock"]},
        output_sha256={p.name: digest(p) for p in files},
        **extra,
    )
    (out / "input.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    print(f"Elapsed {time.perf_counter()-start:.3f}s")
