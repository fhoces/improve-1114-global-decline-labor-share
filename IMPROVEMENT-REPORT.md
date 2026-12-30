# Improvement report: how easily capital replaces labor, in Python

| | |
|---|---|
| Study | The Global Decline of the Labor Share |
| Authors | Loukas Karabarbounis and Brent Neiman, 2014 |
| Version used | Quarterly Journal of Economics 129(1), 61-103, https://doi.org/10.1093/qje/qjt032, in the copy inside the authors' replication material |
| Census score before | 3 of 6: code and data are public, and the code needs Stata, a licensed program |
| Census score after | 5 of 6: the main estimate runs again with free software from the authors' processed data; marks "our translation; our code for the last step; the authors' processed data; values of the last step as printed" |
| Date | 25 December 2026 |
| Done by | Claude Opus 5.6 (claude-opus-5-6), under the census project's improvement protocol |
| Cost | 4.25 dollars at API list prices: 2.60 for the searches, the code and its checks and 1.65 for the second check and this repository |

## 1. Summary

The article finds that cheaper investment goods explain roughly half of the fall of the labor share. That rests on one estimate, the elasticity of substitution between capital and labor, and the authors' code for it runs only in Stata. This work translates the code to Python, writes out Stata's robust regression in full, and adds a short script for the last step, which the authors did not publish. The elasticity is 1.247 with 58 countries, against 1.25 with 58 countries in the article, so anyone can now rebuild the estimate from the authors' processed data without a licence.

## 2. What the authors published

- The replication material on the first author's research page (https://sites.google.com/site/loukaskarabarbounis/research), fetched on 1 and 24 December 2026: one Stata file with the code of the figures and of Tables I to III, the merged data in Stata format, and the article. The files are dated February 2020.
- A labor share dataset on the same page, without the prices of investment goods.
- Not in the material: the raw national accounts, the code that merges them, a log of a Stata run, and code for the step from the elasticity to "roughly half".
- The journal's page refused an automatic request on 1 December 2026.
- Searches on GitHub, Zenodo and Harvard Dataverse on 1 December 2026 found no other files by the authors. The search on OSF failed, because the site was down.

## 3. What was improved

- **The robust regression.** `improved/code/robust.py` repeats the steps of Stata's command `rreg`. It was written from the public manual and from the outputs printed in public examples. Stata's own code file was not opened.
- **The data steps.** `improved/code/labor_share.py` builds the labor share and the relative price of investment for each country, applies the authors' sample rules and computes the trends.
- **The runs.** `improved/code/run_all.py` rebuilds rows (i) to (iv) of Table I, the exact form of the equation that the article describes on page 89, and the variants the text mentions.
- **The last step.** The same script applies equation (19) to the printed fall of 25 percent in the price of investment goods.

## 4. How it was checked

The model that made the translation ran the checks. A second agent then checked the work (last point below). `improved/out/checks.txt` lists each check with its pair of numbers.

- **Rule set before the first run.** The elasticity must round to 1.25 with 58 countries. Result: 1.2466 with 58 countries. Passed on the first run.
- **Error and interval of the main estimate.** Error 0.0795 against 0.08. 90 percent interval 1.114 to 1.380 against 1.11 to 1.38. Passed.
- **Robust regression, before it saw the study's data.** Three public Stata outputs settled the steps that the manual leaves open. Five more were then compared without any change. All step sizes, coefficients, errors, intervals, counts and weights that were compared agree within one unit of the last printed digit. Eight made-up tests passed too.
- **Rows (ii) to (iv) of Table I.** Elasticities 1.293, 1.200 and 1.308 against 1.29, 1.20 and 1.31. The errors, intervals and counts of countries agree as printed.
- **Numbers in the text.** Corporate data only: 1.321 against 1.32. Least squares without the outliers: 0.284 against 0.28. Median of the elasticities by country: 1.407 against 1.41. Exact form minus rows (i) to (iv): -0.035 to 0.008, as printed. The three countries that get very little weight are the three the article names. With the overall labor share the interval includes 1, as the text says.
- **Other regressions that should give something else.** Least squares gives 1.018, and the usual robust regression with Huber weights gives 1.118. The usual robust regression with biweights gives 1.247, which also rounds to 1.25. So row (i) alone does not prove that Stata's command was copied correctly. The public examples do.
- **Planted errors.** The builder planted eleven errors in the code, one at a time. Each one made a deciding check fail or stopped the run. The second agent planted 14 others. Ten made a deciding check fail. Four did not. Counting the years on the labor share alone leaves row (i) as it is, but 12 other checks fail. Dropping only Algeria changes nothing, because Iraq and Mozambique have too few years anyway. Taking the scaled labor share first where the corporate share also exists gives 1.2462, which no check tells apart from 1.2466. An error in the last step is not caught, because that step has no printed target. The second agent read the last two against the code and the article.
- **Clean copy.** A run from a clean copy gave six identical output files.
- **Second check.** Another agent (Claude Opus 5.6), which did not build the translation, first wrote its own version in R from the authors' code, their data and Stata's public manual. It gave 1.246601, an error of 0.079517, an interval of 1.1136 to 1.3796 and 58 countries, the same as here.

One correction was made after the first run: the script did not read the printed median of the elasticities from its file. No result changed. The error and the interval of row (i) were also added to the checks that decide, as the rule asks when another regression gives 1.25 too. They already agreed in the first run (`improved/log/first_run_checks.txt`).

## 5. What it does not do

- It does not rebuild the merged data from the national accounts. The raw sources and the merge are not published.
- It does not rebuild the rows of Table I on industries, Tables II and III, the model of Table IV or the figures.
- It does not confirm "roughly half" as a number. "Roughly half" is a phrase, so there is no number to match. The article prints neither an exact share for this step nor the labor share it used. With the elasticity above and a labor share of 60 percent, the step gives 2.5 of the 5 points, or 0.49. At the two ends of the 90 percent interval it gives 0.23 and 0.76. With the other choices of section 6 the ends go from 0.22 to 1.07. The nearest printed number comes from another calculation, the full model of Table IV: a fall of 2.6 points. That model is not rebuilt here.
- It was not compared with a run in Stata on the study's data. The comparison is with the printed article, at two decimals.

## 6. Choices the paper does not state

`improved/out/choices.tsv` lists all twelve. The main ones:

- **Steps of the robust regression that the manual leaves open.** The cut of the first weights, the first stopping rule and the details of the errors come from public Stata outputs. One detail of the errors, the number of observations in a correction factor, was settled on a single example. One other example, not used to settle it, also has a weight of zero and agrees. The other reading moves the error of the main estimate only in the fifth decimal, and the elasticity not at all.
- **Labor share in the last step.** The article says it uses the average level in its sample and prints no number. The main line uses 60 percent, the target of the article's model. The middle of the printed 64 and 59 percent gives 0.47 of the fall. The simple mean of the 58 countries, 51 percent, gives 0.61.
- **Fall of the price in the last step.** Taken as -0.25. The log of 0.75 would give 0.57 in place of 0.49.
- **Sample rules in the code only.** The code drops Algeria, Iraq and Mozambique, and any country with a labor share below 0.01 or above 0.99 in some year. The article's text does not name these three countries. We follow the code.

## 7. How to get the data

This repository holds no data.

- `kn1data_replication.dta` is in the replication material on the first author's research page (link in section 2), in the folder `inputs`. It is free and needs no account.
- The tests of the robust regression use four small public files from Stata Press and from UCLA. Their addresses are in `improved/inputs/SOURCES.tsv`. Put them in a folder `examples` beside the data file.

## 8. How to run it

Python 3.11 with numpy 1.26, pandas 2.2 and scipy 1.13. From the folder `improved`:

    python3 code/run_all.py <folder with kn1data_replication.dta>

It takes less than a minute. The script stops with a message if the data file is missing. It skips the public examples, and says so, if their folder is missing.

## 9. Files

- `improved/code`: the robust regression, the data steps, and the script that runs all.
- `improved/test`: the tests of the robust regression, and the printed numbers they and the main script are compared with.
- `improved/inputs`: the list of sources. No data.
- `improved/out`: the results, the checks and the choices.
- `improved/log`: the rules set before the first run, the checks of the first run, the planted errors and the run from a clean copy.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 5 of 6, does not change.
