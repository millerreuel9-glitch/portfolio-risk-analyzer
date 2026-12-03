"""
Portfolio Optimizer - Monte Carlo Mean-Variance Optimisation
============================================================

Downloads 3 years of daily adjusted closing prices for a diversified UK/US
equity basket, simulates 10,000 random long-only portfolios, and identifies
the Maximum Sharpe Ratio portfolio.

Outputs:
    efficient_frontier.png              - risk/return scatter of all simulated portfolios
    portfolio_optimization_report.xlsx  - optimal weights, portfolio stats, correlation matrix
"""

from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")  # render to file without needing a display window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
TICKERS = ["AZN.L", "SHEL.L", "AAPL", "MSFT", "JPM"]
COMPANY_NAMES = {
    "AZN.L": "AstraZeneca (UK, Healthcare)",
    "SHEL.L": "Shell (UK, Energy)",
    "AAPL": "Apple (US, Technology)",
    "MSFT": "Microsoft (US, Technology)",
    "JPM": "JPMorgan Chase (US, Financials)",
}
YEARS_OF_HISTORY = 3
NUM_PORTFOLIOS = 10_000
RISK_FREE_RATE = 0.04        # 4% annual risk-free rate
TRADING_DAYS = 252           # trading days per year, used to annualise
RANDOM_SEED = 42             # fixed seed so results are reproducible

PLOT_FILE = "efficient_frontier.png"
EXCEL_FILE = "portfolio_optimization_report.xlsx"


def download_prices(tickers, years):
    """Download daily adjusted closing prices for the given tickers."""
    end = datetime.today()
    start = end - timedelta(days=365 * years)

    # auto_adjust=True means 'Close' is already adjusted for dividends and splits
    data = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)
    prices = data["Close"][tickers]

    # UK and US markets have different holidays; keep only days where every
    # stock traded so all return series line up
    prices = prices.dropna()
    return prices


def simulate_portfolios(mean_returns, cov_matrix, num_portfolios, risk_free_rate):
    """Generate random portfolio weights and compute return, volatility and Sharpe for each."""
    rng = np.random.default_rng(RANDOM_SEED)
    num_assets = len(mean_returns)

    # Random weights in [0, 1], normalised so each portfolio sums to 100% (long-only, fully invested)
    weights = rng.random((num_portfolios, num_assets))
    weights /= weights.sum(axis=1, keepdims=True)

    # Annualised expected return: weighted average of each asset's mean daily return x 252
    returns = weights @ mean_returns.values * TRADING_DAYS

    # Annualised volatility: sqrt(w^T * Covariance * w) x sqrt(252), computed for every portfolio at once
    variances = np.einsum("ij,jk,ik->i", weights, cov_matrix.values, weights)
    volatility = np.sqrt(variances) * np.sqrt(TRADING_DAYS)

    # Sharpe Ratio: excess return per unit of risk
    sharpe = (returns - risk_free_rate) / volatility

    return weights, returns, volatility, sharpe


def plot_efficient_frontier(returns, volatility, sharpe, max_idx, min_vol_idx):
    """Scatter all simulated portfolios, coloured by Sharpe Ratio, and highlight the optimal ones."""
    fig, ax = plt.subplots(figsize=(11, 7))

    scatter = ax.scatter(volatility, returns, c=sharpe, cmap="viridis", s=8, alpha=0.7)
    cbar = fig.colorbar(scatter, ax=ax)
    cbar.set_label("Sharpe Ratio")

    ax.scatter(volatility[max_idx], returns[max_idx], marker="*", color="red", s=400,
               edgecolors="black", label=f"Max Sharpe ({sharpe[max_idx]:.2f})")
    ax.scatter(volatility[min_vol_idx], returns[min_vol_idx], marker="D", color="orange", s=150,
               edgecolors="black", label="Minimum Volatility")

    ax.set_title(f"Efficient Frontier - Monte Carlo Simulation ({NUM_PORTFOLIOS:,} Portfolios)",
                 fontsize=14, fontweight="bold")
    ax.set_xlabel("Annualised Volatility (Risk)")
    ax.set_ylabel("Annualised Expected Return")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper left")

    fig.tight_layout()
    fig.savefig(PLOT_FILE, dpi=150)
    plt.close(fig)


def style_sheet(ws, percent_cols=(), decimal_cols=(), header_row=1):
    """Apply institutional-style formatting: navy header, borders, number formats, column widths."""
    header_fill = PatternFill("solid", fgColor="1F3864")
    header_font = Font(bold=True, color="FFFFFF")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for cell in ws[header_row]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in ws.iter_rows(min_row=header_row, max_row=ws.max_row):
        for cell in row:
            cell.border = border
            if cell.row > header_row:
                if cell.column in percent_cols:
                    cell.number_format = "0.00%"
                elif cell.column in decimal_cols:
                    cell.number_format = "0.00"

    # Auto-fit column widths to the longest value in each column
    for col_cells in ws.columns:
        length = max(len(str(c.value)) if c.value is not None else 0 for c in col_cells)
        ws.column_dimensions[get_column_letter(col_cells[0].column)].width = length + 4


def export_to_excel(weights_df, stats_df, corr_matrix):
    """Write optimal weights, portfolio statistics and the correlation matrix to a formatted workbook."""
    with pd.ExcelWriter(EXCEL_FILE, engine="openpyxl") as writer:
        weights_df.to_excel(writer, sheet_name="Optimal Weights", index=False)
        stats_df.to_excel(writer, sheet_name="Portfolio Statistics", index=False)
        corr_matrix.to_excel(writer, sheet_name="Correlation Matrix")

        style_sheet(writer.sheets["Optimal Weights"], percent_cols=(3, 4))
        style_sheet(writer.sheets["Portfolio Statistics"], percent_cols=(2, 3))
        # Sharpe Ratio rows are plain ratios, not percentages
        ws_stats = writer.sheets["Portfolio Statistics"]
        for row in ws_stats.iter_rows(min_row=2):
            if "Sharpe" in str(row[0].value):
                row[1].number_format = row[2].number_format = "0.00"

        ws_corr = writer.sheets["Correlation Matrix"]
        style_sheet(ws_corr, decimal_cols=tuple(range(2, len(corr_matrix) + 2)))
        for row in ws_corr.iter_rows(min_row=2, max_col=1):   # bold the ticker labels down the side
            row[0].font = Font(bold=True)


def main():
    # 1. Data: download prices and convert to daily percentage returns
    print(f"Downloading {YEARS_OF_HISTORY} years of daily prices for {', '.join(TICKERS)}...")
    prices = download_prices(TICKERS, YEARS_OF_HISTORY)
    daily_returns = prices.pct_change().dropna()
    print(f"  {len(prices)} common trading days: {prices.index[0]:%d %b %Y} to {prices.index[-1]:%d %b %Y}")

    # 2. Inputs to the optimiser: mean returns, covariance (risk) and correlation (diversification)
    mean_returns = daily_returns.mean()
    cov_matrix = daily_returns.cov()
    corr_matrix = daily_returns.corr()

    # 3. Monte Carlo simulation of random portfolios
    print(f"Simulating {NUM_PORTFOLIOS:,} portfolios...")
    weights, returns, volatility, sharpe = simulate_portfolios(
        mean_returns, cov_matrix, NUM_PORTFOLIOS, RISK_FREE_RATE)

    # 4. Pick out the best portfolios
    max_idx = sharpe.argmax()           # highest risk-adjusted return
    min_vol_idx = volatility.argmin()   # lowest risk

    # 5. Per-asset standalone stats, for context alongside the optimal weights
    asset_return = mean_returns * TRADING_DAYS
    asset_vol = daily_returns.std() * np.sqrt(TRADING_DAYS)

    weights_df = pd.DataFrame({
        "Ticker": TICKERS,
        "Company": [COMPANY_NAMES[t] for t in TICKERS],
        "Max Sharpe Weight": weights[max_idx],
        "Min Volatility Weight": weights[min_vol_idx],
        "Standalone Return": asset_return.values,
        "Standalone Volatility": asset_vol.values,
    }).sort_values("Max Sharpe Weight", ascending=False)

    stats_df = pd.DataFrame({
        "Metric": ["Annualised Return", "Annualised Volatility", "Sharpe Ratio"],
        "Max Sharpe Portfolio": [returns[max_idx], volatility[max_idx], sharpe[max_idx]],
        "Min Volatility Portfolio": [returns[min_vol_idx], volatility[min_vol_idx], sharpe[min_vol_idx]],
    })

    # 6. Outputs
    plot_efficient_frontier(returns, volatility, sharpe, max_idx, min_vol_idx)
    export_to_excel(weights_df, stats_df, corr_matrix.round(4))

    # 7. Console summary
    print("\n=== Maximum Sharpe Ratio Portfolio ===")
    print(f"  Expected Annual Return : {returns[max_idx]:.2%}")
    print(f"  Annual Volatility      : {volatility[max_idx]:.2%}")
    print(f"  Sharpe Ratio (rf={RISK_FREE_RATE:.0%}) : {sharpe[max_idx]:.2f}")
    print("  Weights:")
    for _, row in weights_df.iterrows():
        print(f"    {row['Ticker']:<7} {row['Max Sharpe Weight']:>7.2%}")
    print("\n=== Minimum Volatility Portfolio ===")
    print(f"  Return {returns[min_vol_idx]:.2%} | Volatility {volatility[min_vol_idx]:.2%} | Sharpe {sharpe[min_vol_idx]:.2f}")
    print("\n=== Correlation Matrix ===")
    print(corr_matrix.round(2).to_string())
    print(f"\nSaved {PLOT_FILE} and {EXCEL_FILE}")


if __name__ == "__main__":
    main()
