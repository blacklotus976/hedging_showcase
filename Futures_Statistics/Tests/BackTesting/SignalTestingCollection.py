



class ranged_trading_simulator():

    def time_trade(self, df, dir):
        if dir not in ['Long', 'Short']:
            raise ValueError("Direction must be either 'Long' or 'Short'")
        pnl = (df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0] * 100 if dir == 'Long' else (df['close'].iloc[0] - df['close'].iloc[-1]) / df['close'].iloc[0] * 100
        return pnl, len(df)

    def time_trade_with_stop_loss(self, df, dir, stop_loss):
        if stop_loss >=0:
            raise ValueError("Stop loss must be negative")
        if dir not in ['Long', 'Short']:
            raise ValueError("Direction must be either 'Long' or 'Short'")
        open_price = df['close'].iloc[0]
        df['pnls'] = (df['close'] - open_price) / open_price * 100 if dir == 'Long' else (open_price - df['close']) / open_price * 100
        pnls_list = df['pnls'].values.tolist()
        for x in pnls_list:
            if x <= stop_loss:
                return x, pnls_list.index(x)
        return pnls_list[-1], len(df) - 1

    def trade_with_target(self, df, dir, target):
        if target <=0:
            raise ValueError("Target must be positive")
        if dir not in ['Long', 'Short']:
            raise ValueError("Direction must be either 'Long' or 'Short'")
        open_price = df['close'].iloc[0]
        df['pnls'] = (df['close'] - open_price) / open_price * 100 if dir == 'Long' else (open_price - df['close']) / open_price * 100
        pnls_list = df['pnls'].values.tolist()
        for x in pnls_list:
            if x >= target:
                return x, pnls_list.index(x)
        return pnls_list[-1], len(df) - 1

    def trade_with_target_and_stoploss(self, df, dir, target, stop_loss):
        if target <=0:
            raise ValueError("Target must be positive")
        if stop_loss >=0:
            raise ValueError("Stop loss must be negative")
        if dir not in ['Long', 'Short']:
            raise ValueError("Direction must be either 'Long' or 'Short'")
        open_price = df['close'].iloc[0]
        df['pnls'] = (df['close'] - open_price) / open_price * 100 if dir == 'Long' else (open_price - df['close']) / open_price * 100
        pnls_list = df['pnls'].values.tolist()
        for x in pnls_list:
            if x >= target or x <= stop_loss:
                return x, pnls_list.index(x)
        return pnls_list[-1], len(df) - 1

    def trade_with_trailing_stoploss(self, df, dir, stop_losses, takeouts):
        for stoploss in stop_losses:
            if stoploss >=0:
                raise ValueError("Stop loss must be negative")
        if sum(takeouts)!=100:
            raise ValueError("Takeouts must sum to 100")
        if dir not in ['Long', 'Short']:
            raise ValueError("Direction must be either 'Long' or 'Short'")
        open_price = df['close'].iloc[0]
        df['pnls'] = (df['close'] - open_price) / open_price * 100 if dir == 'Long' else (open_price - df['close']) / open_price * 100
        pnls_list = df['pnls'].values.tolist()
        trading_amount = 100
        stoplosses_checked = [False] * len(stop_losses)
        remaining_amount = trading_amount
        total_pnl = 0
        for x in pnls_list:
            for i,sl in enumerate(stop_losses):
                if x < sl and not stoplosses_checked[i]:
                    stoplosses_checked[i] = True
                    remaining_amount = remaining_amount - takeouts[i]*trading_amount/100
                    total_pnl += x*takeouts[i]/100
                    if i == len(stop_losses) - 1:
                        return total_pnl, pnls_list.index(x)
        total_pnl += x*remaining_amount/100
        return total_pnl, len(df) - 1

    def trade_with_trailing_stoploss_and_target(self, df, dir, stop_losses, takeouts, target):
        if target <=0:
            raise ValueError("Target must be positive")
        for stoploss in stop_losses:
            if stoploss >=0:
                raise ValueError("Stop loss must be negative")
        if sum(takeouts)!=100:
            raise ValueError("Takeouts must sum to 100")
        if dir not in ['Long', 'Short']:
            raise ValueError("Direction must be either 'Long' or 'Short'")
        open_price = df['close'].iloc[0]
        df['pnls'] = (df['close'] - open_price) / open_price * 100 if dir == 'Long' else (open_price - df['close']) / open_price * 100
        pnls_list = df['pnls'].values.tolist()
        trading_amount = 100
        remaining_amount = trading_amount
        stoplosses_checked = [False] * len(stop_losses)
        total_pnl = 0
        for x in pnls_list:
            if x > target:
                total_pnl += x * remaining_amount / 100
                return total_pnl, pnls_list.index(x)
            for i, sl in enumerate(stop_losses):
                if x < sl and not stoplosses_checked[i]:
                    stoplosses_checked[i] = True
                    remaining_amount = remaining_amount - takeouts[i] * trading_amount / 100
                    total_pnl += x * takeouts[i] / 100
                    if i == len(stop_losses) - 1:
                        return total_pnl, pnls_list.index(x)
        total_pnl += x * remaining_amount / 100
        return total_pnl, len(df) - 1

    def trade_with_targets(self, df, dir, targets, takeouts):
        for target in targets-['moon']:
            if target <=0:
                raise ValueError("Target must be positive")
        if sum(takeouts)!=100:
            raise ValueError("Takeouts must sum to 100")
        if dir not in ['Long', 'Short']:
            raise ValueError("Direction must be either 'Long' or 'Short'")
        open_price = df['close'].iloc[0]
        df['pnls'] = (df['close'] - open_price) / open_price * 100 if dir == 'Long' else (open_price - df['close']) / open_price * 100
        pnls_list = df['pnls'].values.tolist()
        trading_amount = 100
        targets_checked = [False] * len(targets)
        remaining_amount = trading_amount
        total_pnl = 0
        for x in pnls_list:
            if x < 0 and any(targets_checked):
                return total_pnl+ x * remaining_amount / 100, pnls_list.index(x)
            for i,target in enumerate(targets):
                if x > target and not targets_checked[i]:
                    targets_checked[i] = True
                    remaining_amount = remaining_amount - takeouts[i]*trading_amount/100
                    total_pnl += x*takeouts[i]/100
                    if i == len(targets) - 1:
                        if targets[i] != 'moon':
                            return total_pnl, pnls_list.index(x)
        total_pnl += x*remaining_amount/100
        return total_pnl, len(df) - 1


    #TODO: ADD A CLOSES UNDER PREVIOUS TARGET
    def trade_with_targets_and_stoploss(self, df, dir, targets, takeouts, stoploss, debug_statements=False):

        copy_targets = [target for target in targets if target != 'moon']
        if type(copy_targets) == int or type(copy_targets) == float:
            copy_targets = [copy_targets]
        if stoploss>=0:
            raise ValueError("Stop loss must be negative")
        try:
            for target in copy_targets:
                if target <=0:
                    raise ValueError("Target must be positive")
        except Exception as e:
            raise ValueError(f'{e} -> targets: {copy_targets}, {targets}')
        if sum(takeouts)!=100:
            raise ValueError("Takeouts must sum to 100")
        if dir not in ['Long', 'Short']:
            raise ValueError("Direction must be either 'Long' or 'Short'")
        open_price = df['close'].iloc[0]
        df['pnls'] = (df['close'] - open_price) / open_price * 100 if dir == 'Long' else (open_price - df['close']) / open_price * 100
        pnls_list = df['pnls'].values.tolist()
        trading_amount = 100
        targets_checked = [False] * len(targets)
        remaining_amount = trading_amount
        total_pnl = 0
        for id, x in enumerate(pnls_list):
            if x < 0 and any(targets_checked):
                return total_pnl+ x * remaining_amount / 100, id, 'returns to open after target'
            if x < stoploss:
                return x * remaining_amount / 100, id, 'stop-loss'
            for i,target in enumerate(targets):
                if target!='moon' and x > target and not targets_checked[i]:
                    targets_checked[i] = True
                    remaining_amount = remaining_amount - takeouts[i]*trading_amount/100
                    total_pnl += x*takeouts[i]/100
                    if i == len(targets) - 1:
                        if targets[i] != 'moon':
                            return total_pnl, id, f'reached final target'
        total_pnl += x*remaining_amount/100
        return total_pnl, len(df) - 1, 'time-out'

    def trade_with_targets_and_trailing_stoploss(self, df, dir, targets, target_takeouts, stoplosses, stoploss_takeouts):
        copy_targets = targets.remove('moon') if 'moon' in targets else targets
        if sum(target_takeouts)!=100:
            raise ValueError("Target takeouts must sum to 100")
        if sum(stoploss_takeouts)!=100:
            raise ValueError("Stoploss takeouts must sum to 100")
        try:
            for target in copy_targets:
                if target <=0:
                    raise ValueError("Target must be positive")
        except Exception as e:
            print(copy_targets,e)
            return 0,0
        for stoploss in stoplosses:
            if stoploss >=0:
                raise ValueError("Stop loss must be negative")
        if dir not in ['Long', 'Short']:
            raise ValueError("Direction must be either 'Long' or 'Short'")
        open_price = df['close'].iloc[0]
        df['pnls'] = (df['close'] - open_price) / open_price * 100 if dir == 'Long' else (open_price - df['close']) / open_price * 100
        pnls_list = df['pnls'].values.tolist()
        trading_amount = 100
        targets_checked = [False] * len(targets)
        stoplosses_checked = [False] * len(stoplosses)
        remaining_amount = trading_amount
        total_pnl = 0
        for x in pnls_list:
            if x < 0 and any(targets_checked):
                return total_pnl+ x * remaining_amount / 100, pnls_list.index(x)
            for i, sl in enumerate(stoplosses):
                if x < sl and not stoplosses_checked[i]:
                    stoplosses_checked[i] = True
                    remaining_amount = remaining_amount - stoploss_takeouts[i]*trading_amount/100
                    total_pnl += x*stoploss_takeouts[i]/100
                    if i == len(stoplosses) - 1:
                        return total_pnl, pnls_list.index(x)
            for i,target in enumerate(targets):
                if not targets_checked[i]:
                    if (type(target)==int or type(target)==float) and x > target:
                        targets_checked[i] = True
                        remaining_amount = remaining_amount - target_takeouts[i]*trading_amount/100
                        total_pnl += x*target_takeouts[i]/100
                        if i == len(targets) - 1:
                            if targets[i] != 'moon':
                                return total_pnl, pnls_list.index(x)
                    elif target == 'moon': continue

        total_pnl += x*remaining_amount/100
        return total_pnl, len(df) - 1



