"""Interfaces for estimators with and without access to ground truth."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass
class PSDEstimate:
    freqs: np.ndarray
    psd: np.ndarray
    method: str
    metadata: dict


class BlindEstimator(ABC):
    @abstractmethod
    def estimate(
        self, trace: np.ndarray, fs: float, *,
        nperseg: int = 256, noverlap: int = 128, window: str = "hann",
    ) -> PSDEstimate:
        """Estimate the PSD using the observed trace."""


class OracleEstimator(ABC):
    @abstractmethod
    def estimate_oracle(
        self, trace: np.ndarray, fs: float, oracle: dict, *,
        nperseg: int = 256, noverlap: int = 128, window: str = "hann",
    ) -> PSDEstimate:
        """Estimate the PSD using the observed trace and oracle information."""
