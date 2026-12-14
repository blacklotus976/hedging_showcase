from Futures_Statistics.secrets_config import SECRETS
import time
from datetime import datetime
from Futures_Statistics.Clients import bybit_Client_hosted as bybit_Client
import ccxt
import networkx as nx
import numpy as np
import matplotlib.pyplot as plt

exchange = ccxt.bybit()
def check_available_symbols():

    markets = exchange.load_markets()
    spot_symbols = [
        symbol for symbol in markets

        # if (
        #     markets[symbol]['spot'] and
        #     '/USDT' not in symbol and
        #     '/EUR' not in symbol and
        #     '/USDC' not in symbol and
        #     '/FDUSD' not in symbol and
        #     '/TUSD' not in symbol and
        #     '/USDS' not in symbol and
        #     '/BUSD' not in symbol
        # )
    ]
    # spot_symbols = [
    #     symbol.split(':')[0] for symbol in markets
    #     # Add any other conditions here, if needed
    # ]
    spot_symbols = [
        symbol for symbol in markets
        if ':' not in symbol  # Exclude symbols with a colon
        # Add any other conditions here, if needed
    ]
    print(f"Available Spot Trading Pairs on {str(exchange)}: {len(spot_symbols)}")
    return spot_symbols

def prioritize_pairs(symbols, top_n=50):
    currency_count = {}
    for symbol in symbols:
        base, quote = symbol.split('/')
        currency_count[base] = currency_count.get(base, 0) + 1
        currency_count[quote] = currency_count.get(quote, 0) + 1

    # Sort pairs by how often their currencies appear
    symbols.sort(key=lambda x: (currency_count[x.split('/')[0]] + currency_count[x.split('/')[1]]), reverse=True)

    # Select the top `top_n` most interconnected pairs
    top_symbols = symbols[:top_n]
    print(f"Using top {top_n} most interconnected symbols: {symbols}\n")
    return top_symbols


# Function to fetch the latest prices from Binance
def fetch_latest_prices(exchange, symbols):
    prices = {}
    for symbol in symbols:
        try:
            ticker = exchange.fetch_ticker(symbol)
            prices[symbol] = ticker['last']
        except Exception as e:
            print(f"Could not fetch data for {symbol}: {e}")
    return prices


# Function to create a graph from current prices
def create_graph_from_prices(prices):
    graph = nx.DiGraph()

    for symbol, price in prices.items():
        if price is not None:  # Check if the price is valid
            base, quote = symbol.split('/')
            try:
                log_price = -np.log(price)  # Use negative log to convert prices to weights
                graph.add_edge(base, quote, weight=log_price)
            except ValueError:
                print(f"Skipping {symbol} due to invalid price for logarithm: {price}")
        else:
            print(f"Skipping {symbol} due to None price.")
    #print(f"used {len(graph.nodes)} coins")
    return graph


# Function to check for arbitrage using Bellman-Ford
def check_arbitrage(graph):
    arbitrage_paths = []
    nodes = list(graph.nodes)

    for source in nodes:
        dist = {node: float('inf') for node in graph.nodes}
        pred = {node: None for node in graph.nodes}
        dist[source] = 0

        # Relax edges up to |V|-1 times
        for _ in range(len(graph.nodes) - 1):
            for u, v, data in graph.edges(data=True):
                weight = data['weight']
                if dist[u] + weight < dist[v]:
                    dist[v] = dist[u] + weight
                    pred[v] = u

        # Check for negative weight cycles
        for u, v, data in graph.edges(data=True):
            if dist[u] + data['weight'] < dist[v]:
                path = []
                current = v
                while True:
                    path.append(current)
                    current = pred[current]
                    if current == v or current in path:
                        path.append(v)
                        path.reverse()
                        arbitrage_paths.append(path)
                        break

    return arbitrage_paths


# Function to calculate PnL for the path
def calculate_pnl(graph, path):
    pnl = 1
    for i in range(len(path) - 1):
        u = path[i]
        v = path[i + 1]
        weight = graph[u][v]['weight']
        pnl *= np.exp(-weight)
    return (pnl - 1) * 100  # Return PnL as a percentage


# Function to draw the graph
def draw_graph(graph):
    plt.figure(figsize=(12, 8))
    pos = nx.spring_layout(graph)
    nx.draw(graph, pos, with_labels=True, node_color='lightblue', font_size=10, font_weight='bold', arrowsize=20)
    labels = nx.get_edge_attributes(graph, 'weight')
    nx.draw_networkx_edge_labels(graph, pos, edge_labels={k: f'{-v:.4f}' for k, v in labels.items()})
    plt.title("Current Arbitrage Opportunity Graph")
    plt.show()


# Example usage
def main():


    # List of available trading pairs
    # symbols = [
    #     "ETH/BTC", "LTC/BTC", "BNB/BTC", "NEO/BTC", "QTUM/ETH", "EOS/ETH", "SNT/ETH", "BNT/ETH",
    #     "BCC/BTC", "GAS/BTC", "BNB/ETH", "HSR/BTC", "OAX/ETH", "DNT/ETH", "MCO/ETH", "ICN/ETH",
    #     "MCO/BTC", "WTC/BTC", "WTC/ETH", "LRC/BTC", "LRC/ETH", "QTUM/BTC", "YOYOW/BTC", "OMG/BTC",
    #     "OMG/ETH", "ZRX/BTC", "ZRX/ETH", "STRAT/BTC", "STRAT/ETH", "SNGLS/BTC", "SNGLS/ETH",
    #     "BQX/BTC", "BQX/ETH", "KNC/BTC", "KNC/ETH", "FUN/BTC", "FUN/ETH", "SNM/BTC", "SNM/ETH",
    #     "NEO/ETH", "IOTA/BTC", "IOTA/ETH", "LINK/BTC", "LINK/ETH", "XVG/BTC", "XVG/ETH", "SALT/BTC",
    #     "SALT/ETH", "MDA/BTC", "MDA/ETH", "MTL/BTC", "MTL/ETH", "SUB/BTC", "SUB/ETH", "EOS/BTC",
    #     "SNT/BTC", "ETC/ETH", "ETC/BTC", "MTH/BTC", "MTH/ETH", "ENG/BTC", "ENG/ETH", "DNT/BTC",
    #     "ZEC/BTC", "ZEC/ETH", "BNT/BTC", "AST/BTC", "AST/ETH", "DASH/BTC", "DASH/ETH", "OAX/BTC",
    #     "ICN/BTC", "BTG/BTC", "BTG/ETH", "EVX/BTC", "EVX/ETH", "REQ/BTC", "REQ/ETH", "VIB/BTC",
    #     "VIB/ETH", "HSR/ETH", "TRX/BTC", "TRX/ETH", "POWR/BTC", "POWR/ETH", "ARK/BTC", "ARK/ETH",
    #     "YOYOW/ETH", "XRP/BTC", "XRP/ETH", "MOD/BTC", "MOD/ETH", "ENJ/BTC", "ENJ/ETH", "STORJ/BTC",
    #     "STORJ/ETH", "VEN/BNB", "YOYOW/BNB", "POWR/BNB", "VEN/BTC", "VEN/ETH", "KMD/BTC", "KMD/ETH",
    #     "NULS/BNB", "RCN/BTC", "RCN/ETH", "RCN/BNB", "NULS/BTC", "NULS/ETH", "RDN/BTC", "RDN/ETH",
    #     "RDN/BNB", "XMR/BTC", "XMR/ETH", "DLT/BNB", "WTC/BNB", "DLT/BTC", "DLT/ETH", "AMB/BTC",
    #     "AMB/ETH", "AMB/BNB", "BCC/ETH", "BCC/BNB", "BAT/BTC", "BAT/ETH", "BAT/BNB", "BCPT/BTC",
    #     "BCPT/ETH", "BCPT/BNB", "ARN/BTC", "ARN/ETH", "GVT/BTC", "GVT/ETH", "CDT/BTC", "CDT/ETH",
    #     "GXS/BTC", "GXS/ETH", "NEO/BNB", "POE/BTC", "POE/ETH", "QSP/BTC", "QSP/ETH", "QSP/BNB",
    #     "BTS/BTC", "BTS/ETH", "BTS/BNB", "XZC/BTC", "XZC/ETH", "XZC/BNB", "LSK/BTC", "LSK/ETH",
    #     "LSK/BNB", "TNT/BTC", "TNT/ETH", "FUEL/BTC", "FUEL/ETH", "MANA/BTC", "MANA/ETH"
    # ]

    symbols = check_available_symbols()  # Get all available symbols
    prioritized_symbols = prioritize_pairs(symbols)  # Prioritize the pairs
    print(f"gonna use {len(prioritized_symbols)} symbols")
    # Fetch the latest prices
    prices = fetch_latest_prices(exchange, prioritized_symbols)

    if not prices:
        print("No prices fetched. Exiting...")
        return

    # Create the graph from the current prices
    graph = create_graph_from_prices(prices)

    # Check for arbitrage opportunities
    arbitrage_paths = check_arbitrage(graph)

    # Output results
    if arbitrage_paths:
        print("Arbitrage paths found:")
        for path in arbitrage_paths:
            pnl = calculate_pnl(graph, path)
            print(f'Path: {" -> ".join(path)}, PnL: {pnl:.2f}%')
    else:
        print("No arbitrage opportunities found.")

    # Draw the graph
    draw_graph(graph)


def backTest(start_date):
    # Initialize the exchange


    # Define the spot trading pairs (50 best pairs)
    # symbols = [
    #     'ETH/BTC', 'BNB/BTC', 'BNB/ETH', 'XRP/BTC', 'XRP/ETH',
    #     'LTC/BTC', 'EOS/ETH', 'LTC/ETH', 'EOS/BTC', 'LINK/BTC',
    #     'LINK/ETH', 'TRX/BTC', 'TRX/ETH', 'XMR/BTC', 'XMR/ETH',
    #     'ZEC/BTC', 'ZEC/ETH', 'ETC/BTC', 'ETC/ETH', 'NEO/BTC',
    #     'NEO/ETH', 'QTUM/BTC', 'QTUM/ETH', 'IOTA/BTC', 'IOTA/ETH',
    #     'ADA/BTC', 'ADA/ETH', 'XLM/BTC', 'XLM/ETH', 'DOGE/BTC',
    #     'DOGE/ETH', 'VET/BTC', 'VET/ETH', 'MKR/BTC', 'MKR/ETH',
    #     'ZRX/BTC', 'ZRX/ETH', 'DASH/BTC', 'DASH/ETH', 'OMG/BTC',
    #     'OMG/ETH', 'BAT/BTC', 'BAT/ETH', 'SNX/BTC', 'SNX/ETH',
    #     'SUSHI/BTC', 'SUSHI/ETH', 'UNI/BTC', 'UNI/ETH', 'COMP/BTC'
    # ]

    symbols = check_available_symbols()  # Get all available symbols
    prioritized_symbols = prioritize_pairs(symbols)  # Prioritize the pairs
    print(f"gonna use {len(prioritized_symbols)} symbols")

    # Convert start_date to timestamp
    since = exchange.parse8601(start_date)
    until = exchange.parse8601(datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))

    # Fetch historical data for all pairs at once
    ohlcv_data = {}
    valid_symbols = []
    for symbol in prioritized_symbols:
        print(f"Fetching data for {symbol}...")
        data = exchange.fetch_ohlcv(symbol, timeframe='1h', since=since, limit=1000)
        if data:  # Check if the data is not empty
            ohlcv_data[symbol] = data
            valid_symbols.append(symbol)
        else:
            print(f"No data for {symbol}. Skipping...")
        time.sleep(exchange.rateLimit / 1000)  # Be polite and avoid rate limits

    # Parse the data and perform the backtest
    current_time = since
    while current_time < until:
        prices_at_time = {}
        for symbol in valid_symbols:
            # Find the closest time to current_time
            closest_time_index = min(range(len(ohlcv_data[symbol])),
                                     key=lambda i: abs(ohlcv_data[symbol][i][0] - current_time))
            prices_at_time[symbol] = ohlcv_data[symbol][closest_time_index][4]  # Use the close price

        # Call the create_graph_from_prices and check_arbitrage functions
        graph = create_graph_from_prices(prices_at_time)
        arbitrage_paths = check_arbitrage(graph)

        # Display results
        #print(f"\nAt {datetime.utcfromtimestamp(current_time / 1000).strftime('%Y-%m-%d %H:%M:%S')} UTC")
        if arbitrage_paths:
            for path, pnl in arbitrage_paths:
                print(f"Arbitrage Opportunity: Path - {path}, PNL - {pnl:.2f}%")
        else:
            #print("No arbitrage opportunity found.")
            continue

        # Move to the next hour
        current_time += 3600 * 1000  # 3600 seconds in an hour, convert to milliseconds


def liveTest(api, duration_hours):
    counts = 0
    # Initialize the exchange


    # Define the spot trading pairs (50 best pairs)
    # symbols = [
    #     'ETH/BTC', 'BNB/BTC', 'BNB/ETH', 'XRP/BTC', 'XRP/ETH',
    #     'LTC/BTC', 'EOS/ETH', 'LTC/ETH', 'EOS/BTC', 'LINK/BTC',
    #     'LINK/ETH', 'TRX/BTC', 'TRX/ETH', 'XMR/BTC', 'XMR/ETH',
    #     'ZEC/BTC', 'ZEC/ETH', 'ETC/BTC', 'ETC/ETH', 'NEO/BTC',
    #     'NEO/ETH', 'QTUM/BTC', 'QTUM/ETH', 'IOTA/BTC', 'IOTA/ETH',
    #     'ADA/BTC', 'ADA/ETH', 'XLM/BTC', 'XLM/ETH', 'DOGE/BTC',
    #     'DOGE/ETH', 'VET/BTC', 'VET/ETH', 'MKR/BTC', 'MKR/ETH',
    #     'ZRX/BTC', 'ZRX/ETH', 'DASH/BTC', 'DASH/ETH', 'OMG/BTC',
    #     'OMG/ETH', 'BAT/BTC', 'BAT/ETH', 'SNX/BTC', 'SNX/ETH',
    #     'SUSHI/BTC', 'SUSHI/ETH', 'UNI/BTC', 'UNI/ETH', 'COMP/BTC'
    # ]

    symbols = check_available_symbols()  # Get all available symbols
    prioritized_symbols = prioritize_pairs(symbols)  # Prioritize the pairs
    print(f"gonna use {len(prioritized_symbols)} symbols")

    # Convert start_date to timestamp

    while time.time() - duration_hours * 60*60>0:
        time.sleep(20)
        # Fetch historical data for all pairs at once
        price_data = {}
        valid_symbols = []
        for symbol in prioritized_symbols:
            symbol1 = symbol.replace('/', '')
            #print(f"Fetching data for {symbol}...")
            try:
                price = float(api.get_spot_price(symbol1))

            except Exception as e:
                time.sleep(10)
                continue
            if price:  # Check if the data is not empty
                price_data[symbol] = price
                valid_symbols.append(symbol)
            # else:
            #     print(f"No data for {symbol}. Skipping...")
            time.sleep(0.5)  # Be polite and avoid rate limits

        counts += 1

        if counts % 10 == 0:
            print(f"checked another 10 opportunities, total till now : {counts}")
        graph = create_graph_from_prices(price_data)
        arbitrage_paths = check_arbitrage(graph)
        if counts == 1:
            print("showing example graph")
            draw_graph(graph)

        # Display results
        #print(f"\nAt {datetime.utcfromtimestamp(current_time / 1000).strftime('%Y-%m-%d %H:%M:%S')} UTC")
        if arbitrage_paths:
            for path, pnl in arbitrage_paths:
                print(f"Arbitrage Opportunity: Path - {path}, PNL - {pnl:.2f}%")
        else:
            #print("No arbitrage opportunity found.")
            continue



if __name__ == '__main__':
    bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"],
                                         api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])

    # main()
    backTest('2024-01-01T00:00:00Z')
    # liveTest(bybit_api, 10)
