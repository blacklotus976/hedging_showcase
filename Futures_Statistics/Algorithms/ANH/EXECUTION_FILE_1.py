from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Algorithms.ANH.ANH import ANH
from Futures_Statistics.Clients import MXC_Client

print("Spyros wallet:")
service = ANH(fees=0)
api = MXC_Client.mexcClient(api_key=MXC_Client.api_key_spyrops, secret_key=MXC_Client.secret_key_spyrops,
                            webToken=SECRETS["MEXC_WEB_TOKEN_2"])
# '960450', 'enh_static_5', '1538.880581522825', '1465.680581522825', '1830', '0.8009183505589207', '80.76502732240436', '36240.62295081967', 'APT/USDT', '(0.5, 0.75, 1.0, 4.75, 5.25)', '[10, 20, 30, 30, 10]', '/4'
try:
    service.ENH_static_5__after_3rd_target_EEA_is_enabled_REAL(coin='APT_USDT', api=api, duration_in_hours=8,
                                                               amount_to_trade=20, leverage=10,
                                                               targets=[1.0, 1.5, 3.0, 4.5, 5.0],
                                                               takeouts=[0, 40, 40, 0, 20], print_statements=True,
                                                               log_statements=False, log_database=False,
                                                               log_actions=True, tvp=4)
except Exception as e:
    print(f"Error: {e}")
    # todo: watch logger ACHTUNG
    api = MXC_Client.mexcClient(api_key=MXC_Client.api_key, secret_key=MXC_Client.secret_key,
                                webToken=SECRETS["MEXC_WEB_TOKEN_3"])
    response_long = api.close_whole_position_market(coin='APT_USDT', side='LONG')

    response_short = api.close_whole_position_market(coin='APT_USDT', side='SHORT')



