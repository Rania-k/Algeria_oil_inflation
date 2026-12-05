' Project 2 in EViews - replicates analysis.py
' Works in EViews full / demo versions (EViews Student Lite does NOT run programs:
' with Lite, type the same commands one by one in the command window, see EVIEWS_STEPS.md).
'
' Run: File > Open > Program > algeria_inflation.prg, then click "Run".

%dir = @runpath
cd %dir
wfopen(type=text) "..\data\algeria_monthly.csv" colhead=1 names=(date, cpi, dzd_per_usd, brent_usd, infl_yoy, dl_cpi, dl_brent, dl_dzd, month)
' If EViews does not detect the dates automatically, use instead:
' wfcreate m 2005m01 2026m09   and   import "..\data\algeria_monthly.csv"

smpl @all
series lcpi = log(cpi)
series lbrent = log(brent_usd)
series ldzd = log(dzd_per_usd)

' ---------- 1. ADF unit-root tests (lag length chosen by AIC)
freeze(adf_lcpi) lcpi.uroot(adf, trend, info=aic)
freeze(adf_lbrent) lbrent.uroot(adf, const, info=aic)
freeze(adf_ldzd) ldzd.uroot(adf, trend, info=aic)
freeze(adf_dlcpi) dl_cpi.uroot(adf, const, info=aic)
freeze(adf_dlbrent) dl_brent.uroot(adf, const, info=aic)
freeze(adf_dldzd) dl_dzd.uroot(adf, const, info=aic)

' ---------- 2. Pass-through regression, Newey-West (HAC) standard errors
' c(1)=constant, c(2..8)=oil lags 0-6, c(9..15)=FX lags 0-6, c(16)=lagged inflation, then month dummies
equation eq_pt.ls(cov=hac) dl_cpi c dl_brent(0 to -6) dl_dzd(0 to -6) dl_cpi(-1) @expand(@month, @dropfirst)
freeze(tab_pt) eq_pt.output

' cumulative 0-6 month pass-through (sum of coefficients) and joint significance
freeze(wald_oil_sum) eq_pt.wald c(2)+c(3)+c(4)+c(5)+c(6)+c(7)+c(8)=0
freeze(wald_fx_sum) eq_pt.wald c(9)+c(10)+c(11)+c(12)+c(13)+c(14)+c(15)=0
freeze(wald_oil_joint) eq_pt.wald c(2)=0, c(3)=0, c(4)=0, c(5)=0, c(6)=0, c(7)=0, c(8)=0
freeze(wald_fx_joint) eq_pt.wald c(9)=0, c(10)=0, c(11)=0, c(12)=0, c(13)=0, c(14)=0, c(15)=0

' ---------- 3. Seasonal AR model for monthly inflation (same as SARIMA(1,0,0)(1,0,0)12)
equation eq_sar.ls dl_cpi c ar(1) sar(12)
freeze(tab_sar) eq_sar.output

' ---------- 4. Chart
graph g_infl.line infl_yoy brent_usd
g_infl.setelem(2) axis(right)
g_infl.addtext(t) "Algeria: inflation (% y/y, left) and Brent (US$, right)"
show g_infl
