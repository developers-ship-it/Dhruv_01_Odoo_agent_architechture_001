import os 
import sys
import time
import logging


def get_logger(logger_name:str="OdooInventoryAgent", sufix:str="odoo_queries", log_dir:str=r"C:\Users\TempAccess\Documents\Dhruv\openai_agentic_sdk\odoo_final_agents\logs"):
    
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    logging_path = os.path.join(log_dir, f"{logger_name}_{sufix}_{time.strftime('%Y-%m-%d_%H-%M-%S')}.log")

    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()

    formatter = logging.Formatter(
        fmt = "%(asctime)s - %(name)s -%(levelname)s - %(filename)s:%(lineno)d - %(message)s",
        datefmt = "%Y-%m-%d %H:%M:%S"
    )
    
    file_handler = logging.FileHandler(filename=logging_path, mode="a", encoding="utf-8")

    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    
    logger.addHandler(file_handler)
    
    return logger

_default_logger = None

def get_default_logger():
    global _default_logger
    
    if _default_logger:
        return _default_logger

    _default_logger = get_logger()

    return _default_logger