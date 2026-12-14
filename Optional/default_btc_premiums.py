import numpy as np

DEFAULT_BTC_PREMIUMS_STRANGLE = {
    '1day': {'1%': 1.66, '2%': 1, '3%': 0.6, '4%': 0.6, '5%':0.35, '6%':0.18, '7%':0.14, '10%':0.04, '15%':0.03, '20%':0, '25%': 0, '30%':0},
    '2day': {'1%': 2.3, '2%': 1.55, '3%': 1.27, '4%': 0.84, '5%':0.67, '6%':0.35, '7%':0.29, '10%':0.23, '15%':0.2, '20%':0.2, '25%': 0.2, '30%':0.2},
    '3day': {'1%': 2.45, '2%': 1.7, '3%': 1.15, '4%': 1.15, '5%':0.76, '6%':0.41, '7%':0.33, '10%':0.27, '15%':0.24, '20%':0.24, '25%': 0.24, '30%':0.24},
    '8day': {'1%': 5.03, '2%': 3.52, '3%': 3.52, '4%': 2.19, '5%':2.19, '6%':1.31, '7%':1.31, '10%':0.48, '15%':0.36, '20%':0.15, '25%': 0.08, '30%':0.05},
    '15day': {'1%': 6.15, '2%': 5.19, '3%':5.19, '4%': 4.01, '5%': 3.65, '6%': 2.77, '7%': 2.5, '10%': 1.31, '15%': 0.86, '20%': 0.7, '25%': 0.65, '30%':0.6},
    '43day': {'1%': 11.97, '2%': 10.34, '3%':10.34, '4%': 8.48, '5%':8.48, '6%':6.91, '7%':6.91, '10%':4.85, '15%':3.81, '20%':2.05, '25%': 1.21, '30%':0.75},
    '71d': {'1%': 15.43, '2%': 13.78, '3%':13.78, '4%': 11.81, '5%':11.81, '6%':10.09, '7%':10.09, '10%':7.69, '15%':6.43, '20%':4.0, '25%': 3.09, '30%':1.96},
}

import pandas as pd


def strangle_costs(csv_path, spot, pcts):
    df = pd.read_csv(csv_path)

    # Replace '-' with NaN and convert numeric columns
    for col in ['Bid','Ask','Mark']:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    # Extract strike/type
    df['Strike'] = df['Instrument'].str.split('-').str[2].astype(float)
    df['Type'] = df['Instrument'].str.split('-').str[3]

    results = {}
    for pct in pcts:
        call_strike = spot * (1 + pct/100)
        put_strike  = spot * (1 - pct/100)

        call_row = df[df['Type']=='C'].iloc[(df[df['Type']=='C']['Strike']-call_strike).abs().argsort()[:1]]
        put_row  = df[df['Type']=='P'].iloc[(df[df['Type']=='P']['Strike']-put_strike).abs().argsort()[:1]]

        # Use .values[0] and handle NaN
        call_bid, call_ask, call_mark = [float(x) if not np.isnan(x) else 0.0 for x in
                                         [call_row['Bid'].values[0], call_row['Ask'].values[0], call_row['Mark'].values[0]]]
        put_bid,  put_ask,  put_mark  = [float(x) if not np.isnan(x) else 0.0 for x in
                                         [put_row['Bid'].values[0], put_row['Ask'].values[0], put_row['Mark'].values[0]]]

        buy_cost  = call_ask + put_ask
        sell_cost = call_bid + put_bid
        mark_cost = call_mark + put_mark

        results[f"{pct}% strangle"] = {
            "CallStrike": int(call_row['Strike'].values[0]),
            "PutStrike": int(put_row['Strike'].values[0]),
            "BuyCost (BTC)": round(buy_cost, 4),
            "SellCost (BTC)": round(sell_cost, 4),
            "MarkCost (BTC)": round(mark_cost, 4),
            "Premium % of Notional": round(mark_cost * 100, 2)
        }
    return results


def get_premium_from_stored_examples(days:int, pct:float):
    if f'{days}day' not in DEFAULT_BTC_PREMIUMS_STRANGLE:
        return None
    if f'{pct}%' not in DEFAULT_BTC_PREMIUMS_STRANGLE[f'{days}day']:
        return None
    return DEFAULT_BTC_PREMIUMS_STRANGLE[f'{days}day'][f'{pct}%']

# Example usage:
# spot = 85900
# pcts = [1, 2, 3, 4, 5, 6, 7, 10, 15, 20, 25, 30]
# csv_path = "C:/Users/james/Downloads/BTC-25SEP26-export.csv"  # path to your CSV file
#
# premiums = strangle_costs(csv_path, spot, pcts)
# for k, v in premiums.items():
#     print(k, v)
