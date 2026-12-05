% Project 2 in MATLAB - chart and a simple regression check.
% Runs in MATLAB Online (free basic plan with a MathWorks account) or desktop MATLAB.
% Upload ../data/algeria_monthly.csv next to this file in MATLAB Online, or keep the repo layout.

csvPath = fullfile('..', 'data', 'algeria_monthly.csv');
if ~isfile(csvPath)
    csvPath = 'algeria_monthly.csv';   % MATLAB Online: file uploaded to the same folder
end
T = readtable(csvPath);
T.date = datetime(T.date, 'InputFormat', 'yyyy-MM-dd');

% ---------- 1. Inflation vs oil price (two y-axes)
figure('Position', [100 100 900 380]);
yyaxis left
plot(T.date, T.infl_yoy, 'LineWidth', 2, 'Color', [0.12 0.23 0.37]);
ylabel('Inflation, % year on year');
yyaxis right
plot(T.date, T.brent_usd, 'LineWidth', 1.3, 'Color', [0.85 0.51 0.17]);
ylabel('Brent, US$ per barrel');
title('Algeria: consumer price inflation and the oil price');
legend({'Inflation (left)', 'Brent (right)'}, 'Location', 'northoutside', 'Orientation', 'horizontal');
grid on
exportgraphics(gcf, 'matlab_inflation_vs_oil.png', 'Resolution', 150);

% ---------- 2. Static regression: monthly inflation on current and 1-month-lagged oil and FX changes
% (a simple check; the full dynamic model with HAC errors is in analysis.py / analysis.R / EViews)
n = height(T);
y = T.dl_cpi(3:n);
X = [ones(n-2, 1), T.dl_brent(3:n), T.dl_brent(2:n-1), T.dl_dzd(3:n), T.dl_dzd(2:n-1)];
b = X \ y;                                   % OLS by least squares (no toolbox needed)
res = y - X*b;
r2 = 1 - sum(res.^2) / sum((y - mean(y)).^2);
names = {'constant', 'oil_L0', 'oil_L1', 'fx_L0', 'fx_L1'};
fprintf('\nOLS: monthly inflation on oil and FX changes (N = %d, R^2 = %.2f)\n', numel(y), r2);
for k = 1:numel(b)
    fprintf('  %-9s %8.4f\n', names{k}, b(k));
end

% ---------- 3. Rolling 36-month correlation between inflation and oil-price changes
win = 36;
rc = nan(n, 1);
for t = win+1:n
    seg = T(t-win+1:t, :);
    c = corrcoef(seg.dl_cpi, seg.dl_brent, 'Rows', 'complete');
    rc(t) = c(1, 2);
end
figure('Position', [100 100 900 300]);
plot(T.date, rc, 'LineWidth', 1.8, 'Color', [0.12 0.23 0.37]); yline(0, '--');
title('Rolling 36-month correlation: monthly inflation vs oil-price change');
grid on
exportgraphics(gcf, 'matlab_rolling_correlation.png', 'Resolution', 150);
