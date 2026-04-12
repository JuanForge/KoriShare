import logging

from typing import Literal

class log:
    def __init__(self, level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]):
        # logger.propagate = False
        class ColorFormatter(logging.Formatter):
            COLORS = {
                "DEBUG": "\033[37m",
                "INFO": "\033[36m",
                "WARNING": "\033[33m",
                "ERROR": "\033[31m",
                "CRITICAL": "\033[41m",
            }
            RESET = "\033[0m"
            
            def format(self, record):
                level = record.levelname
                color = self.COLORS.get(level, self.RESET)
                msg = super().format(record)
                return f"{color}{msg}{self.RESET}"
        
        handler = logging.StreamHandler()
        handler.setFormatter(ColorFormatter("%(asctime)s %(levelname)s: %(message)s"))
        
        logger = logging.getLogger("korishare")
        
        logger.addHandler(handler)
        
        self.level(level, logger=logger)
        
        self._session = logger
    
    def level(self, level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"], logger = None):
        if logger == None: 
            logger = self._session
        
        if level == "DEBUG":
            logger.setLevel(logging.DEBUG)
        elif level == "INFO":
            logger.setLevel(logging.INFO)
        elif level == "WARNING":
            logger.setLevel(logging.WARNING)
        elif level == "ERROR":
            logger.setLevel(logging.ERROR)
        elif level == "CRITICAL":
            logger.setLevel(logging.CRITICAL)
        else:
            raise ValueError()
    
    def write(self, log: str, level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"], title: str = "") -> None:
        log = str(log)
        if level == "DEBUG":
            self._session.debug(title + log)
        elif level == "INFO":
            self._session.info(title + log)
        elif level == "WARNING":
            self._session.warning(title + log)
        elif level == "ERROR":
            self._session.error(title + log)
        elif level == "CRITICAL":
            self._session.critical(title + log)
        else:
            raise ValueError()
    
    class _TitleProxy:
        def __init__(self, parent, title: str):
            self._parent = parent
            self._title = f"[ {title} ] : "
    
        def write(self, log: str, level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]):
            return self._parent.write(log, level, title=self._title)
    
    def title(self, title: str) -> "log":
        return self._TitleProxy(self, title) # type: ignore

if __name__ == "__main__":
    session = log("DEBUG")
    session.write("test", "INFO")
    session1 = session.title("node")
    session1.write("rien", "INFO")
    session.write("test1", "INFO")