# CI/CD for video game sales experiments

This repository imports the project snapshot from [game-sales-cml](https://github.com/AyoubElho/game-sales-cml) at commit `9ba98b7`. The import commits organize existing files into reviewable groups; they do not reconstruct the original development history. The PR demonstration links below refer to the original repository.

A pull request that changes the experiment matrix trains CPU-only scikit-learn models in Docker. GitHub Actions runs the tests, selects a model on historical release cohorts and saves the results. CML updates a single PR comment with the comparison, held-out metrics and four charts.

## What counts as a successful game?

Predict whether a game on a particular platform reaches **one million recorded worldwide unit sales**, using information available at release. Platform, genre, publisher and year enter the model. Global sales define the binary target. The frozen catalogue contains 16,598 releases and 15,363 pass the release-year and duplicate checks. See the column audit, source attribution, sample limitations and cleaning rules in the [dataset notes](data/README.md).

## Reproduce with one command

Install Git, Docker with a running daemon, and Make. Internet access is
required to build the image. From a clean clone, run:

```bash
make reproduce
```

This builds the image and verifies the dataset through the existing build
step, runs the tests, and executes the experiment without network access.
A failure stops the sequence. Results and the execution log are saved in
`reports/`. Use `make build`, `make test`, or `make experiment` to run
individual stages after building.

## Run locally

Use Python 3.11 on Linux for the reference environment. DVC tracks the dataset in `data/vgsales.csv.dvc`. The Google Drive remote is configured in `.dvc/config`. The `data/dataset.json` manifest records the Zenodo snapshot's SHA-256 digest and public mirror.

### Restore the dataset from Google Drive

From the project root, install DVC in a separate environment and restore the dataset:

~~~bash
python3.11 -m venv .venv-dvc
.venv-dvc/bin/python -m pip install -r requirements-dvc.txt
.venv-dvc/bin/dvc pull data/vgsales.csv.dvc
~~~

For a custom desktop OAuth client, configure the two values locally before
pulling. Replace the placeholders with your own credentials from the same
client. Never commit the JSON or `.dvc/config.local`.

```bash
dvc remote list
dvc remote modify --local drive gdrive_client_id "CLIENT_ID"
dvc remote modify --local drive gdrive_client_secret "CLIENT_SECRET"
dvc pull -r drive
```

The first pull may prompt for Google authorization. Use an account with access to the [DVC storage folder](https://drive.google.com/drive/folders/1bXlpUGR5PPVS7xIyWk149wBZIiW-jbgL). Git ignores the restored CSV. To retrieve the same snapshot from the public mirror, run `python -m src.fetch_data`.

### Run the experiments

After restoring the dataset, install the experiment dependencies and run the tests and experiments:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m src.experiments
```

Open `reports/report.md` in a Markdown viewer. It references PNGs in the same directory. The JSON contains every fold’s metrics, class-level reports and confusion matrices. The CSV has the validation scores and absolute and relative differences for every configuration. To regenerate the versioned genre baseline, run `python -m src.baseline`. The suite compares the recomputed baseline to that reference.

## Run the same image as CI

```bash
docker build -t game-sales-cml .
docker run --rm game-sales-cml python -m unittest discover -s tests -v
mkdir -p reports
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/reports:/app/reports" game-sales-cml
```

The Dockerfile pins the Python base image by digest and Python dependencies by version. If the CSV was restored by DVC before the build, Docker verifies and reuses it. On a fresh GitHub Actions checkout, the build downloads the same snapshot from the commit-pinned public mirror and verifies its SHA-256. Pull requests can therefore run without Google Drive credentials. The runtime and tests work without network access. A custom matrix can be run locally with `python -m src.experiments --config my-matrix.json --output reports/trial`.

From a new clone, the complete reproduction command is:

```bash
docker build -t game-sales-cml . && mkdir -p reports && docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD/reports:/app/reports" game-sales-cml
```

The image build needs Internet access to retrieve Python packages and, if not already restored, the dataset. The download must match the expected SHA-256. See the [dataset notes](data/README.md) for the procedure to version a new snapshot. Historical commits in the original repository still contain the original CSV.

### Environment variables

The pipeline runs locally without mandatory environment variables. GitHub Actions passes the following optional values to the container to identify its run:

| Variable | Purpose |
|---|---|
| `GITHUB_SHA` | Source commit recorded in the run metadata. |
| `GITHUB_RUN_ID` | GitHub Actions run identifier. |
| `GITHUB_RUN_ATTEMPT` | Attempt number when an Actions run is retried. |
| `EXPERIMENT_IMAGE_ID` | Docker image identifier recorded in CI. |

If a local Python run reports that `data/vgsales.csv` is missing, run `python -m src.fetch_data` from the project root. The command downloads the dataset specified by the manifest and verifies its SHA-256 before replacing the local file.

## Experiment tracking and monitoring

Every run writes `metrics.json` with all fold metrics, configurations, classification reports and confusion matrices, plus `comparison.csv`, figures and a Markdown report. `run_metadata.json` records the experiment matrix, data and dependency hashes, Python and package versions, seed, validation windows, Git commit when available, and the GitHub run and Docker image identifiers in CI. For a local Docker run, Git is not in the image and commit metadata is unavailable unless `GITHUB_SHA` is supplied, for example add `-e GITHUB_SHA="$(git rev-parse HEAD)"` to `docker run`. A commit identifies source files only when the tracked working tree is clean.

Each run writes `monitoring.json`. It compares each candidate's mean validation F1 with the genre baseline. A candidate below the baseline produces a warning in GitHub Actions and the CML report. This rule is an educational regression signal, not a validated production acceptance threshold. It does not fail the workflow or monitor deployed predictions. There is no deployed prediction service, live alerting, production data drift detection, or rollback mechanism in this project.

GitHub stores Actions artifacts for up to 90 days, subject to repository retention policy. The CML publisher additionally commits each successful open PR's metrics, comparison, monitoring and metadata beside its charts on `cml-assets/pr-N`. The PR comment links to the specific asset commit. Runs on pushes keep their Actions artifact. To reproduce a PR experiment, check out its code revision, use the recorded dataset digest and matrix, then run the Docker commands above.

## Experiment design

| Decision | Reason |
|---|---|
| Genre-only balanced logistic baseline | A reproducible reference captures genre differences and predicts both classes. |
| Logistic regression with C = 0.1 or 1 | Tests the effect of regularization on the four release features. |
| Random forest with 80 trees and depths 6 or 12 | Tests nonlinear interactions while bounding runner time. |
| Train-only preprocessing | Each fold learns its own categories and year scaling. Unknown categories are accepted and a missing publisher gets a dedicated value. |
| Three expanding validation windows | Train on all earlier releases and validate on 2006–07, 2008–09 and 2010–11. Select by mean F1, with ties resolved by configuration order. |
| Separate 2012–14 test cohort | Refit the selected candidate and baseline on 13,580 earlier releases and evaluate on the same 1,783 later releases. |
| One matrix per runner | The small matrix runs sequentially in one container, sharing a single frozen dataset and evaluation protocol. |

Positive-class **precision** measures how often a predicted hit reaches the threshold. **Recall** measures the fraction of million-sellers identified. **F1** balances them for this minority class. **Accuracy** gives the overall hit rate across both classes. A signed difference is candidate minus baseline. Relative change divides that difference by the baseline and is undefined for a zero baseline. The confusion matrix uses actual classes as rows and predictions as columns.

### Reference result

The versioned experiment matrix determines the candidates, so use the generated report for the scores of the current revision. Repeatedly tuning against the visible test score would compromise it as a final evaluation. Use the validation windows to choose future configurations.

## Repository guide

| Location | Purpose |
|---|---|
| `.dvc/config`, `data/`, `src/fetch_data.py`, `src/data_loader.py` | DVC remote and pointer, provenance, SHA-256 validation, mirror retrieval and chronological splits |
| `src/train.py`, `src/baseline.py`, `baseline/` | Fold-local pipelines and versioned baseline reference |
| `experiments.json`, `src/experiments.py`, `src/evaluate.py` | Experiment matrix, training, selection and evaluation |
| `src/plots.py`, `src/report_generator.py` | Four PNG figures and Markdown rendering |
| `tests/` | Input, preprocessing, evaluation, failure and end-to-end checks |
| `.github/workflows/`, `.github/scripts/publish.py` | Training automation and publication to GitHub |

## GitHub Actions and CML

Relevant pushes and PR opens, updates and reopens trigger **ML experiments**. Documentation-only changes are skipped. The job checks syntax and runs tests before training. On success it uploads the report bundle for up to 90 days, subject to the repository retention policy. The Actions tab also supports manual runs.

**Publish CML report** runs after successful PR experiments. It uses code from the default branch, checks that the PR is still open at the evaluated head, and reads fixed filenames from that run’s artifact. The training job has read-only repository access. The separate publisher uses the built-in GitHub token with Actions read, contents write for chart commits, and pull-request write for comments. No personal token or external image host is required. Repository Actions policy must permit these permissions. [GitHub workflow events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) · [CML comment command](https://cml.dev/doc/ref/comment)

Four charts and the structured run records are stored on a `cml-assets/pr-N` branch. The PR comment embeds the specific chart commit, so readers with repository access can review it after the Actions artifact expires. CML updates the marked comment on later successful runs. Push runs produce artifacts and PR runs also publish comments.

## Classroom demonstration

PR #1 runs this exercise on GitHub. Its first experiment adds a depth-9 forest. A follow-up commit tests whether requiring four training examples per leaf changes F1 at the same depth. Open the report to see the live comparison and charts. [Demonstration PR](https://github.com/AyoubElho/game-sales-cml/pull/1) · [CML report](https://github.com/AyoubElho/game-sales-cml/pull/1#issuecomment-7084900466)

1. Create a branch and add a candidate to `experiments.json`, giving it a unique ID. For example, try a forest depth of 9 with 80 trees.
2. Open a PR and inspect **ML experiments**. The job log shows the winning configuration and its holdout F1.
3. Open the CML comment in the PR conversation. Compare the validation precision and recall, then read the held-out confusion matrix.
4. Change one parameter on the PR branch. After both workflows succeed, the same comment points to the new run. The training run also exposes the full JSON and CSV for inspection.
