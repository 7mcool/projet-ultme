import sys, datetime as dt
print('python', sys.version)
try:
    import MetaTrader5 as mt5
    print('mt5_version', mt5.__version__)
    ok = mt5.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe')
    print('initialize', ok)
    print('last_error', mt5.last_error())
    print('terminal', mt5.terminal_info())
    print('account', mt5.account_info())
    for sym in ['EURUSDm','USDJPYm','XAUUSDm','BTCUSDm','EURUSD','XAUUSD']:
        info = mt5.symbol_info(sym)
        print('symbol', sym, 'info', bool(info))
        if info:
            mt5.symbol_select(sym, True)
            rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 5)
            print('rates', sym, None if rates is None else len(rates), mt5.last_error())
            if rates is not None and len(rates): print(rates[-1])
    mt5.shutdown()
except Exception as e:
    print('ERR', repr(e))