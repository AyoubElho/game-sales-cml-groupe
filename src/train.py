from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .data_loader import CATEGORICAL


def pipeline(estimator, *, baseline=False):
    encode = make_pipeline(
        SimpleImputer(strategy="constant", fill_value="(unknown)"),
        OneHotEncoder(handle_unknown="ignore", min_frequency=5),
    )
    transforms = [("categories", encode, ["Genre"] if baseline else CATEGORICAL)]
    if not baseline:
        transforms.append(("year", StandardScaler(), ["Year"]))
    return Pipeline([("features", ColumnTransformer(transforms)), ("model", estimator)])


def baseline_model():
    return pipeline(LogisticRegression(class_weight="balanced", random_state=42), baseline=True)
