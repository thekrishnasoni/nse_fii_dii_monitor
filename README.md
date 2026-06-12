# NSE FII/DII Daily Activity Monitor

A command-line Python tool to monitor Foreign Institutional Investors (FII) and Domestic Institutional Investors (DII) cash market flows and derivatives participant-wise open interest (OI) directly from the National Stock Exchange of India (NSE).

This tool consolidates institution cash net flows alongside derivatives index and stock future net positions, allowing traders to gauge market sentiment and institutional bias.

## Features

- **Cash Flows**: Fetches daily FII and DII buy value, sell value, and net flow in the cash segment.
- **Participant-wise OI**: Fetches derivatives open interest (long vs. short positions) for FIIs, DIIs, Clients (Retail), and Proprietors in:
  - Index Futures
  - Stock Futures
  - Index Calls & Index Puts
- **Ratios & Analysis**: Computes Index Futures Net Long positions, Long-Short ratios, and Call-Put Net Long metrics per participant type.
- **Append Logging**: Saves and updates daily cash flows and derivatives data into persistent historical `.csv` files automatically, allowing you to build your own historical dataset over time.
- **History View**: Brief terminal review of the last 10 sessions' cash flows directly from your logs.
- Uses `curl-cffi` to mimic standard browser headers.

## Requirements

- Python 3.6 or higher
- `curl-cffi`
- `pandas`

## Installation

Clone the repository and install dependencies:

```bash
git clone https://github.com/thekrishnasoni/nse_fii_dii_monitor.git
cd nse_fii_dii_monitor
pip install -r requirements.txt
```

## Usage

### Monitor Latest Session

Fetch and display latest available daily cash flows and participant-wise OI:
```bash
python monitor.py
```

### Log and Track History

Run the script and output cash flows and derivatives data into local log files:
```bash
python monitor.py --output-cash fii_dii_cash.csv --output-derivatives fii_dii_derivatives.csv
```

Show a brief historical view of the last 10 logged sessions' cash flows:
```bash
python monitor.py --history
```

### Fetch specific past date (Derivatives Only)

Query participant-wise derivatives open interest for a specific past trading day:
```bash
python monitor.py --date 05-06-2026
```

## Options

- `-d`, `--date`: Target date in `DD-MM-YYYY` format (defaults to latest available cash market date).
- `--output-cash`: CSV file path to save/append Cash Market activity logs (default: `fii_dii_cash.csv`).
- `--output-derivatives`: CSV file path to save/append Derivatives OI logs (default: `fii_dii_derivatives.csv`).
- `--history`: Display net cash flow logs from the historical CSV file.

## Disclaimer

This project is for educational and research purposes only. The developers are not responsible for any trading decisions or actions taken based on the data retrieved by this tool. Always verify financial data from official platforms.

## License

This project is licensed under the MIT License.

