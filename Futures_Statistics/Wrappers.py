import math
import os
import re
from ast import literal_eval
from functools import wraps
import inspect
import time
# import Colorer
import logging

import numpy as np
import pandas as pd
from rich.logging import RichHandler
import warnings
warnings.filterwarnings("ignore", message="Using slow pure-python SequenceMatcher. Install python-Levenshtein to remove this warning")




"""ALL FUNCTION HELPING WITH THE CODE DEVELOPMENT ARE REGISTERED HERE
    KINDA LIKE CORE UTILITIES"""

"""uses cache memory to speed things up (in many loops simulations)"""
def memoize(func):
    cache = {}

    @wraps(func)
    def wrapper(*args, **kwargs):
        key = str(args) + str(kwargs)
        if key not in cache:
            cache[key] = func(*args, **kwargs)
        return cache[key]

    return wrapper


"""printf from C++ (actually fromC but without the need for %vartypes, its like print(f"{var}") in python but f is outside!
   I said from C++ because I created etwas aehnliches there too.
   Example: printf("Hello {name}, how are you?"), when you call it, the var name should have a value, else error"""
def printf(format_string):
    caller_locals = inspect.currentframe().f_back.f_locals
    print(format_string.format(**caller_locals))

# printf("Ohhhh my gooooooooood aaaaaaaaaaaaaaaaaaaaaaaaaaaaah someone used actually printf. you cheeky mother flicker")

colors = {
        "black": "\033[30m",
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
        "reset": "\033[0m",
        "dark_blue": "\033[34;1m",
        "purple": "\033[35;1m"
    }
def printc(text: str, color: str = 'white') -> None:
    if color not in colors.keys():
        printc(f"Warning: Futures_Statistics/Wrappers.py/printc: Color {color} not found, to suppress this warning, add the color to the colors dictionary, or change the parameter", 'red')
        print(text)
    else:
        color_code = colors.get(color.lower(), colors["reset"])
        print(f"{color_code}{text}{colors['reset']}")

class CustomFormatter(logging.Formatter):
    grey = "\x1b[38;20m"
    yellow = "\x1b[33;20m"
    red = "\x1b[31;20m"
    bold_red = "\x1b[31;1m"
    blue = "\x1b[34;20m"
    purple = "\x1b[35;20m"
    green = "\x1b[32;20m"
    dark_blue = "\x1b[34;1m"
    reset = "\x1b[0m"
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s (%(filename)s:%(lineno)d)"

    def __init__(self, color_dict=None):
        super().__init__()
        self.FORMATS = {
            logging.DEBUG: self.green + self.log_format + self.reset,
            logging.INFO: self.blue + self.log_format + self.reset,
            logging.WARNING: self.dark_blue + self.log_format + self.reset,
            logging.ERROR: self.red + self.log_format + self.reset,
            logging.CRITICAL: self.purple + self.log_format + self.reset
        }
        if color_dict:
            for level, color in color_dict.items():
                if hasattr(self, color):
                    self.FORMATS[getattr(logging, level)] = getattr(self, color) + self.log_format + self.reset
                else:
                    logger = logging.getLogger('Wrappers')
                    logger.warning(f"Failed to initialize color for {level} with unknown color {color}. Check source code in specified location for more...")

    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno, self.grey + self.log_format + self.reset)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)



#TODO: GIORGOUL FIX THE COLORS, THEY REMAIN RED OR WHITE IN WINDOWS AND THAT'S JUST SAD
def get_logger(location=None, colours=None):
    if location is None:
        location = "Unspecified Location, most likely the current running file"
    logger = logging.getLogger(location)
    logger.setLevel(logging.DEBUG)  # Set logger level to DEBUG

    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)  # Set handler level to DEBUG
    ch.setFormatter(CustomFormatter(colours))

    if not logger.handlers:
        logger.addHandler(ch)

    # Set the root logger's level to DEBUG
    logging.getLogger().setLevel(logging.DEBUG)

    return logger



#TODO: TEMPORARY LOGGER WITH NICE FROMAT -- ADD COLOURS
def get_logger_custom(location=None):
    if location is None:
        location = "Unspecified Location, most likely the current running file"
    logger = logging.getLogger(location)
    logger.setLevel(logging.DEBUG)  # Set logger level to DEBUG

    # Define the format for log messages
    FORMAT = "%(message)s"

    # Configure the logging module to use RichHandler with no wrapping
    handler = RichHandler(rich_tracebacks=True, markup=True, log_time_format="[%X]", show_path=True, show_level=True,
                          show_time=True)
    handler.setFormatter(logging.Formatter(FORMAT))

    if not logger.handlers:
        logger.addHandler(handler)

    return logger

def show_framework_status(mssg=None, color='blue', overwrite=False):
    if overwrite:
        printc(f"O Nesto", color='blue')
        printc(f"einai", color='yellow')
        printc(f"zesty", color='red')
        printc(f"as f!!!!", color='green')
        printc(f"GAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYGREEK", color='cyan')
        return
    if mssg is None:
        printc(f"Framework: Futures_Statistics\nUp and running, this is a check statement\nPlease Ignore and go on with your jobs\nHappy Coding", color='purple')
    else:
        printc(f'{mssg}', color=color)


def get_base_path():
    """
    Returns the base path of the current file with a trailing '/'.
    """
    base_path = os.path.dirname(os.path.abspath(__file__))
    return base_path + '/'
# from rich.logging import RichHandler
#
# # Define the format for log messages
# FORMAT = "%(message)s"
#
# # Configure the logging module to use RichHandler
# logging.basicConfig(
#     level="NOTSET", format=FORMAT, datefmt="[%X]", handlers=[RichHandler()]
# )
#
# # Create a logger instance
# logger = logging.getLogger("rich")
#
# # Example log messages with different levels
# logger.debug("This is a DEBUG message")
# logger.info("This is an INFO message")
# logger.warning("This is a WARNING message")
# logger.error("This is an ERROR message")
# logger.critical("This is a CRITICAL message")

def clean_complex_strings(s):
    # Remove array([...]) wrappers → [...]
    s = re.sub(r'array\((\[[^\]]*\])\)', r'\1', s)

    # Remove np.float8/16/32/64(...) wrappers → inner number
    s = re.sub(r'np\.float(8|16|32|64)\(([^()]+)\)', r'\2', s)

    # Replace [x] with x only if x contains no comma
    pattern = re.compile(r'\[([^,\[\]]+)\]')
    while pattern.search(s):
        s = pattern.sub(r'\1', s)

    return s

def safe_literal_eval(x):
    print(f'\nevaluating row: {x}\n\tof type: {type(x)}')
    try:
        print(f'trying to remove extra array wrappers')
        x= clean_complex_strings(x)
        print(f'new row is {x}')
    except Exception as e:
        print(f'Failed to remove array wrappers: {e}')

    try:
        if isinstance(x, str):
            x = x.replace('nan', 'None')
            x = literal_eval(x)
        # If the result is a list, ensure all `nan` values are replaced with `None`
        if isinstance(x, list):
            return [None if (isinstance(item, float) and math.isnan(item)) else item for item in x]
        return x  # Return the value as-is if it's not a list
    except (ValueError, SyntaxError, TypeError) as e:
        # Log the error and return None for debugging
        print(f"Skipping invalid entry: {x} - Error: {e}")
        return None

def clean_malformed_brackets(s: str) -> str:
    # Simple approach: count brackets and fix imbalance at end if minor
    open_brackets = s.count('[')
    close_brackets = s.count(']')
    open_parens = s.count('(')
    close_parens = s.count(')')

    # Fix missing closing bracket or parenthesis by adding the difference at end
    if close_brackets < open_brackets:
        s += ']' * (open_brackets - close_brackets)
    if close_parens < open_parens:
        s += ')' * (open_parens - close_parens)

    # Or trim trailing mismatched closing chars if more closing than opening
    if close_brackets > open_brackets:
        s = s.rstrip(']')
    if close_parens > open_parens:
        s = s.rstrip(')')

    return s






import inspect
from copy import deepcopy
#TODO: FIX LATER
def safe_class_init(cls, *args, **kwargs):
    # Make a deep copy to avoid modifying original kwargs outside this scope
    kwargs_copy = deepcopy(kwargs)

    sig = inspect.signature(cls.__init__)
    params = list(sig.parameters.values())[1:]  # skip 'self'
    param_names = [p.name for p in params]
    print(f'received params: {param_names}')

    # Map positional args to param names
    arg_values = {}
    for i, val in enumerate(args):
        if i < len(param_names):
            arg_values[param_names[i]] = val

    # Check for duplicate keys in kwargs which are positional args
    keys_to_remove = []
    for key, val in kwargs_copy.items():
        if key in arg_values:
            if arg_values[key] != val:
                raise ValueError(f"Ambiguous argument '{key}': positional {arg_values[key]} vs keyword {val}")
            keys_to_remove.append(key)

    for key in keys_to_remove:
        kwargs_copy.pop(key)
        print(f'Removing duplicate key from kwargs: {key}')

    # Now call cls with explicit params AND cleaned kwargs
    # The explicit "hardcoded" parameters are still passed as positional or named args *before* kwargs
    return cls(*args, **kwargs_copy)



def print_dataframe_to_txt(df, initial_comment, last_comment, filename):
    if '.txt' not in filename:
        raise ValueError("Filename must contain '.txt' to ensure correct format")

    if not os.path.dirname(filename):
        filename = os.path.join(os.getcwd(), filename)
        # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    with open(filename, 'w') as f:
        f.write(f"{initial_comment}:\n\n")
        # Calculate the maximum length for each column
        max_lengths = [max(df[col].astype(str).map(len).max(), len(str(col))) for col in df.columns]
        # Draw header
        header = '| ' + ' | '.join(str(df.columns[i]).ljust(max_lengths[i]) for i in range(len(df.columns))) + ' |'
        f.write(header + '\n')
        f.write('-' + '-+-'.join('-' * max_lengths[i] for i in range(len(df.columns))) + '-\n')
        # Draw rows
        for index, row in df.iterrows():
            row_data = '| ' + ' | '.join(str(row[i]).ljust(max_lengths[i]) for i in range(len(row))) + ' |'
            f.write(row_data + '\n')

        f.write(f"\n{last_comment}\n")

    #return full path to filename
    return os.path.abspath(filename)

def pretty_print_statistics(obj: dict, indent: int = 0) -> str:
    result = ""
    for key, value in obj.items():
        # Add the key with indentation to the result string
        result += '\t\t' * indent + f"{key}:\n"
        if isinstance(value, dict):  # If the value is a dictionary, recurse
            result += pretty_print_statistics(value, indent + 1)  # Increase indentation
        else:  # Add regular values to the result string
            result += '\t\t\t' * (indent + 1) + f"{value}\n"
    return result







