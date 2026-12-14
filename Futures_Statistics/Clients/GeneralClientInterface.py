from abc import ABC, abstractmethod
from typing import Union, Literal, List, Dict
from ClientReturnTypes import BASIC_RESPONSE
class ClientInterface(ABC):
    @abstractmethod
    def sign(self, timestamp: str, param_string: str) -> str:
        pass

    @abstractmethod
    def call(self, method: Union[Literal["GET"], Literal["POST"], Literal["PUT"], Literal["DELETE"]], router: str, *args, **kwargs) -> dict:
        pass

    @abstractmethod
    def check_open_positions(self, coin: str) -> BASIC_RESPONSE:
        pass

    @abstractmethod
    def open_market(self, coin: str, leverage: int, vol: float, side: str = 'LONG', openType: str = 'Cross', position_mode: str = 'Hedge') -> BASIC_RESPONSE:
        pass

    @abstractmethod
    def close_market_by_volume(self, coin: str, vol: float, side: str = 'LONG', position_mode: str = 'Hedge', positionId: Union[int, None] = None, openType: str = 'Cross') -> BASIC_RESPONSE:
        pass

    @abstractmethod
    def close_whole_position_market(self, coin: str, side: str = 'LONG', position_mode: str = 'Hedge', positionId: Union[int, None] = None, openType: str = 'Cross') -> BASIC_RESPONSE:
        pass

    @abstractmethod
    def last_order(self, symbol: Union[str, None] = None, states: Union[str, None] = None, category: Union[int, None] = None, start_time: Union[int, None] = None, end_time: Union[int, None] = None, side: Union[int, None] = None, page_num: int = 1, page_size: int = 20) -> BASIC_RESPONSE:
        pass

    @abstractmethod
    def history_orders(self, symbol: Union[str, None] = None, states: Union[str, None] = None, category: Union[int, None] = None, start_time: Union[int, None] = None, end_time: Union[int, None] = None, side: Union[int, None] = None, page_num: int = 1, page_size: int = 20) -> List[Dict]:
        pass

    @abstractmethod
    def ANHUSE_last_orders(self, positionId: int, symbol: Union[str, None] = None, states: Union[str, None] = None, category: Union[int, None] = None, start_time: Union[int, None] = None, end_time: Union[int, None] = None, side: Union[int, None] = None, page_num_set_more_than_one_to_see_more_than_20_orders: int = 1, orders_to_fetch_till_20: int = 5) -> BASIC_RESPONSE:
        pass

    @abstractmethod
    def get_future_price(self, symbol: str) -> float:
        pass

    @abstractmethod
    def last_position(self, symbol: Union[str, None] = None, type: Union[int, None] = None, page_num: int = 1, page_size: int = 20) -> BASIC_RESPONSE:
        pass

    @abstractmethod
    def last_n_positions(self, n: int, symbol: Union[str, None] = None, type: Union[int, None] = None, page_num: int = 1, page_size: int = 20) -> BASIC_RESPONSE:
        pass

    @abstractmethod
    def see_wallet(self) -> dict:
        pass

    @abstractmethod
    def see_wallet_on_symbol(self, symbol: str) -> dict:
        pass

    @abstractmethod
    def get_leverage(self, symbol: str) -> float:
        pass

    @abstractmethod
    def set_leverage(self, symbol: str, lev: float) -> dict:
        pass

    @abstractmethod
    def change_risk_level(self) -> dict:
        pass

    @abstractmethod
    def orderbook(self, symbol: str, limit: int) -> dict:
        pass