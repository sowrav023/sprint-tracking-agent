"""Adaptive Learner - Calibration and continuous improvement of models."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from src.logger import get_logger
from src.ai_intelligence.models import (
    AnalyticsSnapshot,
    Prediction,
)

logger = get_logger(__name__)


class AdaptiveLearner:
    """Learns from predictions and actual outcomes to improve accuracy."""

    def __init__(
        self,
        learning_rate: float = 0.1,
    ):
        """Initialize adaptive learner."""
        self.learning_rate = learning_rate
        self.model_weights = self._initialize_weights()
        self.calibration_history: List[Dict[str, Any]] = []
        self.prediction_accuracy: Dict[str, List[float]] = {}

    def learn_from_outcome(
        self,
        prediction: Prediction,
        actual_value: Any,
        sprint_metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Learn from a prediction vs actual outcome."""

        try:
            accuracy = self._calculate_accuracy(
                prediction.prediction_value,
                actual_value,
            )

            # Track accuracy by prediction type
            pred_type = prediction.prediction_type
            if pred_type not in self.prediction_accuracy:
                self.prediction_accuracy[pred_type] = []

            self.prediction_accuracy[pred_type].append(accuracy)

            # Keep only recent history (last 50)
            if (
                len(self.prediction_accuracy[pred_type]) > 50
            ):
                self.prediction_accuracy[pred_type].pop(0)

            # Record learning event
            self.calibration_history.append(
                {
                    "timestamp": datetime.utcnow(),
                    "prediction_type": pred_type,
                    "predicted_value": prediction.prediction_value,
                    "actual_value": actual_value,
                    "accuracy": accuracy,
                    "confidence": prediction.confidence,
                    "sprint_metadata": sprint_metadata or {},
                }
            )

            # Update weights based on accuracy
            self._update_weights(pred_type, accuracy)

            logger.info(
                f"Learned from {pred_type} prediction",
                accuracy=f"{accuracy:.2%}",
                confidence=f"{prediction.confidence:.2%}",
            )

        except Exception as e:
            logger.error(
                f"Error in learning from outcome: {str(e)}",
                exc_info=True,
            )

    def get_calibrated_prediction(
        self,
        prediction: Prediction,
    ) -> Prediction:
        """Apply calibration to a prediction."""

        pred_type = prediction.prediction_type

        # Get average accuracy for this prediction type
        if pred_type in self.prediction_accuracy:
            accuracies = self.prediction_accuracy[pred_type]
            if accuracies:
                avg_accuracy = sum(accuracies) / len(accuracies)

                # Adjust confidence based on accuracy
                calibrated_confidence = (
                    prediction.confidence * (0.5 + avg_accuracy * 0.5)
                )

                # Return adjusted prediction
                return Prediction(
                    prediction_type=prediction.prediction_type,
                    prediction_value=prediction.prediction_value,
                    confidence=min(
                        0.95,
                        max(0.3, calibrated_confidence),
                    ),
                    reasoning=(
                        prediction.reasoning
                        + f" (calibrated based on "
                        f"{len(accuracies)} historical predictions)"
                    ),
                    based_on_factors=prediction.based_on_factors,
                )

        return prediction

    def get_model_weights(self) -> Dict[str, float]:
        """Get current model weights."""
        return self.model_weights.copy()


    def get_accuracy_report(self) -> Dict[str, Any]:
        """Generate accuracy report for all prediction types."""

        report = {
            "generated_at": datetime.utcnow(),
            "prediction_types": {},
            "overall_accuracy": 0.0,
        }

        all_accuracies = []

        for pred_type, accuracies in self.prediction_accuracy.items():
            if not accuracies:
                continue

            avg_accuracy = sum(accuracies) / len(accuracies)
            all_accuracies.extend(accuracies)

            # Avoid division by zero when only one sample exists.
            if len(accuracies) == 1:
                trending = "unknown"
            else:
                previous_accuracies = accuracies[:-1]
                previous_average = (
                    sum(previous_accuracies) / len(previous_accuracies)
                )

                trending = (
                    "improving"
                    if accuracies[-1] > previous_average
                    else "degrading"
                    if accuracies[-1] < previous_average
                    else "stable"
                )

            report["prediction_types"][pred_type] = {
                "samples": len(accuracies),
                "average_accuracy": round(avg_accuracy, 3),
                "min_accuracy": round(min(accuracies), 3),
                "max_accuracy": round(max(accuracies), 3),
                "trending": trending,
            }

        if all_accuracies:
            report["overall_accuracy"] = round(
                sum(all_accuracies) / len(all_accuracies),
                3,
            )

        return report


    def _initialize_weights(self) -> Dict[str, float]:
        """Initialize model weights."""
        return {
            "completion_probability": 0.35,
            "spillover_issues": 0.25,
            "blocker_resolution_timeline": 0.20,
            "next_sprint_velocity": 0.15,
            "blocker_emergence": 0.05,
        }

    def _update_weights(
        self,
        pred_type: str,
        accuracy: float,
    ) -> None:
        """Update model weights based on accuracy."""

        if pred_type not in self.model_weights:
            return

        current_weight = self.model_weights[pred_type]

        # If accuracy is high, increase weight; if low, decrease
        if accuracy > 0.8:
            new_weight = min(0.5, current_weight * 1.05)
        elif accuracy < 0.4:
            new_weight = max(0.01, current_weight * 0.95)
        else:
            new_weight = current_weight

        self.model_weights[pred_type] = new_weight

        # Rebalance weights to sum to 1
        total = sum(self.model_weights.values())
        for key in self.model_weights:
            self.model_weights[key] = self.model_weights[key] / total

    def _calculate_accuracy(
        self,
        predicted: Any,
        actual: Any,
    ) -> float:
        """Calculate accuracy between prediction and actual."""

        try:
            # Handle numeric predictions
            if isinstance(predicted, (int, float)) and isinstance(
                actual,
                (int, float),
            ):
                if actual == 0:
                    return 1.0 if predicted == 0 else 0.0

                error = abs(predicted - actual) / abs(actual)
                accuracy = max(0, 1 - error)
                return accuracy

            # Handle dict predictions (e.g., scenarios)
            if isinstance(predicted, dict) and isinstance(actual, dict):
                matching_keys = 0
                total_keys = max(len(predicted), len(actual))

                if total_keys == 0:
                    return 1.0

                for key in predicted:
                    if key in actual:
                        predicted_val = predicted[key]
                        actual_val = actual[key]

                        if predicted_val == actual_val:
                            matching_keys += 1
                        elif isinstance(predicted_val, (int, float)) and isinstance(
                            actual_val,
                            (int, float),
                        ):
                            if actual_val != 0:
                                error = abs(predicted_val - actual_val) / abs(
                                    actual_val,
                                )
                                if error < 0.2:
                                    matching_keys += 0.5

                return matching_keys / total_keys

            # Handle string predictions
            if isinstance(predicted, str) and isinstance(actual, str):
                return 1.0 if predicted.lower() == actual.lower() else 0.0

            # Handle list predictions
            if isinstance(predicted, list) and isinstance(actual, list):
                matching = len(
                    set(predicted).intersection(set(actual)),
                )
                total = len(set(predicted).union(set(actual)))
                return matching / total if total > 0 else 1.0

            # Default: exact match
            return 1.0 if predicted == actual else 0.0

        except Exception as e:
            logger.warning(
                f"Error calculating accuracy: {str(e)}",
            )
            return 0.5  # Neutral accuracy on error

    def export_calibration_data(
        self,
    ) -> Dict[str, Any]:
        """Export calibration data for persistence."""

        return {
            "export_timestamp": datetime.utcnow(),
            "model_weights": self.model_weights,
            "prediction_accuracy": self.prediction_accuracy,
            "calibration_count": len(self.calibration_history),
            "accuracy_report": self.get_accuracy_report(),
        }

    def import_calibration_data(
        self,
        data: Dict[str, Any],
    ) -> None:
        """Import calibration data from storage."""

        try:
            if "model_weights" in data:
                self.model_weights = data["model_weights"]

            if "prediction_accuracy" in data:
                self.prediction_accuracy = data["prediction_accuracy"]

            logger.info(
                "Calibration data imported",
                weights_updated=(
                    "model_weights" in data
                ),
                accuracy_updated=(
                    "prediction_accuracy" in data
                ),
            )

        except Exception as e:
            logger.error(
                f"Error importing calibration data: {str(e)}",
                exc_info=True,
            )
