"""Architecture table (fixed before freeze; see reports/preregistration.md).
Widths divisible by 16; FFN widths adjusted (spec 5) to land within 2M +/- 5%."""

MODEL_CFGS = {
    "U":        {"family": "untied", "d": 192, "n_heads": 6, "ffn": 896, "n_core": 2},
    "I":        {"family": "gate1",  "d": 192, "n_heads": 6, "ffn": 880, "core_blocks": 2},
    "II":       {"family": "gate2",  "d": 192, "n_heads": 6, "ffn": 848, "n_stages": 2},
    "III":      {"family": "gate3",  "d": 176, "n_heads": 4, "ffn": 672},
    "III-Mean": {"family": "gate3",  "d": 176, "n_heads": 4, "ffn": 720, "mean_merge": True},
    "T":        {"family": "untied", "d": 384, "n_heads": 12, "ffn": 1536, "n_core": 16},
}
