"""Paired white-noise traces for the registered Round-1 pilot."""

from collections.abc import Iterable, Iterator

import numpy as np


def seed_range(split_cfg: dict) -> range:
    return range(split_cfg["start"], split_cfg["start"] + split_cfg["count"])


def check_pilot_config(cfg: dict) -> None:
    lengths = cfg["known_lengths"] + cfg["unseen_lengths"]
    if len(set(lengths)) != len(lengths):
        raise ValueError("Burst lengths must be distinct")
    if cfg["active_samples"] <= 0 or cfg["n"] <= 0:
        raise ValueError("Record and active sample counts must be positive")
    if any(length <= 0 or cfg["active_samples"] % length for length in lengths):
        raise ValueError("Burst lengths must be positive divisors of active_samples")
    if cfg["n"] % cfg["active_samples"]:
        raise ValueError("active_samples must divide the record length")
    splits = [seed_range(cfg[split]) for split in ("train", "validation", "test")]
    if any(not seeds or seeds.start < 0 for seeds in splits):
        raise ValueError("Each split must have a nonempty range of nonnegative seeds")
    all_seeds = [seed for seeds in splits for seed in seeds]
    if len(all_seeds) != len(set(all_seeds)):
        raise ValueError("Split seed collision")
    if not 0 < cfg["hop"] <= cfg["window"] <= cfg["n"]:
        raise ValueError("Expected 0 < hop <= window <= n")


def matched_injection(
    cfg: dict, payload: np.ndarray, length: int, rng: np.random.Generator,
) -> np.ndarray:
    active = cfg["active_samples"]
    n = cfg["n"]
    count = active // length
    width = n // count
    starts = np.arange(count) * width + rng.integers(width - length + 1, size=count)
    positions = (starts[:, None] + np.arange(length)).ravel()
    injection = np.zeros(n)
    injection[positions] = payload
    assert len(np.unique(positions)) == active
    assert np.isclose(injection @ injection, active * cfg["interference_rms"]**2)
    return injection


def generate_white_paired_record(
    cfg: dict, seed: int, lengths: Iterable[int],
) -> Iterator[tuple[int, np.ndarray, np.ndarray]]:
    """Yield (burst length, observed trace, injection), starting with clean noise."""
    rng = np.random.Generator(np.random.PCG64(seed))
    noise = rng.normal(size=cfg["n"])
    payload = rng.normal(size=cfg["active_samples"])
    payload *= cfg["interference_rms"] / np.sqrt(np.mean(payload**2))

    yield 0, noise + np.zeros_like(noise), np.zeros_like(noise)
    for length in lengths:
        layout_rng = np.random.default_rng([seed, length, 987])
        injection = matched_injection(cfg, payload, length, layout_rng)
        yield length, noise + injection, injection
