#!/usr/bin/env python3
"""
NSE FII/DII Daily Activity Monitor

This utility fetches Foreign Institutional Investors (FII) and Domestic Institutional
Investors (DII) cash market flows and derivatives participant-wise open interest (OI)
directly from the National Stock Exchange of India (NSE). It parses, displays,
and logs the data into historical CSV files.
"""

import argparse
import os
import sys
import time
from datetime import datetime
from io import StringIO
from typing import Optional, Dict, List
import pandas as pd
from curl_cffi import requests

BASE_URL = "https://www.nseindia.com"
CASH_FLOW_URL = "https://www.nseindia.com/api/fiidiiTradeReact"
DERIVATIVES_OI_BASE_URL = "https://archives.nseindia.com/content/nsccl/fao_participant_oi_{date_str}.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/",
    "X-Requested-With": "XMLHttpRequest"
}


def get_nse_session() -> requests.Session:
    """
    Initializes a session and loads the NSE homepage to establish cookies.
    """
    session = requests.Session()
    session.headers.update(HEADERS)
    try:
        response = session.get(BASE_URL, impersonate="chrome", timeout=10)
        response.raise_for_status()
    except Exception as e:
        print(f"Error initializing session with NSE website: {e}", file=sys.stderr)
        raise
    return session


def fetch_cash_market_flow(session: requests.Session) -> Optional[List[Dict]]:
    """
    Fetches the daily FII/DII cash market buy/sell values.
    """
    try:
        response = session.get(CASH_FLOW_URL, impersonate="chrome", timeout=12)
        if response.status_code in [401, 403]:
            session = get_nse_session()
            response = session.get(CASH_FLOW_URL, impersonate="chrome", timeout=12)

        if response.status_code != 200:
            print(f"Failed to fetch FII/DII cash flow data. Status: {response.status_code}", file=sys.stderr)
            return None

        return response.json()
    except Exception as e:
        print(f"Error fetching cash flow data: {e}", file=sys.stderr)
        return None


def fetch_derivatives_oi(session: requests.Session, date_str: str) -> Optional[pd.DataFrame]:
    """
    Fetches participant-wise open interest for the specified date string (DDMMYYYY).
    """
    url = DERIVATIVES_OI_BASE_URL.format(date_str=date_str)
    try:
        response = session.get(url, impersonate="chrome", timeout=12)
        if response.status_code != 200:
            # Archives may not require cookies, but we try with session headers
            return None

        # The CSV file has a title row on line 1, headers on line 2
        csv_text = response.text
        if not csv_text.strip():
            return None

        df = pd.read_csv(StringIO(csv_text), header=1)
        # Strip whitespaces from column names
        df.columns = [col.strip() for col in df.columns]
        return df
    except Exception as e:
        print(f"Error fetching derivatives participant-wise OI: {e}", file=sys.stderr)
        return None


def parse_date_formats(date_input: str) -> tuple:
    """
    Converts DD-MM-YYYY format into:
    - standard_date (datetime)
    - dd_mmm_yyyy (e.g. 05-Jun-2026)
    - ddmmyyyy (e.g. 05062026)
    """
    dt = datetime.strptime(date_input, "%d-%m-%Y")
    dd_mmm_yyyy = dt.strftime("%d-%b-%Y")
    ddmmyyyy = dt.strftime("%d%m%Y")
    return dt, dd_mmm_yyyy, ddmmyyyy


def log_cash_market_flow(data: List[Dict], file_path: str) -> None:
    """
    Saves or appends cash market flows to the target CSV file.
    """
    new_rows = []
    for item in data:
        new_rows.append({
            "Date": item.get("date"),
            "Category": item.get("category"),
            "Buy Value (Rs. Cr)": float(item.get("buyValue", 0.0)),
            "Sell Value (Rs. Cr)": float(item.get("sellValue", 0.0)),
            "Net Value (Rs. Cr)": float(item.get("netValue", 0.0)),
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    df_new = pd.DataFrame(new_rows)

    if os.path.exists(file_path):
        try:
            df_existing = pd.read_csv(file_path)
            # Remove matches to prevent duplication
            df_existing = df_existing[~((df_existing["Date"].isin(df_new["Date"])) & (df_existing["Category"].isin(df_new["Category"])))]
            df_final = pd.concat([df_existing, df_new], ignore_index=True)
            df_final.to_csv(file_path, index=False)
        except Exception as e:
            print(f"Error appending cash flow logs: {e}", file=sys.stderr)
    else:
        df_new.to_csv(file_path, index=False)


def log_derivatives_oi(df: pd.DataFrame, date_str: str, file_path: str) -> None:
    """
    Saves or appends parsed derivatives open interest to the target CSV file.
    """
    df_new = df.copy()
    # Insert Date column at the beginning
    df_new.insert(0, "Date", date_str)
    df_new["Timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if os.path.exists(file_path):
        try:
            df_existing = pd.read_csv(file_path)
            # Remove matches to prevent duplication
            df_existing = df_existing[~((df_existing["Date"] == date_str) & (df_existing["Client Type"].isin(df_new["Client Type"])))]
            df_final = pd.concat([df_existing, df_new], ignore_index=True)
            df_final.to_csv(file_path, index=False)
        except Exception as e:
            print(f"Error appending derivatives logs: {e}", file=sys.stderr)
    else:
        df_new.to_csv(file_path, index=False)


def display_dashboard(cash_data: Optional[List[Dict]], derivatives_df: Optional[pd.DataFrame], date_label: str) -> None:
    """
    Renders a clean text-based terminal dashboard displaying cash flows and derivatives statistics.
    """
    print("=" * 90)
    print(f"  NSE Institutional Activity Monitor | Date: {date_label}")
    print("=" * 90)

    if cash_data:
        print("\n  CASH MARKET FLOWS (Rs. Crores)")
        print("  " + "-" * 78)
        print(f"  {'Category':<15} | {'Buy Value':<15} | {'Sell Value':<15} | {'Net Value':<15}")
        print("  " + "-" * 78)
        for item in cash_data:
            net_val = float(item.get("netValue", 0.0))
            net_prefix = "+" if net_val > 0 else ""
            net_str = f"{net_prefix}{net_val:,.2f}"
            print(f"  {item.get('category'):<15} | {float(item.get('buyValue', 0)):<15,.2f} | {float(item.get('sellValue', 0)):<15,.2f} | {net_str:<15}")
        print("  " + "-" * 78)
    else:
        print("\n  Cash market flow data unavailable.")

    if derivatives_df is not None:
        print("\n  PARTICIPANT-WISE OPEN INTEREST (Number of Contracts)")
        print("  " + "-" * 86)
        print(f"  {'Client Type':<12} | {'Index Fut Long':<15} | {'Index Fut Short':<15} | {'Stock Fut Long':<15} | {'Stock Fut Short':<15}")
        print("  " + "-" * 86)

        # Filter out TOTAL row for general display, but keep it for ratios
        for _, row in derivatives_df.iterrows():
            client = row.get("Client Type")
            if client == "TOTAL":
                continue
            print(f"  {client:<12} | {int(row.get('Future Index Long', 0)):<15,} | {int(row.get('Future Index Short', 0)):<15,} | {int(row.get('Future Stock Long', 0)):<15,} | {int(row.get('Future Stock Short', 0)):<15,}")
        print("  " + "-" * 86)

        print("\n  DERIVATIVES RATIOS & ANALYSIS")
        print("  " + "-" * 78)
        print(f"  {'Client Type':<12} | {'Index Fut Net Long':<20} | {'Long-Short Ratio':<18} | {'Call-Put Net Long':<20}")
        print("  " + "-" * 78)

        for _, row in derivatives_df.iterrows():
            client = row.get("Client Type")
            if client == "TOTAL":
                continue
            
            # Future Index Calculations
            f_long = int(row.get("Future Index Long", 0))
            f_short = int(row.get("Future Index Short", 0))
            f_net = f_long - f_short
            f_net_str = f"+{f_net:,}" if f_net > 0 else f"{f_net:,}"
            f_ratio = f_long / f_short if f_short > 0 else float("inf")
            f_ratio_str = f"{f_ratio:.2f}" if f_ratio != float("inf") else "N/A"

            # Call/Put Calculations
            c_long = int(row.get("Option Index Call Long", 0))
            c_short = int(row.get("Option Index Call Short", 0))
            p_long = int(row.get("Option Index Put Long", 0))
            p_short = int(row.get("Option Index Put Short", 0))

            # Net long calls vs net long puts
            net_c = c_long - c_short
            net_p = p_long - p_short
            net_cp = net_c - net_p
            net_cp_str = f"+{net_cp:,}" if net_cp > 0 else f"{net_cp:,}"

            print(f"  {client:<12} | {f_net_str:<20} | {f_ratio_str:<18} | {net_cp_str:<20}")
        print("  " + "-" * 78)
    else:
        print("\n  Derivatives participant-wise OI data unavailable for this date.")

    print("=" * 90)


def display_history(cash_file: str) -> None:
    """
    Displays a historical table of FII/DII net cash flows.
    """
    if not os.path.exists(cash_file):
        print("No historical logs found to show history.")
        return

    try:
        df = pd.read_csv(cash_file)
        if df.empty:
            return

        # Pivot to align FII and DII net values side by side per date
        df_pivot = df.pivot(index="Date", columns="Category", values="Net Value (Rs. Cr)").reset_index()
        # Sort by Date descending
        df_pivot["Parsed_Date"] = pd.to_datetime(df_pivot["Date"], format="%d-%b-%Y", errors="coerce")
        df_pivot = df_pivot.dropna(subset=["Parsed_Date"]).sort_values("Parsed_Date", ascending=False).head(10)

        print("\n  HISTORICAL NET FLOWS (Rs. Crores) - Last 10 Sessions")
        print("  " + "-" * 55)
        print(f"  {'Date':<15} | {'DII Net Flow':<16} | {'FII Net Flow':<16}")
        print("  " + "-" * 55)
        for _, row in df_pivot.iterrows():
            dii = row.get("DII", 0.0)
            fii = row.get("FII/FPI", 0.0)
            dii_str = f"+{dii:,.2f}" if dii > 0 else f"{dii:,.2f}"
            fii_str = f"+{fii:,.2f}" if fii > 0 else f"{fii:,.2f}"
            print(f"  {row.get('Date'):<15} | {dii_str:<16} | {fii_str:<16}")
        print("  " + "-" * 55)
    except Exception as e:
        print(f"Error parsing history: {e}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Fetch and monitor FII/DII daily cash and derivatives activity.")
    parser.add_argument("-d", "--date", help="Target date in DD-MM-YYYY format (defaults to latest available cash market date)")
    parser.add_argument("--output-cash", default="fii_dii_cash.csv", help="CSV file path to save/append Cash Market activity logs")
    parser.add_argument("--output-derivatives", default="fii_dii_derivatives.csv", help="CSV file path to save/append Derivatives OI logs")
    parser.add_argument("--history", action="store_true", help="Display net cash flow logs from historical CSV")

    args = parser.parse_args()

    print("Initializing connection to NSE...")
    try:
        session = get_nse_session()
    except Exception:
        sys.exit(1)

    cash_data = None
    derivatives_df = None
    date_label = ""
    derivatives_date_str = ""

    if args.date:
        # User specified a date
        try:
            _, dd_mmm_yyyy, ddmmyyyy = parse_date_formats(args.date)
            date_label = dd_mmm_yyyy
            derivatives_date_str = ddmmyyyy
            print(f"Fetching derivatives OI for requested date: {date_label}...")
            derivatives_df = fetch_derivatives_oi(session, ddmmyyyy)
        except ValueError:
            print("Error: Date must be in DD-MM-YYYY format.", file=sys.stderr)
            sys.exit(1)
    else:
        # Default mode: Fetch latest cash market flow
        print("Fetching latest FII/DII cash market flows...")
        cash_data = fetch_cash_market_flow(session)
        if cash_data:
            # Get date from latest cash response
            latest_date_str = cash_data[0].get("date")
            date_label = latest_date_str
            try:
                # Convert '05-Jun-2026' format to '05062026'
                dt = datetime.strptime(latest_date_str, "%d-%b-%Y")
                derivatives_date_str = dt.strftime("%d%m%Y")
                print(f"Fetching derivatives OI for latest cash date: {date_label}...")
                derivatives_df = fetch_derivatives_oi(session, derivatives_date_str)
            except ValueError:
                pass
        else:
            print("Warning: Could not determine latest date from cash market response. Using current system date.")
            dt = datetime.now()
            date_label = dt.strftime("%d-%b-%Y")
            derivatives_date_str = dt.strftime("%d%m%Y")
            derivatives_df = fetch_derivatives_oi(session, derivatives_date_str)

    # Display Dashboard
    display_dashboard(cash_data, derivatives_df, date_label)

    # Logging data
    if cash_data and args.output_cash:
        log_cash_market_flow(cash_data, args.output_cash)
        print(f"Logged cash market flows to: {args.output_cash}")

    if derivatives_df is not None and args.output_derivatives:
        log_derivatives_oi(derivatives_df, date_label, args.output_derivatives)
        print(f"Logged derivatives OI to: {args.output_derivatives}")

    # Display History
    if args.history:
        display_history(args.output_cash)


if __name__ == "__main__":
    main()
