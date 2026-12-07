"""Analytical one-sided densities for stationary Gaussian backgrounds."""

import numpy as np
from scipy.signal import lfilter


def _one_sided(freqs, fs, two_sided):
    endpoints = (freqs == 0) | (freqs == fs / 2)
    return two_sided * np.where(endpoints, 1, 2)


def _coeffs(radius, frequency):
    if not 0 <= radius < 1 or not 0 <= frequency <= 0.5:
        raise ValueError("Expected stable poles below Nyquist")
    return np.array([1, -2 * radius * np.cos(2 * np.pi * frequency), radius**2])


def ar2_analytical_psd(
    freqs, fs, pole_radius=0.9, pole_freq_norm=0.2, innovation_std=1.0
):
    freqs = np.asarray(freqs)
    z = np.exp(-2j * np.pi * freqs / fs)
    denominator = np.polynomial.polynomial.polyval(
        z, _coeffs(pole_radius, pole_freq_norm)
    )
    return _one_sided(freqs, fs, innovation_std**2 / (fs * abs(denominator) ** 2))


def generate_ar2_background(
    n, fs, rng, pole_radius=0.9, pole_freq_norm=0.2, innovation_std=1.0, burnin=2048
):
    coeffs = _coeffs(pole_radius, pole_freq_norm)
    signal = lfilter([1], coeffs, rng.normal(scale=innovation_std, size=n + burnin))
    return signal[burnin:], coeffs


def pink_analytical_psd(
    freqs, fs, alpha=1.0, f_ref=64.0, f_floor=8.0, base_psd=2 / 1024
):
    freqs = np.asarray(freqs)
    density = base_psd * (np.maximum(freqs, f_floor) / f_ref) ** (-alpha)
    return _one_sided(freqs, fs, density / 2)


def generate_pink_background(
    n,
    fs,
    rng,
    alpha=1.0,
    f_ref=64.0,
    f_floor=8.0,
    base_psd=2 / 1024,
    oversample_factor=4,
):
    size = n * oversample_factor
    if size < n:
        raise ValueError("Synthesis length must cover the crop")
    freqs = np.fft.rfftfreq(size, 1 / fs)
    density = pink_analytical_psd(freqs, fs, alpha, f_ref, f_floor, base_psd)
    coeffs = (rng.normal(size=len(freqs)) + 1j * rng.normal(size=len(freqs))) * np.sqrt(
        size * fs * density / 4
    )
    endpoints = [0, -1] if size % 2 == 0 else [0]
    coeffs[endpoints] = rng.normal(size=len(endpoints)) * np.sqrt(
        size * fs * density[endpoints]
    )
    start = (size - n) // 2
    return np.fft.irfft(coeffs, n=size)[start : start + n]
