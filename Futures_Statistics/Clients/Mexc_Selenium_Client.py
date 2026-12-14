import datetime

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time
class MXC_SeleniumResponse():
    def __init__(self, success, message, extra=None):
        self.success = success
        self.message = message
        self.extra = extra


class MXC_WEBSITE_USEFUL_ELEMENTS():
    FOR_POSITIONS = "Position_jump-symbol__my2ez"
    MARGIN_CSS_SELECTOR = "span.haveTip.Position_marginTip__2zzK1"
    POSITION_TYPE_CSS_SELECTOR = "Position_longShortText__hWD2M"
    LONG_BUTTON_CSS_SELECTOR = "button.ant-btn.ant-btn-default.component_longBtn__BBkFR"
    SHORT_BUTTON_CSS_SELECTOR = "button.ant-btn.ant-btn-default.component_shortBtn__s8HK4"
    FLASH_CLOSE_BUTTON_CSS_SELECTOR = "button.FastClose_flashCloseBtn__mz2O7"
    CLOSE_BUTTON_CSS_SELECTOR = "button.FastClose_closeBtn__ze4z7"
    METHOD_SELECTION_BOX_CSS_SELECTOR = "ant-select-selection-search-input"
    MARKET_OPTION_XPATH = "//div[contains(@class, 'ant-select-item-option-content') and text()='Market']"
    QUANTITY_SELECTION_BOX_CSS_SELECTOR = "ant-select-selection-search-input"




"""General Instructions
->The client requires all the buttons that the following functions use to be clearly visible with no interventions
->we usually firstly set the quantity before any other decisions just to look more random with no clues that we have programed everything
->continuation from above: so we will be able to press long/short button without needing any sleeps
"""

"""run in cmd the following --after '>' character--, of course modify the path file like needed --as it is on your computer"""
'''>"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\ChromeUserData"'''

"""Initializing Driver"""
# Initialize Chrome options
chrome_options = Options()
chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")  # Use the same port as in the remote debugging command
driver = webdriver.Chrome(options=chrome_options)

class MXC_SeleniumClient():
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def __init__(self, driver=driver, print_logs=False):
        self.driver = driver
        self.print_logs = print_logs
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-

    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    """TESTED AND WORKING 11.12.2024"""
    def reload_page(self, timeout=5):
        try:
            self.driver.refresh()
            time.sleep(timeout)
            print("Page reloaded successfully")
            return MXC_SeleniumResponse(True, "Page reloaded successfully")
        except Exception as e:
            print(f"Error reloading page: {e}")
            return MXC_SeleniumResponse(False, f"Selenium_Error: Error reloading page: {e}")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def get_open_positions_and_margins(self, coin):
        try:
            # Locate all position elements
            position_elements = self.driver.find_elements(By.CLASS_NAME, "Position_jump-symbol__my2ez")
            matching_positions = [elem for elem in position_elements if coin in elem.text]
            num_positions = len(matching_positions)

            # Locate all margin elements
            margin_elements = self.driver.find_elements(By.CSS_SELECTOR, "span.haveTip.Position_marginTip__2zzK1")
            margins = [elem.text.split('<br>')[0].replace('‎', '').strip() for elem in margin_elements]
            margins = [elem.split(' USDT')[0] for elem in margins]

            # Locate all position type elements (long/short)
            position_type_elements = self.driver.find_elements(By.CLASS_NAME, "Position_longShortText__hWD2M")
            position_types = [elem.text for elem in position_type_elements]

            if len(margins) != num_positions:
                return MXC_SeleniumResponse(False,
                                            "Selenium_Error::Mexc_Selenium_Client::get_open_positions_and_margins: Number of margin elements does not match number of positions")

            # Combine margin and position type information
            positions_info = []
            for i in range(num_positions):
                positions_info.append({
                    "margin": margins[i],
                    "type": position_types[i]
                })

            return MXC_SeleniumResponse(True, "Open positions and margins retrieved successfully",
                                        [num_positions, positions_info])

        except Exception as e:
            return MXC_SeleniumResponse(False,
                                        f"Selenium_Error::Mexc_Selenium_Client::get_open_positions_and_margins: {e}")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def assert_element_present(self, driver, by, value, timeout=10):
        try:
            WebDriverWait(driver, timeout).until(EC.presence_of_element_located((by, value)))
            return True
        except Exception as e:
            if self.print_logs: print(f"Element not found: {e}")
            return False
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def validate_chrome_connection(self, driver, test_url, test_selector):
        try:
            # Open the test URL
            driver.get(test_url)
            if self.print_logs: print("Successfully connected to Chrome and opened the URL")

            # Wait for the test element to be present
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, test_selector)))
            if self.print_logs: print("Test element is visible on the page")
            return True
        except Exception as e:
            if self.print_logs: print(f"Validation failed: {e}")
            return False
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def locate_quantity_field(self):
        quantity_selector = 'div.InputNumberExtend_wrapper__qxkpD.extend-wrapper > input.ant-input[type="text"][autocomplete="off"]'
        try:
            # Wait for the element to be present
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, quantity_selector)))
            element = driver.find_element(By.CSS_SELECTOR, quantity_selector)
            if self.print_logs: print("Quantity field located successfully")
            return element
        except Exception as e:
            if self.print_logs: print(f"Error locating quantity field: {e}")
            return None
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def locate_leverage_field(self):
        leverage_selector = 'input.leverage-input'
        if self.assert_element_present(driver, By.CSS_SELECTOR, leverage_selector):
            return driver.find_element(By.CSS_SELECTOR, leverage_selector)
        return None
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    """TESTED AND WORKING 10.12.2024"""
    def set_quantity(self, quantity):
        quantity_field = self.locate_quantity_field()
        if quantity_field:
            quantity_field.clear()
            quantity_field.send_keys(str(quantity))
            if self.print_logs: print(f"Quantity set to {quantity}")
            return MXC_SeleniumResponse(True, f"Quantity set to {quantity}")
        else:
            if self.print_logs: print("Failed to locate quantity field")
            return MXC_SeleniumResponse(False, "Selenium_Error: Failed to locate quantity field")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def set_leverage(self, leverage):
        leverage_field = self.locate_leverage_field()
        if leverage_field:
            leverage_field.clear()
            leverage_field.send_keys(str(leverage))
            if self.print_logs: print(f"Leverage set to {leverage}")
            return MXC_SeleniumResponse(True, f"Leverage set to {leverage}")
        else:
            if self.print_logs: print("Failed to locate leverage field")
            return MXC_SeleniumResponse(False, "Selenium_Error: Failed to locate leverage field")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    """TESTED AND WORKING 10.12.2024"""
    def open_position(self, side):
        button_selector = 'button.ant-btn.ant-btn-default.component_longBtn__BBkFR' if side == 'LONG' else 'button.ant-btn.ant-btn-default.component_shortBtn__s8HK4'
        if self.assert_element_present(self.driver, By.CSS_SELECTOR, button_selector):
            self.driver.find_element(By.CSS_SELECTOR, button_selector).click()
            if self.print_logs: print(f"{side} position opened")
            return MXC_SeleniumResponse(True, f"{side} position opened")
        else:
            if self.print_logs: print(f"Failed to locate {side} button")
            return MXC_SeleniumResponse(False, f"Selenium_Error: Failed to locate {side} button")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-

    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    """TESTED AND WORKING 10.12.2024"""
    def open_position_quantity_overloaded(self, side, quantity, delay):
        response = self.set_quantity(quantity)
        if response.success is False:
            response.message = f"Stackcall: 'open_hedge_position' -> {response.message}"
            return response
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        time.sleep(delay)
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        if self.print_logs: print("trying to open short")
        response = self.open_position('SHORT')
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-



    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    """TESTED AND WORKING 10.12.2024"""
    def open_hedge_position(self, quantity, delay=0.65, coin=None): #delay = 0.575
        # SEQUENCE TO OPEN HEDGE POSITION, FINE TUNED AS IT CAN GET
        # self.reload_page(5)
        start = time.time()
        response = self.set_quantity(quantity)
        if response.success is False:
            response.message = f"Stackcall: 'open_hedge_position' -> {response.message}"
            return response
        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        time.sleep(delay)
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        if self.print_logs: print("trying to open long")
        response = self.open_position('LONG')
        if response.success is False:
            response.message = f"Stackcall: 'open_hedge_position' -> {response.message}"
            return response
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        open_long_command_time=time.time()-start
        response = self.set_quantity(quantity)
        if response.success is False:
            response.message = f"Stackcall: 'open_hedge_position' -> {response.message}"
            return response
        quantity_reset_time = time.time() - start
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        time.sleep(delay)
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        if self.print_logs: print("trying to open short")
        response = self.open_position('SHORT')
        if response.success is False:
            response.message = f"Long Opened!!! Stackcall: 'open_hedge_position' -> {response.message}"
            return response
        open_short_command_time = time.time() - start
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        if self.print_logs: print(f"With quantity already set for the first trade -- delay applied before hitting the short button : {delay}")
        if self.print_logs: print(f"Open long command time: {open_long_command_time}")
        if self.print_logs: print(f"Quantity reset time: {quantity_reset_time}")
        if self.print_logs: print(f"Open short command time: {open_short_command_time}")
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        if coin is not None:
            internal_check_response = self.get_open_positions_and_margins(coin)
            if internal_check_response.success:
                return MXC_SeleniumResponse(True, "Hedge position opened")
            else:
                positions_metadata = internal_check_response.extra[1]
                if len(positions_metadata) == 2:
                    if self.print_logs: print("Hedge position opened, IDK how we ended up here. MANUAL CHECK REQUIRED")
                    return MXC_SeleniumResponse(False, "Selenium_Error::Mexc_Selenium_Client::open_hedge_position : Hedge position opened, IDK how we ended up here. MANUAL CHECK REQUIRED")
                elif len(positions_metadata) == 1:
                    if self.print_logs: print("Single position opened")
                    if 'Long' in positions_metadata[0]['type']:
                        if self.print_logs: print("Long position opened")
                        self.reload_page()
                        on_last_minute_fix = self.open_position_quantity_overloaded('SHORT', quantity, delay)
                        if on_last_minute_fix.success:
                            return MXC_SeleniumResponse(True, "Hedge position opened, with second attempt")
                        else:
                            return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::open_hedge_position : {on_last_minute_fix.message}")
                    elif 'Short' in positions_metadata[0]['type']:
                        if self.print_logs: print("Short position opened")
                        self.reload_page()
                        on_last_minute_fix = self.open_position_quantity_overloaded('LONG', quantity, delay)
                        if on_last_minute_fix.success:
                            return MXC_SeleniumResponse(True, "Hedge position opened, with second attempt")
                        else:
                            return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::open_hedge_position : {on_last_minute_fix.message}")

        return MXC_SeleniumResponse(True, "Hedge position opened")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def get_future_price(self):
        price_selector = 'span.market_bigPrice__yD9AA span.PriceText_text__STO26.PriceText_up__r7_lR.PriceText_hasIcon___p4up'
        if self.assert_element_present(self.driver, By.CSS_SELECTOR, price_selector):
            price_element = self.driver.find_element(By.CSS_SELECTOR, price_selector)
            price = price_element.text.replace('‎', '').replace(',', '').strip()
            return float(price)
        else:
            if self.print_logs: print("Failed to locate price element")
            return None
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-

    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def check_and_close_ads(self):
        ad_close_selector = 'button.ad-close-button'
        if self.assert_element_present(driver, By.CSS_SELECTOR, ad_close_selector):
            driver.find_element(By.CSS_SELECTOR, ad_close_selector).click()
            if self.print_logs: print("Ad closed")
        else:
            if self.print_logs: print("No ad found")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-

    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    """TESTED AND WORKING 10.12.2024"""
    def close_all_positions_completely(self, coin):
        try:
            position_elements = self.driver.find_elements(By.CLASS_NAME, "Position_jump-symbol__my2ez")
            matching_positions = [elem for elem in position_elements if coin in elem.text]

            if self.print_logs: print("Found", len(position_elements), "active positions in general")
            if self.print_logs: print("Found", len(matching_positions), f"active positions for {coin}")

            flash_close_buttons = self.driver.find_elements(By.CLASS_NAME, "FastClose_flashCloseBtn__mz2O7")

            if len(flash_close_buttons) == 2:
                for button in flash_close_buttons:
                    button.click()
                if self.print_logs: print("All positions closed")
                return MXC_SeleniumResponse(True, "All positions closed")
            else:
                if self.print_logs: print("Error: Expected 2 flash close buttons, but found a different number")
                return MXC_SeleniumResponse(False, f"Selenium_Error: Expected 2 flash close buttons, but found {flash_close_buttons}")

        except Exception as e:
            if self.print_logs: print(f"Error closing all positions: {e}")
            return MXC_SeleniumResponse(False, f"Selenium_Error: closing all positions on {coin} failed: {e}")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    """TESTED AND WORKING 10.12.2024"""
    def close_position_completely(self, coin, position_type, recheck=True):
        try:
            # Search for rows where the coin is in the text
            position_elements = self.driver.find_elements(By.CLASS_NAME, "Position_jump-symbol__my2ez")
            matching_positions = [elem for elem in position_elements if coin in elem.text]

            if self.print_logs: print("Found", len(position_elements), "active positions in general")
            if self.print_logs: print("Found", len(matching_positions), f"active positions for {coin}")

            if len(matching_positions) == 2:
                position_type_elements = self.driver.find_elements(By.CLASS_NAME, "Position_longShortText__hWD2M")
                long_short_texts = [elem.text for elem in position_type_elements]
                if self.print_logs: print("Long/Short Texts:", long_short_texts)

                if "Short" in long_short_texts and "Long" in long_short_texts:
                    # Get the position of the requested type (either "long" or "short")
                    position_index = long_short_texts.index(position_type.capitalize())
                    if self.print_logs: print(f" {position_type} Position Index:", position_index)

                    # Search for the flash close buttons
                    flash_close_buttons = self.driver.find_elements(By.CLASS_NAME, "FastClose_flashCloseBtn__mz2O7")


                    if len(flash_close_buttons) == 2:
                        # Click the button that matches the position we saved earlier
                        flash_close_buttons[position_index].click()
                        if self.print_logs: print(f"{position_type.capitalize()} position closed")
                        if self.get_open_positions_and_margins(coin).success:
                            return MXC_SeleniumResponse(True, f"{position_type.capitalize()} position closed")
                        else:
                            if self.print_logs: print("Error: Position not closed")
                            self.reload_page()
                            if recheck:
                                response = self.close_position_completely(coin, position_type, recheck=False)
                                if response.success :
                                    return MXC_SeleniumResponse(True, f"{position_type.capitalize()} position closed")
                                else:
                                    return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client.py::close_position_completely : Position not closed")
                            return MXC_SeleniumResponse(False, "Selenium_Error::Mexc_Selenium_Client.py::close_position_completely : Position not closed")
                    else:
                        if self.print_logs: print("Error: Expected 2 flash close buttons, but found a different number")
                        return MXC_SeleniumResponse(False, f"Selenium_Error: Expected 2 flash close buttons, but found {flash_close_buttons}")
                else:
                    if self.print_logs: print("Error: Expected both 'Short' and 'Long' positions, but did not find them")
                    return MXC_SeleniumResponse(False, "Selenium_Error: Expected both 'Short' and 'Long' positions, but did not find them")
            elif len(matching_positions) == 1:
                # Not in hedge mode, just hit the buttons
                for button in driver.find_elements(By.CLASS_NAME, "FastClose_flashCloseBtn__mz2O7"):
                    button.click()
                    return MXC_SeleniumResponse(True, f"Single position closed: {position_type}")
            else:
                if self.print_logs: print("Error: No open position for this coin")
                return MXC_SeleniumResponse(False, "Selenium_Error: No open position for this coin")
        except Exception as e:
            if self.print_logs: print(f"Error closing position: {e}")
            return MXC_SeleniumResponse(False, f"Selenium_Error closing position: {e}")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def partially_close_position(self, coin, position_type, amount, debug_mode_on=False):
        """
        debug_mode_on: if True, it will make program sleep for 5 seconds after each action so one can check the mexc website
        """
        def website_debug_mode():
            if debug_mode_on:
                if self.print_logs: print(
                    f"\tSleeping for 5 seconds before checking the position type elements :: {datetime.datetime.now()}")
                time.sleep(1)

        if self.print_logs: print(f"DEBUG LOGS: [Mexc_Selenium_Client.py:partially_close_position], parameters: [coin]={coin}, [position_type]={position_type}, [amount]={amount}, [print_logs]={self.print_logs}")
        if self.print_logs: print(f"\tAttempting to partially close {position_type} position for {coin} with amount {amount} :: {datetime.datetime.now()}")
        try:
            position_elements = self.driver.find_elements(By.CLASS_NAME, "Position_jump-symbol__my2ez")
            if len(position_elements)>2: return MXC_SeleniumResponse(False, "Selenium_Error::Mexc_Selenium_Client::partially_close_position: currently mexc selenium client supported only for one coin hedge mode!!!")
            if len(position_elements) == 0: return MXC_SeleniumResponse(False, "Selenium_Error::Mexc_Selenium_Client::partially_close_position: No open position located")

            if self.print_logs: print(f"\tFound {len(position_elements)} active positions in general :: {datetime.datetime.now()}")
            matching_positions = [elem for elem in position_elements if coin in elem.text]
            if self.print_logs: print(f"\tFound {len(matching_positions)} active positions for {coin} :: {datetime.datetime.now()}")

            if len(matching_positions) == 2:
                # We are in a still hedge mode
                if self.print_logs: print(f"\tStill in hedge mode :: {datetime.datetime.now()}")
                website_debug_mode()
                try:
                    position_type_elements = self.driver.find_elements(By.CLASS_NAME, "Position_longShortText__hWD2M")
                except Exception as e:
                    return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate positition type elements: {e}")
                long_short_texts = [elem.text for elem in position_type_elements]

                if "Short" in long_short_texts and "Long" in long_short_texts:
                    # Get the position of the requested type (either "long" or "short")
                    position_index = long_short_texts.index(position_type.capitalize())
                    if self.print_logs: print(f"\t{position_type.capitalize()} Position Index: {position_index} :: {datetime.datetime.now()}")

                    try:
                        method_selection_boxes = self.driver.find_elements(By.CLASS_NAME, "ant-select-selection-search-input")
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate method selection boxes: {e}")

                    if self.print_logs: print(f"\tMethod selection boxes located {len(method_selection_boxes)}:: {datetime.datetime.now()}")
                    method_selection_index = 0 if position_index ==0 else 2

                    try:
                        method_selection_box = self.driver.find_elements(By.CLASS_NAME, "ant-select-selection-search-input")[method_selection_index]
                        method_selection_box.click()
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate method selection box or click it: {e}")


                    if self.print_logs: print(f"\tMethod selection box clicked :: {datetime.datetime.now()}")
                    website_debug_mode()

                    try:
                        market_options = WebDriverWait(driver, 5).until(
                            EC.presence_of_all_elements_located(
                                (By.XPATH, "//div[contains(@class, 'ant-select-item-option-content') and text()='Market']")
                            )
                        )
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate market options: {e}")


                    if self.print_logs: print(f"Found {len(market_options)} availabale market options elements : {market_options} :: {datetime.datetime.now()}")
                    if len(market_options)>1:
                        market_option = market_options[position_index]
                    else:
                        market_option = market_options[0]

                    if self.print_logs: print(f"\tMarket option located :: {datetime.datetime.now()}")
                    website_debug_mode()
                    try:

                        market_option.click()
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to click market option: {e}")
                    if self.print_logs: print(f"\tMarket option clicked :: {datetime.datetime.now()}")

                    # Clear the quantity field and enter the custom amount
                    try:
                        available_quantities = self.driver.find_elements(By.CLASS_NAME, "ant-select-selection-search-input")
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate available quantities: {e}")

                    if self.print_logs: print(f"\tQuantities located {len(available_quantities)}:: {datetime.datetime.now()}")
                    #if position_index == 0: then we are lookin for 0(1st row)+ 1 = 1
                    #if position_index == 1: then we are lookin for 1(2nd row)+ 1 = 3
                    quantity_index = 1 if position_index ==0 else 3
                    wanted_quantity = available_quantities[quantity_index]

                    if self.print_logs: print(f"\twaiting a lil to reset quantity :: {datetime.datetime.now()}")
                    website_debug_mode()
                    try:
                        wanted_quantity.clear()
                        wanted_quantity.send_keys(Keys.CONTROL + 'a')
                        time.sleep(0.5)
                        wanted_quantity.send_keys(Keys.BACKSPACE)
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to clear quantity field: {e}")

                    # self.driver.execute_script("arguments[0].value = '';", wanted_quantity)
                    # self.driver.execute_script("arguments[0].value = arguments[1];", wanted_quantity, str(amount))
                    #
                    if self.print_logs: print(f"\tQuantity field cleared :: {datetime.datetime.now()}")

                    try:
                        wanted_quantity.send_keys(str(amount))
                        updated_quantity = wanted_quantity.get_attribute('value')
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to set quantity field: {e}")


                    if updated_quantity == str(amount):
                        if self.print_logs: print(f"\tQuantity field updated correctly to {amount} :: {datetime.datetime.now()}")
                    else:
                        if self.print_logs: print(
                            f"\tError: Quantity field not updated correctly. Expected {amount}, but got {updated_quantity} :: {datetime.datetime.now()}")

                        try:
                            wanted_quantity.clear()
                            wanted_quantity.send_keys(str(amount))
                            updated_quantity = wanted_quantity.get_attribute('value')
                        except Exception as e:
                            return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to set quantity field in second attempt: {e}")

                        if updated_quantity == str(amount):
                            if self.print_logs: print(f"\t[SECOND ATTEMPT] Quantity field updated correctly to {amount} :: {datetime.datetime.now()}")
                        else:
                            if self.print_logs: print(
                                f"\t[SECOND ATTEMPT] Error: Quantity field not updated correctly. Expected {amount}, but got {updated_quantity} :: {datetime.datetime.now()}")
                            return MXC_SeleniumResponse(False,
                                                        f"Selenium_Error::Mexc_Selenium_Client::partially_close_position: Quantity field not updated correctly. Expected {amount}, but got {updated_quantity}")

                    if self.print_logs: print(f"\tQuantity set to {amount} :: {datetime.datetime.now()}")
                    website_debug_mode()

                    # Click the close button
                    try:
                        close_buttons = self.driver.find_elements(By.CLASS_NAME, "FastClose_closeBtn__ze4z7")
                        if self.print_logs: print(f"\tClose buttons located {(len(close_buttons))}:: {datetime.datetime.now()}")
                        #if position_index == 0: then we are lookin for 1
                        #if position_index == 1: then we are lookin for 3
                        button_index = 1 if position_index == 0 else 3
                        close_buttons[button_index].click()
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate or click close button: {e}")

                    if self.print_logs: print(f"\t{position_type.capitalize()} position partially closed :: {datetime.datetime.now()}")
                    return MXC_SeleniumResponse(True, f"{position_type.capitalize()} position partially closed")
                else:
                    if self.print_logs: print("Error: Expected both 'Short' and 'Long' positions, but did not find them")
                    return MXC_SeleniumResponse(False,"Selenium_Error::Mexc_Selenium_Client::partially_close_position: Expected both 'Short' and 'Long' positions, but did not find them")

            elif len(matching_positions) == 1:
                # Not in hedge mode, just hit the buttons
                if self.print_logs: print(f"\tSingle position mode :: {datetime.datetime.now()}")

                try:
                    position_type_elements = self.driver.find_elements(By.CLASS_NAME, "Position_longShortText__hWD2M")
                except Exception as e:
                    return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate positition type elements: {e}")

                long_short_texts = [elem.text for elem in position_type_elements]
                if position_type.capitalize() in long_short_texts:
                    # Get the position of the requested type (either "long" or "short")
                    position_index = long_short_texts.index(position_type.capitalize())
                    if self.print_logs: print(f"\t{position_type.capitalize()} Position Index: {position_index} :: {datetime.datetime.now()}")

                    try:
                        method_selection_boxes = self.driver.find_elements(By.CLASS_NAME,"ant-select-selection-search-input")
                    except Exception as e:
                        return MXC_SeleniumResponse(False,f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate method selection boxes: {e}")

                    if self.print_logs: print(f"\tMethod selection boxes located {len(method_selection_boxes)}:: {datetime.datetime.now()}")
                    method_selection_box = method_selection_boxes[position_index]

                    try:
                        method_selection_box.click()
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to click method selection box: {e}")

                    if self.print_logs: print(f"\tMethod selection box clicked :: {datetime.datetime.now()}")

                    try:
                        market_options = WebDriverWait(driver, 5).until(
                            EC.presence_of_all_elements_located(
                                (By.XPATH,
                                 "//div[contains(@class, 'ant-select-item-option-content') and text()='Market']")
                            )
                        )
                    except Exception as e:
                        return MXC_SeleniumResponse(False,
                                                    f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate market options: {e}")

                    if self.print_logs: print(
                        f"Found {len(market_options)} available market options elements : {market_options} :: {datetime.datetime.now()}")
                    market_option = market_options[0]

                    try:
                        market_option.click()
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to click market option: {e}")
                    if self.print_logs: print(f"\tMarket option clicked :: {datetime.datetime.now()}")

                    # Clear the quantity field and enter the custom amount
                    try:
                        quantity_field = self.driver.find_elements(By.CLASS_NAME, "ant-select-selection-search-input")[
                            position_index]
                        quantity_field.clear()
                        quantity_field.send_keys(str(amount))
                        if self.print_logs: print(f"\tQuantity set to {amount} :: {datetime.datetime.now()}")

                        # Click the close button
                        close_buttons = self.driver.find_elements(By.CLASS_NAME, "FastClose_closeBtn__ze4z7")
                        if self.print_logs: print(
                            f"\tClose buttons located {len(close_buttons)} :: {close_buttons}:: {datetime.datetime.now()}")
                        close_buttons[position_index].click()
                    except Exception as e:
                        return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position:  Failed to locate or click close button: {e}")

                    if self.print_logs: print(f"\t{position_type.capitalize()} position partially closed :: {datetime.datetime.now()}")
                    return MXC_SeleniumResponse(True, f"{position_type.capitalize()} position partially closed")
                else:
                    if self.print_logs: print(f"Error: Expected '{position_type.capitalize()}' position, but did not find it")
                    return MXC_SeleniumResponse(False,
                                                f"Selenium_Error::Mexc_Selenium_Client::partially_close_position: Expected '{position_type.capitalize()}' position, but did not find it")

            else:
                if self.print_logs: print("Error: No open position for this coin")
                return MXC_SeleniumResponse(False, "Selenium_Error::Mexc_Selenium_Client::partially_close_position: No open position for this coin")

        except Exception as e:
            if self.print_logs: print(f"Error partially closing position: {e}")
            return MXC_SeleniumResponse(False, f"Selenium_Error::Mexc_Selenium_Client::partially_close_position: partially closing position: {e}")
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-
    def caller(self, func, *args, **kwargs):
        response = func(*args, **kwargs)
        if not response.success:
            self.reload_page()
            response = func(*args, **kwargs)
        return response
    # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-


def test_whole_client():


    coin = "APT USDT Perpetual"
    quantity = 5
    position_type = "long"  # or "short"
    reverse_position_type = "short"
    api = MXC_SeleniumClient(driver, print_logs=True)
    # for i in range(20):
    #     api.get_future_price()
    api.reload_page(10)
    open_hedge_pos_response = api.open_hedge_position(quantity, coin=coin,delay=0.7)
    print(open_hedge_pos_response.message)
    if open_hedge_pos_response.success:
        print("waiting for next test...\n")
        time.sleep(5)
    else:
        exit("Test failed, terminating...")


    # close_pos_response = api.close_all_positions_completely(coin)
    # print(close_pos_response.message)
    # if close_pos_response.success:
    #     print("waiting for next test...\n")
    #     time.sleep(5)
    # else:
    #     exit("Test failed, terminating...")
    #
    #
    # open_hedge_pos_response = api.open_hedge_position(quantity, coin=coin)
    # print(open_hedge_pos_response.message)
    # if open_hedge_pos_response.success:
    #     print("waiting for next test...\n")
    #     time.sleep(5)
    # else:
    #     exit("Test failed, terminating...")
    #
    #
    # close_pos_response = api.close_position_completely(coin, position_type)
    # print(close_pos_response.message)
    # if close_pos_response.success:
    #     print("waiting for next test...\n")
    #     time.sleep(5)
    # else:
    #     exit("Test failed, terminating...")
    #
    #
    # close_pos_response = api.close_position_completely(coin, reverse_position_type)
    # print(close_pos_response.message)
    # if close_pos_response.success:
    #     print("waiting for next test...\n")
    #     time.sleep(5)
    # else:
    #     exit("Test failed, terminating...")
    #
    # open_hedge_pos_response = api.open_hedge_position(quantity, coin=coin)
    # print(open_hedge_pos_response.message)
    # if open_hedge_pos_response.success:
    #     print("waiting for next test...\n")
    #     time.sleep(5)
    # else:
    #     exit("Test failed, terminating...")


    close_partially_response = api.caller(api.partially_close_position, 'APT USDT Perpetual', 'long', 1.5, debug_mode_on=True)
    print(close_partially_response.message)
    if close_partially_response.success:
        print("waiting for next test...\n")
        time.sleep(5)
    else:

        exit("Test failed, terminating...")

    close_partially_response = api.caller(api.partially_close_position, 'APT USDT Perpetual', 'short', 1.5, debug_mode_on=True)
    print(close_partially_response.message)
    if close_partially_response.success:
        print("waiting for next test...\n")
        time.sleep(5)
    else:
        exit("Test failed, terminating...")

    response = api.get_open_positions_and_margins(coin)
    print(response.message)
    if response.success:
        print("Open positions and margins retrieved successfully")
        print(response.extra)
    else:
        exit("Test failed, terminating...")

    response = api.get_open_positions_and_margins(coin)
    if response.success:
        print(response.extra[0])
        if response.extra[0] != 2:
            exit("Error while opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
        else:
            print("Hedge position opened successfully")

# Example usage
# if __name__ == "__main__":
#     test_whole_client()
# #
# #









    # test_url = "https://futures.mexc.com/exchange/XRP_USDT"
    # test_selector = 'input.ant-input[type="text"][autocomplete="off"]'
    # if validate_chrome_connection(driver, test_url, test_selector):
    #     print("Chrome connection and visibility validation passed")
    # else:
    #     print("Chrome connection and visibility validation failed")


