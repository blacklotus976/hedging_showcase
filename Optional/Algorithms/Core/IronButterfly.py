import warnings
from datetime import datetime

class IronButterfly:
    def __init__(self, contracts, target=None, stoploss=None, symbol='symbol', markPrice='markPrice', close_after_n: float='1', close_after_mode:str='week', timestamp_col='timestamp'):
        if len(contracts) != 4:
            raise ValueError("Iron Butterfly requires exactly 4 contracts.")

        self.contracts = contracts
        self.markPrice = markPrice
        self.symbol = symbol
        self.symbols = [c[self.symbol] for c in contracts]
        self.initial_prices = {c[self.symbol]: c[self.markPrice] for c in contracts}
        self.types = {c[self.symbol]: c[self.symbol].split('-')[-1].upper() for c in contracts}
        self.stored_pnls_over_time = []
        if target>0:
            self.target = target
        else:
            raise ValueError(f'Target provided({target} must be > 0...')
        if stoploss < 0:
            self.stoploss = stoploss
        else:
            raise ValueError(f'StopLoss provided({stoploss} must be < 0...')

        self.closed = False
        if close_after_mode not in ('minute', 'hour', 'day', 'week', 'month'):
            raise ValueError(f"Param close_after_mode must be in ['minute', 'hour', 'day', 'week', 'month'] ")
        else:
            self.can=close_after_n
            self.cam=close_after_mode

        self.timestamp_col = timestamp_col
        self._validate_timestamps({c[self.symbol]: c[self.timestamp_col] for c in contracts}, init_call=True)
        self._validate_structure()



    def _validate_timestamps(self, timestamps, init_call=False):
        if init_call:
            if not all(x == timestamps[0] for x in timestamps):
                warnings.warn(f'The contracts provided are placed in different timestamps [init call]')
                latest = timestamps[0]
                for x in timestamps[1:]:
                    if x >= latest:
                        latest = x
                self.open_time = latest
            else:
                self.open_time = timestamps[0]
        else:
            if not all(x == timestamps[0] for x in timestamps):
                warnings.warn(f'The contracts provided are placed in different timestamps [pnl check call] --CAUTION, gonna ignore this but it can affect the validity of simulation')
                latest = timestamps[0]
                for x in timestamps[1:]:
                    if x >= latest:
                        latest = x
                if latest > self.open_time:
                    return latest
                else:
                    raise ValueError(
                        f'The simulation encountered back-walk in timestamp column... -Terminating [THIS IS NOT ACCURATE SIMULATION]')
            else:
                if timestamps[0] > self.open_time:
                    return timestamps[0]
                else:
                    raise ValueError(f'The simulation encountered back-walk in timestamp column... -Terminating [THIS IS NOT ACCURATE SIMULATION]')


    def _validate_structure(self):
        underlyings = [s.split('-')[0] for s in self.symbols]
        if len(set(underlyings)) != 1:
            raise ValueError("All contracts must share the same underlying.")
        if list(self.types.values()).count('C') != 2 or list(self.types.values()).count('P') != 2:
            raise ValueError("Iron Butterfly must have 2 calls and 2 puts.")

    def calculate_pnl(self, current_quotes):
        if self.closed:
            return {"status": "closed", "final_pnl": self.stored_pnls_over_time[-1][1]}
        timestamp = self._validate_timestamps({q[self.symbol]: q[self.timestamp_col] for q in current_quotes})
        current_prices = {q[self.symbol]: q[self.markPrice] for q in current_quotes}
        if set(current_prices.keys()) != set(self.initial_prices.keys()):
            raise ValueError("Provided quotes do not match initial contracts.")

        # Calculate percentage PnLs
        pnls = {}
        for symbol in self.symbols:
            open_price = self.initial_prices[symbol]
            close_price = current_prices[symbol]
            raw_pnl = ((close_price - open_price) / open_price) * 100
            if self.types[symbol] == 'P':
                raw_pnl *= -1  # inverse for puts
            pnls[symbol] = raw_pnl

        total_pnl = sum(pnls.values())
        self.stored_pnls_over_time.append((timestamp, total_pnl))

        # Auto-close if thresholds breached
        if self.target is not None and total_pnl >= self.target:
            self.close()
        elif self.stoploss is not None and total_pnl <= self.stoploss:
            self.close()

        return {
            "timestamp": timestamp,
            "individual_pnls_percent": pnls,
            "total_pnl_percent": total_pnl
        }

    def close(self):
        self.closed = True
        final_pnl = self.stored_pnls_over_time[-1][1] if self.stored_pnls_over_time else 0
        return {"final_pnl_percent": final_pnl, "history": self.stored_pnls_over_time}
