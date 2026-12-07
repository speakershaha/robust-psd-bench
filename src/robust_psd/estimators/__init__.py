"""Registered blind and oracle PSD estimators."""

from .base import BlindEstimator, OracleEstimator
from .baselines import (
    BlindMadSchwockWelchEstimator,
    MedianMeanWelchEstimator,
    SchwockOracleWelchEstimator,
    quantile_bias_factor,
)
from .welch import MeanWelchEstimator, MedianWelchEstimator

ESTIMATOR_REGISTRY = {
    "mean": MeanWelchEstimator,
    "median": MedianWelchEstimator,
    "median_mean": MedianMeanWelchEstimator,
    "schwock_oracle": SchwockOracleWelchEstimator,
    "blind_mad": BlindMadSchwockWelchEstimator,
}

__all__ = [
    "ESTIMATOR_REGISTRY",
    "BlindEstimator",
    "BlindMadSchwockWelchEstimator",
    "MeanWelchEstimator",
    "MedianMeanWelchEstimator",
    "MedianWelchEstimator",
    "OracleEstimator",
    "SchwockOracleWelchEstimator",
    "quantile_bias_factor",
]
