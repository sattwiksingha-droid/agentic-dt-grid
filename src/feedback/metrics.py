"""Forecast error metrics."""

import numpy as np


def calculate_metrics(predicted: list[float], actual: list[float]) -> dict[str, float]:
    """Calculate MAE, MAPE, RMSE, and mean bias correction."""

    predicted_array = np.asarray(predicted, dtype=float)
    actual_array = np.asarray(actual, dtype=float)
    if predicted_array.size != actual_array.size or predicted_array.size == 0:
        raise ValueError("predicted and actual arrays must have equal nonzero length")
    errors = actual_array - predicted_array
    denominator = np.where(np.abs(actual_array) > 1e-9, np.abs(actual_array), 1.0)
    return {
        "mae": float(np.mean(np.abs(errors))),
        "mape": float(np.mean(np.abs(errors) / denominator) * 100.0),
        "rmse": float(np.sqrt(np.mean(errors**2))),
        "bias_correction_mw": float(np.clip(np.mean(errors), -50.0, 50.0)),
    }
