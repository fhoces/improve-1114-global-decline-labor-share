# Improvement of "The Global Decline of the Labor Share" (Karabarbounis and Neiman)

Quarterly Journal of Economics 129(1), 2014.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy. The authors posted their merged
data and their code, but the code needs Stata. This work translates to Python the estimate of how easily capital replaces labor across
countries (Table I, rows (i) to (iv)), with Stata's robust regression written out. The main estimate is 1.247 with 58 countries, against 1.25
with 58 countries in the article. A short script shows the last step, from the estimate to the share of the fall of the labor share that
cheaper investment goods explain. The authors published no code for that step, and "roughly half" is a phrase, not a number that can be
matched. Everything is in `improved/`. It holds none of the authors' files.

## Where to get the original materials

- **The paper**: https://doi.org/10.1093/qje/qjt032.
- **The authors' data and code** (public, no sign-in): `laborshare_replication.zip`, linked from
  https://sites.google.com/site/loukaskarabarbounis/research. Addresses and checksums: `improved/inputs/SOURCES.tsv`.
- **The four small files of the public Stata examples** that test the robust regression (Stata Press and UCLA): same list.

## Running

Put `kn1data_replication.dta` (folder `inputs` of the archive) in a folder. Put the four example files in a folder `examples` inside it. Then,
from the folder `improved/`:

```
python3 code/run_all.py <the folder with kn1data_replication.dta>
```

Python 3 with numpy, pandas and scipy. It takes less than a minute. Without the folder `examples` the script skips the tests of the robust
regression and says so. The result of every check is in `improved/out/checks.txt`.
