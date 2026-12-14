import ccxt

# Initialize exchange
exchange = ccxt.mexc()  # Use the appropriate exchange


def get_order_book(symbol):
    order_book = exchange.fetch_order_book(symbol)
    return order_book


def find_best_price(symbol, desired_entry_price, desired_volume_usdt, side='buy'):
    order_book = get_order_book(symbol)
    bids = order_book['bids']
    asks = order_book['asks']

    total_cost = 0
    total_volume = 0
    best_price = None

    if side == 'buy':  # For long position entry
        for price, volume in asks:
            if price <= desired_entry_price:  # Look for prices less than or equal to desired entry
                volume_in_usdt = volume * price
                if total_cost + volume_in_usdt >= desired_volume_usdt:
                    remaining_volume = (desired_volume_usdt - total_cost) / price
                    total_volume += remaining_volume
                    total_cost += remaining_volume * price
                    best_price = price
                    break
                else:
                    total_cost += volume_in_usdt
                    total_volume += volume
            else:
                break
    elif side == 'sell':  # For short position entry
        for price, volume in bids:
            if price >= desired_entry_price:  # Look for prices greater than or equal to desired entry
                volume_in_usdt = volume * price
                if total_cost + volume_in_usdt >= desired_volume_usdt:
                    remaining_volume = (desired_volume_usdt - total_cost) / price
                    total_volume += remaining_volume
                    total_cost += remaining_volume * price
                    best_price = price
                    break
                else:
                    total_cost += volume_in_usdt
                    total_volume += volume
            else:
                break
    else:
        raise ValueError('Unsupported side')

    if best_price is None:
        best_price = desired_entry_price  # Default to desired entry price if no better option

    # Check for volatility and liquidity
    spread = order_book['asks'][0][0] - order_book['bids'][0][0]
    volatility = spread / order_book['asks'][0][0]
    liquidity = total_volume / (desired_volume_usdt / (total_cost / total_volume) if total_volume else 1)

    # Determine safety
    if volatility < 0.01 and liquidity > 1:  # Adjust these thresholds based on your strategy
        safety_advice = "Safe to enter at the best price found"
    else:
        safety_advice = "Not safe, use the desired price or find a better price"

    return best_price, total_volume, safety_advice


# Example usage
# symbol = 'AEVO/USDT'
# desired_entry_price = 0.337
# desired_volume_usdt = 4000
# side = 'buy'
#
# best_price, total_volume, safety_advice = find_best_price(symbol, desired_entry_price, desired_volume_usdt, side)
# print(f"Desired Price: {desired_entry_price}")
# print(f"Best Price to Enter: {best_price}")
# print(f"Total Volume Available: {total_volume}")
# print(f"Safety Advice: {safety_advice}")
