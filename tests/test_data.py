import tempfile
import unittest
import hashlib
import json
import io
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from src.data_loader import FEATURES, VALIDATION_WINDOWS, load_data, partition
from src.train import pipeline
from src import fetch_data


class DataTests(unittest.TestCase):
    def test_download_verifies_hash_and_preserves_existing_file_on_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "dataset.json"
            data = b"verified data"
            manifest.write_text(json.dumps({"filename": "source.csv", "url": "https://example.test",
                                             "sha256": hashlib.sha256(data).hexdigest()}))
            with patch.object(fetch_data, "MANIFEST", manifest), \
                    patch.object(fetch_data, "urlopen", return_value=io.BytesIO(data)):
                fetch_data.fetch()
            self.assertEqual((root / "source.csv").read_bytes(), data)
            self.assertEqual((root / "source.csv").stat().st_mode & 0o777, 0o644)
            (root / "source.csv").write_bytes(b"existing local data")
            with patch.object(fetch_data, "MANIFEST", manifest), \
                    patch.object(fetch_data, "urlopen", return_value=io.BytesIO(b"wrong")):
                with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                    fetch_data.fetch()
            self.assertEqual((root / "source.csv").read_bytes(), b"existing local data")

    def test_verified_local_snapshot_does_not_need_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = b"verified data"
            (root / "source.csv").write_bytes(data)
            manifest = root / "dataset.json"
            manifest.write_text(json.dumps({
                "filename": "source.csv",
                "url": "https://example.test",
                "sha256": hashlib.sha256(data).hexdigest(),
            }))
            with patch.object(fetch_data, "MANIFEST", manifest), \
                    patch.object(fetch_data, "urlopen") as request:
                fetch_data.fetch()
                request.assert_not_called()

    def test_snapshot_and_time_boundaries(self):
        frame, audit = load_data()
        self.assertEqual(audit["raw_rows"], 16598)
        self.assertEqual(len(frame), 15363)
        self.assertEqual(list(frame.columns), [*FEATURES, "hit"])
        for start, end in [*VALIDATION_WINDOWS, (2012, 2014)]:
            train, test = partition(frame, start, end)
            self.assertLess(train.Year.max(), test.Year.min())
            self.assertTrue(test.Year.between(start, end).all())
        self.assertEqual(len(test), 1783)

    def test_label_boundary_ambiguous_keys_missing_year_and_publisher(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "sample.csv")
            path.write_text("Name,Platform,Genre,Publisher,Year,Global_Sales\n"
                            "a,PC,RPG,A,2005,0.99\nb,PC,RPG,,2006,1\n"
                            "c,PC,RPG,A,,2\nd,PC,RPG,A,2015,2\n"
                            "e,PC,RPG,A,2008,0.2\ne,PC,RPG,A,2008,1.1\n")
            frame, audit = load_data(path, expected_hash=None)
            self.assertEqual(frame.hit.tolist(), [0, 1])
            self.assertTrue(pd.isna(frame.Publisher.iloc[1]))
            self.assertEqual(audit["ambiguous_release_rows"], 2)

    def test_invalid_input_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "invalid.csv")
            with self.assertRaisesRegex(FileNotFoundError, "python -m src.fetch_data"):
                load_data(path)
            path.write_text("Genre\nRPG\n")
            with self.assertRaisesRegex(ValueError, "checksum"):
                load_data(path)
            with self.assertRaisesRegex(ValueError, "Missing columns"):
                load_data(path, expected_hash=None)
            for value in ("-1", "", "inf", "bad"):
                path.write_text("Name,Platform,Genre,Publisher,Year,Global_Sales\n"
                                f"x,PC,RPG,A,2005,{value}\n")
                with self.subTest(value=value), self.assertRaises(ValueError):
                    load_data(path, expected_hash=None)

    def test_preprocessor_handles_unseen_and_missing_values(self):
        train = pd.DataFrame({"Genre": ["RPG"] * 12, "Platform": ["PC"] * 12,
                              "Publisher": ["A", np.nan] * 6, "Year": [2000, 2001] * 6})
        model = pipeline(LogisticRegression()).fit(train, [0, 1] * 6)
        future = train.iloc[:2].copy()
        future["Platform"] = "new-console"
        future["Year"] = 2014
        self.assertEqual(len(model.predict(future)), 2)
        features = model.named_steps["features"]
        self.assertFalse(any("new-console" in x for x in features.get_feature_names_out()))
        self.assertEqual(features.named_transformers_["year"].mean_[0], 2000.5)
