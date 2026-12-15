# Video Games Sales

Gregory Smith compiled this snapshot from VGChartz. The tracked `dataset.json` file is the version manifest. It specifies the public remote URL, filename and SHA-256. Run `python -m src.fetch_data` to download and verify the file, or build Docker, which performs the same step. The verified CSV is ignored by Git. Earlier commits in the original repository still contain it. The Zenodo record lists CC BY 4.0 and MD5 `67fa6f5efdc100db4586aa80556e8620`. [Dataset and download](https://zenodo.org/records/5898311) · [License](https://creativecommons.org/licenses/by/4.0/)

Each row describes a game on one platform. The 11 columns are rank, title, platform, release year, genre, publisher, four regional sales totals and global sales. Sales are recorded in millions. The source describes a 100,000-copy inclusion floor, but the CSV contains values down to 0.01 million. Results apply to releases captured in this catalogue.

## Prediction contract

At release, classify whether the snapshot will record at least 1.00 million units globally for that title on that platform. Global sales supply the label. Platform, year, genre and publisher supply the four inputs. Rank and regional sales reveal the outcome. Titles are excluded to avoid memorizing ports. Review scores are unavailable in this dataset.

The 16,598 rows include 271 missing years and 58 missing publishers. Drop undated releases because they cannot be assigned to a chronological fold. Fit categorical imputation and one-hot encoding on each training fold. Exclude releases after 2014 to reduce the influence of short sales histories near collection. Remove both records for ambiguous title/platform/year keys after filtering, since the snapshot gives no reliable way to choose one.

Select models by mean positive-class F1 on three expanding windows. Validate in 2006–07, 2008–09 and 2010–11, each time training on earlier years. Refit the winner through 2011 and evaluate once on 2012–14. Equal fold weights give each period the same influence. The catalogue contains cumulative sales with no observation timestamps or fixed follow-up horizon. These splits measure generalization across release cohorts. They cannot reconstruct the exact sales labels available to a forecaster in each historical year.
