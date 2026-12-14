import logging
import platform

def add_coloring_to_emit_windows(fn):
    def _out_handle(self):
        import ctypes
        return ctypes.windll.kernel32.GetStdHandle(self.STD_OUTPUT_HANDLE)
    out_handle = property(_out_handle)

    def _set_color(self, code):
        import ctypes
        self.STD_OUTPUT_HANDLE = -11
        hdl = ctypes.windll.kernel32.GetStdHandle(self.STD_OUTPUT_HANDLE)
        ctypes.windll.kernel32.SetConsoleTextAttribute(hdl, code)

    setattr(logging.StreamHandler, '_set_color', _set_color)

    def new(*args):
        FOREGROUND_BLUE = 0x0001
        FOREGROUND_GREEN = 0x0002
        FOREGROUND_RED = 0x0004
        FOREGROUND_INTENSITY = 0x0008
        FOREGROUND_WHITE = FOREGROUND_BLUE | FOREGROUND_GREEN | FOREGROUND_RED

        levelno = args[1].levelno
        if levelno >= 50:
            color = FOREGROUND_RED | FOREGROUND_INTENSITY
        elif levelno >= 40:
            color = FOREGROUND_RED
        elif levelno >= 30:
            color = FOREGROUND_GREEN | FOREGROUND_INTENSITY
        elif levelno >= 20:
            color = FOREGROUND_GREEN
        elif levelno >= 10:
            color = FOREGROUND_BLUE | FOREGROUND_INTENSITY
        else:
            color = FOREGROUND_WHITE

        args[0]._set_color(color)
        ret = fn(*args)
        args[0]._set_color(FOREGROUND_WHITE)
        return ret
    return new

def add_coloring_to_emit_ansi(fn):
    def new(*args):
        levelno = args[1].levelno
        if levelno >= 50:
            color = '\x1b[31m'  # red
        elif levelno >= 40:
            color = '\x1b[31m'  # red
        elif levelno >= 30:
            color = '\x1b[33m'  # yellow
        elif levelno >= 20:
            color = '\x1b[32m'  # green
        elif levelno >= 10:
            color = '\x1b[34m'  # blue
        else:
            color = '\x1b[0m'  # white
        args[1].msg = color + args[1].msg + '\x1b[0m'
        return fn(*args)
    return new

if platform.system() == 'Windows':
    logging.StreamHandler.emit = add_coloring_to_emit_windows(logging.StreamHandler.emit)
else:
    logging.StreamHandler.emit = add_coloring_to_emit_ansi(logging.StreamHandler.emit)














# # Create a logger instance
# logger = logging.getLogger("colored_logger")
# logger.setLevel(logging.DEBUG)
#
# # Create a console handler
# ch = logging.StreamHandler()
# ch.setLevel(logging.DEBUG)
#
# # Add the console handler to the logger
# logger.addHandler(ch)
#
# # Example log messages with different levels
# logger.debug("This is a DEBUG message")    # Blue
# logger.info("This is an INFO message")     # Green
# logger.warning("This is a WARNING message")# Yellow
# logger.error("This is an ERROR message")   # Red
# logger.critical("This is a CRITICAL message") # Red