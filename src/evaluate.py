from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.metrics import precision_recall_fscore_support

from .data_loader import FEATURES

METRICS = ("accuracy", "precision", "recall", "f1")


def evaluate(actual, predicted):
    precision, recall, f1, _ = precision_recall_fscore_support(
        actual, predicted, average="binary", zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(actual, predicted)),
        "precision": float(precision), "recall": float(recall), "f1": float(f1),
        "confusion_matrix": confusion_matrix(actual, predicted, labels=[0, 1]).tolist(),
        "classification_report": classification_report(
            actual, predicted, labels=[0, 1], target_names=["below_million", "million_seller"],
            output_dict=True, zero_division=0,
        ),
    }


def fit_evaluate(model, train, valid):
    model.fit(train[FEATURES], train.hit)
    return evaluate(valid.hit, model.predict(valid[FEATURES]))
