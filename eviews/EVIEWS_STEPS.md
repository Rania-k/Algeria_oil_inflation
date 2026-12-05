# Running project 2 in EViews

## Which EViews to use
- **EViews 14 30-day demo** (request it on eviews.com, FAQ page): full version, runs `algeria_inflation.prg` in one click.
  Request it only when you're ready to work, because the 30 days start then.
- **EViews Student Version Lite** is free but only for *currently enrolled* students, and it cannot run programs
  or save workfiles. If you use it, type the commands below one by one in the command window
  (the white bar at the top of EViews) and screenshot the outputs.

## Commands (copy one line at a time into the command window)

```
wfopen(type=text) "C:\Users\YOU\imf-rap-portfolio\project2_algeria_oil_inflation\data\algeria_monthly.csv" colhead=1
```
On a Mac the path looks like `"/Users/YOU/imf-rap-portfolio/project2_algeria_oil_inflation/data/algeria_monthly.csv"`.
```
series lcpi = log(cpi)
lcpi.uroot(adf, trend, info=aic)
dl_cpi.uroot(adf, const, info=aic)
dl_brent.uroot(adf, const, info=aic)
dl_dzd.uroot(adf, const, info=aic)
equation eq_pt.ls(cov=hac) dl_cpi c dl_brent(0 to -6) dl_dzd(0 to -6) dl_cpi(-1) @expand(@month, @dropfirst)
eq_pt.wald c(2)+c(3)+c(4)+c(5)+c(6)+c(7)+c(8)=0
eq_pt.wald c(9)+c(10)+c(11)+c(12)+c(13)+c(14)+c(15)=0
equation eq_sar.ls dl_cpi c ar(1) sar(12)
```

## What to check
The coefficients and standard errors should match `results/regression_full_output.txt` from Python
(small differences in the 3rd decimal are normal: HAC kernels and ARMA estimators differ slightly between packages).
Save screenshots of the regression and Wald outputs into `eviews/screenshots/` for the GitHub repo.

## Point-and-click alternative
- Unit root: double-click a series > View > Unit Root Tests > Standard Unit Root Test > ADF, lag length by AIC.
- Regression: Quick > Estimate Equation, paste the equation list above, Options tab > Coefficient covariance: HAC (Newey-West).
- Wald test: in the equation window, View > Coefficient Diagnostics > Wald Test.
