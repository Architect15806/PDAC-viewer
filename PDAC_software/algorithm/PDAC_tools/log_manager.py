import logging

class Logger:
    def __init__(self, enable=True):
        self.enable = enable
        self.logger = logging.getLogger("SimpleLog")
        if not self.logger.handlers:  # 避免重复添加 handler
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter('[%(levelname)s] %(message)s'))
            self.logger.addHandler(handler)
        self.logger.setLevel(logging.DEBUG)

    def info(self, msg):
        if self.enable:
            self.logger.info(msg)

    def warning(self, msg):
        if self.enable:
            self.logger.warning(msg)

    def error(self, msg):
        if self.enable:
            self.logger.error(msg)

    def debug(self, msg):
        if self.enable:
            self.logger.debug(msg)

    def set_enabled(self, enable: bool):
        self.enable = enable
