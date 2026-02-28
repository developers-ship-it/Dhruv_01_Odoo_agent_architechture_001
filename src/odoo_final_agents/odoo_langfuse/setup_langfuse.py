"""
core/langfuse_setup.py
Centralized Langfuse initialization and access

THIS IS THE ONLY FILE THAT INITIALIZES LANGFUSE.
All other modules use get_client() to access the singleton.
"""

import atexit 
from typing import Optional
from functools import lru_cache
from langfuse import Langfuse, get_client as _get_client, observe, propagate_attributes

from odoo_final_agents.odoo_logger.odoo_logger_log import get_default_logger
logger = get_default_logger()

from odoo_final_agents.odoo_langfuse.langfuse_config import config


### 
_langfuse_instance: Optional[Langfuse] = None
_initialized: bool = False

def initialize_langfuse() -> Optional[Langfuse]:
    """
    Initialized langfuse client. call this once at application startup.

    Returns:
        Langfuse client instance or None if disabled/failed 
    
    """
    global _langfuse_instance, _initialized

    if _initialized:
        logger.warning("Langfuse already initialized. Returning existing instance.")
        return _langfuse_instance
    
    lf_config = config.langfuse

    if not lf_config.tracing_enabled:
        logger.warning("Langfuse disabled in config")
        _initialized = True
        return None

    if not lf_config.public_key or not lf_config.secret_key:
        logger.warning(
            "Langfuse credentials not configured. "
            "Set LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY environment variables. "
            "Tracing will be disabled."
        )
        _initialized = True
        return None
    
    try:
        _langfuse_instance = Langfuse(
            public_key = lf_config.public_key,
            secret_key = lf_config.secret_key,
            base_url = lf_config.base_url, 
            environment = lf_config.environment,
            release = lf_config.release or lf_config.app_version, 
            debug = lf_config.debug, 
            tracing_enabled = lf_config.tracing_enabled,
            sample_rate = lf_config.sample_rate,
            flush_at = lf_config.flush_at,
            flush_interval = lf_config.flush_interval,
        )
        _initialized = True

        if _langfuse_instance.auth_check():
            logger.info("Lnagfuse initialized successfully")
        else:
            logger.error("Langfuse auth check failed")
            _langfuse_instance = None

        atexit.register(_langfuse_instance_shutdown)

        return _langfuse_instance
    
    except Exception as e:
        logger.error(f"Failed to initialize Langfuse: {e}")
        _initialized = True
        return None

def _langfuse_instance_shutdown():
    """
    Shutdown langfuse client on application exit
    """
    global _langfuse_instance
    
    try :
        if _langfuse_instance:
            _langfuse_instance.flush()
            _langfuse_instance.shutdown()
            logger.info("Langfuse client shut down")
    except Exception as error:
        logger.error(f"Error during langfuse shutdown: {error}")

def get_langfuse():
    """
    Get the Langfuse client instance.
    
    USE THIS FUNCTION IN ALL YOUR MODULES to access Langfuse.
    
    Returns:
        Langfuse client instance, or None if not initialized/disabled
        
    Example:
        from langfuse_setup import get_langfuse
        
        langfuse = get_langfuse()
        if langfuse:
            langfuse.update_current_trace(user_id="123")
    """

    global _langfuse_instance, _initialized
    
    if not _initialized:
        logger.warning(
            "Langfuse accessed before initialization. "
            "Call initialize_langfuse() at application startup."
        )
        return None
    
    return _langfuse_instance

def is_langfuse_enabled() -> bool:
    """Check if Langfuse is enabled and initialized"""
    return _langfuse_instance is not None
