class BASIC_RESPONSE():
    def __init__(self, success, message, extra=None):
        self.success = success
        self.message = message
        self.extra = extra
