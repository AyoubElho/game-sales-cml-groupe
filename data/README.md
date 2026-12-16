# Video Games Sales

Gregory Smith compiled this snapshot from VGChartz. Git tracks `vgsales.csv.dvc` and the Google Drive remote in `.dvc/config`. DVC stores the CSV separately. The `dataset.json` manifest records the public source, filename and expected SHA-256. Git ignores the verified CSV. Earlier commits in the original repository still contain it. The Zenodo record lists CC BY 4.0 and MD5 `67fa6f5efdc100db4586aa80556e8620`. [Dataset and download](https://zenodo.org/records/5898311) · [License](https://creativecommons.org/licenses/by/4.0/)

## Retrieve or update the snapshot

From the project root, set up DVC as described in the [README](../README.md#restore-the-dataset-from-google-drive), then run `dvc pull data/vgsales.csv.dvc`. The `drive` remote is the default. Collaborators need access to the Drive folder and authorize DVC using their own accounts. Keep OAuth credentials out of Git and Docker.

In GitHub Actions, the Docker build retrieves the same snapshot from the public mirror using `python -m src.fetch_data`. Both paths supply the CSV checked against the same SHA-256 before training.

To track a new snapshot, update `dataset.json` with its pinned public source and SHA-256. Replace the local CSV, then run `dvc add data/vgsales.csv` and `dvc push data/vgsales.csv.dvc` from an account with write access to the Drive folder. Update the data assertions and regenerate `baseline/baseline_metrics.json` with `python -m src.baseline`. Commit the pointer, manifest and related test or reference changes together.

Each row describes a game on one platform. The 11 columns are rank, title, platform, release year, genre, publisher, four regional sales totals and global sales. Sales are recorded in millions. The source describes a 100,000-copy inclusion floor, but the CSV contains values down to 0.01 million. Results apply to releases captured in this catalogue.

## Prediction contract

At release, classify whether the snapshot will record at least 1.00 million units globally for that title on that platform. Global sales supply the label. Platform, year, genre and publisher supply the four inputs. Rank and regional sales reveal the outcome. Titles are excluded to avoid memorizing ports. Review scores are unavailable in this dataset.

The 16,598 rows include 271 missing years and 58 missing publishers. Drop undated releases because they cannot be assigned to a chronological fold. Fit categorical imputation and one-hot encoding on each training fold. Exclude releases after 2014 to reduce the influence of short sales histories near collection. Remove both records for ambiguous title/platform/year keys after filtering, since the snapshot gives no reliable way to choose one.

Select models by mean positive-class F1 on three expanding windows. Validate in 2006–07, 2008–09 and 2010–11, each time training on earlier years. Refit the winner through 2011 and evaluate once on 2012–14. Equal fold weights give each period the same influence. The catalogue contains cumulative sales with no observation timestamps or fixed follow-up horizon. These splits measure generalization across release cohorts. They cannot reconstruct the exact sales labels available to a forecaster in each historical year.
