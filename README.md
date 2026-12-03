# Portfolio Risk Analyzer

**Mean-Variance Portfolio Optimisation via Monte Carlo Simulation**

A Python tool for equity portfolio risk-return analysis, Sharpe Ratio optimisation and correlation modelling using live market data. It builds a diversified UK/US equity basket, simulates 10,000 long-only portfolio allocations, and identifies the **Maximum Sharpe Ratio** (tangency) portfolio. This is the allocation that delivers the highest return per unit of risk above the risk-free rate.

---

## Investment Universe

| Ticker | Company | Market | Sector |
|---|---|---|---|
| AZN.L | AstraZeneca | LSE (UK) | Healthcare |
| SHEL.L | Shell | LSE (UK) | Energy |
| AAPL | Apple | NASDAQ (US) | Technology |
| MSFT | Microsoft | NASDAQ (US) | Technology |
| JPM | JPMorgan Chase | NYSE (US) | Financials |

The basket spans two geographies and four sectors (defensive healthcare, cyclical energy, growth technology and financials) to give the optimiser real diversification to work with.

---

## Methodology

1. **Data:** 3 years of daily adjusted closing prices (dividend and split adjusted) are downloaded from Yahoo Finance via `yfinance`. Only dates on which both London and New York traded are kept.
2. **Returns:** Daily simple returns are computed as $r_t = P_t / P_{t-1} - 1$.
3. **Inputs:** The mean daily return vector $\mu$ and the covariance matrix $\Sigma$ are estimated from historical returns.
4. **Simulation:** 10,000 random weight vectors are drawn, each normalised so that $\sum w_i = 1$ and $w_i \ge 0$ (fully invested, no shorting or leverage).
5. **Optimisation:** Return, volatility and Sharpe Ratio are computed for every portfolio, and the maximum Sharpe and minimum volatility portfolios are selected.
6. **Reporting:** The efficient frontier chart and a formatted Excel report are exported.

### Financial Formulas

**Annualised Expected Return.** This is the weighted average of each asset's mean daily return, scaled by 252 trading days:

$$R_p = \sum_{i=1}^{n} w_i \, \bar{r}_i \times 252$$

**Annualised Volatility (Portfolio Risk).** This is the square root of portfolio variance. It captures both individual asset risk and the co-movement (covariance) between assets:

$$\sigma_p = \sqrt{w^\top \Sigma \, w} \times \sqrt{252}$$

**Sharpe Ratio.** This is excess return over the risk-free rate per unit of volatility. A **4% risk-free rate** is used, roughly in line with current UK gilt and US Treasury bill yields:

$$S_p = \frac{R_p - R_f}{\sigma_p}$$

---

## Efficient Frontier

![Efficient Frontier](efficient_frontier.png)

Each point is one of the 10,000 simulated portfolios, coloured by Sharpe Ratio. The upper-left edge of the cloud approximates the **efficient frontier**: the set of portfolios offering the highest return for each level of risk. The red star marks the Maximum Sharpe portfolio and the orange diamond marks the Minimum Volatility portfolio.

---

## Key Findings

*Data window: 4 Dec 2023 to 2 Dec 2026 (740 common trading days). Results will change as new data is downloaded.*

### Optimal Portfolio Statistics

| Metric | Max Sharpe Portfolio | Min Volatility Portfolio |
|---|---|---|
| Annualised Return | **22.68%** | 18.52% |
| Annualised Volatility | **13.75%** | 12.24% |
| Sharpe Ratio (Rf = 4%) | **1.36** | 1.19 |

### Optimal Allocation vs Standalone Risk/Return

| Ticker | Max Sharpe Weight | Min Vol Weight | Standalone Return | Standalone Volatility |
|---|---|---|---|---|
| JPM | **38.0%** | 16.5% | 29.6% | 23.7% |
| SHEL.L | **26.0%** | 31.4% | 16.2% | 20.9% |
| AAPL | **18.7%** | 11.6% | 25.1% | 27.1% |
| AZN.L | **16.0%** | 21.0% | 14.8% | 25.5% |
| MSFT | **1.2%** | 19.5% | 13.1% | 26.8% |

### Correlation Matrix (Daily Returns)

| | AZN.L | SHEL.L | AAPL | MSFT | JPM |
|---|---|---|---|---|---|
| **AZN.L** | 1.00 | 0.09 | 0.02 | -0.12 | -0.01 |
| **SHEL.L** | 0.09 | 1.00 | -0.01 | -0.07 | 0.05 |
| **AAPL** | 0.02 | -0.01 | 1.00 | 0.34 | 0.29 |
| **MSFT** | -0.12 | -0.07 | 0.34 | 1.00 | 0.25 |
| **JPM** | -0.01 | 0.05 | 0.29 | 0.25 | 1.00 |

### Interpretation

- **Diversification works.** Every individual stock has volatility of 21% to 27%, yet the optimal portfolio runs at just **13.75%**. This is roughly half the risk of any single holding, because of low cross-asset correlations.
- **JPM leads the allocation** because it offered the strongest standalone return (29.6%) with the lowest volatility among the US names.
- **The UK names act as diversifiers.** Shell and AstraZeneca have near-zero correlation with the US stocks, so they earn meaningful weights despite lower standalone returns. They reduce portfolio risk more than they dilute return.
- **MSFT is almost excluded (1.2%).** It had the lowest return in the basket while carrying similar risk to AAPL, and its 0.34 correlation with AAPL means the two largely overlap. The optimiser prefers AAPL for that tech exposure.
- **Risk-return trade-off.** Moving from the Min Volatility to the Max Sharpe portfolio adds about 4.2% of annual return for only about 1.5% of extra volatility.

### Limitations and Next Steps

- **Historical estimates.** Mean returns are backward-looking and notoriously noisy. Past performance does not guarantee future returns, and mean-variance weights are highly sensitive to the return inputs.
- **Asynchronous trading hours.** London closes before New York, so same-day UK/US correlations understate true co-movement. Weekly returns would give a more conservative correlation estimate.
- **Currency.** Returns are measured in local currency (GBP for UK names, USD for US names), so FX risk is not captured.
- **Monte Carlo vs analytical.** Random sampling approximates the frontier. A quadratic optimiser (for example `scipy.optimize`) would find the exact tangency portfolio.
- **Possible extensions:** Black-Litterman views, Ledoit-Wolf covariance shrinkage, Value-at-Risk / CVaR, out-of-sample backtesting and position constraints.

---

## Output Files

| File | Contents |
|---|---|
| `efficient_frontier.png` | Risk/return scatter of all 10,000 simulated portfolios |
| `portfolio_optimization_report.xlsx` | Three formatted sheets: **Optimal Weights**, **Portfolio Statistics**, **Correlation Matrix** |

## How to Run

```bash
git clone https://github.com/millerreuel9-glitch/portfolio-risk-analyzer.git
cd portfolio-risk-analyzer
python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python optimizer.py
```

**Tech stack:** Python 3.12, pandas, NumPy, yfinance, Matplotlib, openpyxl

## License

MIT. See [LICENSE](LICENSE).

*This project is for educational purposes only and does not constitute investment advice.*
