"""
Configuration Module

Loads and validates all configuration from environment variables.
Provides a centralized Config class for accessing settings throughout the application.
"""

import os
import logging
from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)


@dataclass
class Config:
    """
    Application configuration loaded from environment variables.
    
    All settings are validated on initialization.
    Required fields will raise ValueError if not provided.
    """
    
    # Telegram Configuration
    telegram_bot_token: str = field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", ""))
    group_chat_id: int = field(default_factory=lambda: int(os.getenv("GROUP_CHAT_ID", "0")))
    admin_ids: List[int] = field(default_factory=list)
    
    # Timezone Configuration
    timezone: str = field(default_factory=lambda: os.getenv("TIMEZONE", "Africa/Algiers"))
    
    # Prayer Configuration
    prayer_method: str = field(default_factory=lambda: os.getenv("PRAYER_METHOD", "MWL"))
    latitude: float = field(default_factory=lambda: float(os.getenv("LATITUDE", "36.7538")))
    longitude: float = field(default_factory=lambda: float(os.getenv("LONGITUDE", "3.0588")))
    muslim_salat_api_key: str = field(default_factory=lambda: os.getenv("MUSLIM_SALAT_API", "").strip())
    
    # Database Configuration
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///data/bot.db"))
    
    # Logging Configuration
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    
    def __post_init__(self):
        """
        Validate configuration after initialization.
        Parse admin IDs from comma-separated string.
        """
        # Parse admin IDs from environment
        admin_ids_str = os.getenv("ADMIN_IDS", "")
        if admin_ids_str:
            try:
                self.admin_ids = [int(id.strip()) for id in admin_ids_str.split(",") if id.strip()]
            except ValueError as e:
                raise ValueError(f"Invalid ADMIN_IDS format. Expected comma-separated integers: {e}")
        
        # Validate required fields
        self._validate()
    
    def _validate(self) -> None:
        """
        Validate all required configuration values.
        
        Raises:
            ValueError: If any required configuration is missing or invalid.
        """
        errors = []
        
        # Validate Telegram token
        if not self.telegram_bot_token or self.telegram_bot_token == "your_bot_token_here":
            errors.append("TELEGRAM_BOT_TOKEN is required")
        
        # Validate group chat ID
        if self.group_chat_id == 0:
            errors.append("GROUP_CHAT_ID is required")
        
        # Validate admin IDs
        if not self.admin_ids:
            errors.append("ADMIN_IDS is required (at least one admin)")
        
        # Validate timezone
        if not self.timezone:
            errors.append("TIMEZONE is required")

        if not self.muslim_salat_api_key:
            errors.append("MUSLIM_SALAT_API is required for prayer time lookups")
        
        # Validate coordinates
        if not (-90 <= self.latitude <= 90):
            errors.append(f"LATITUDE must be between -90 and 90, got {self.latitude}")
        
        if not (-180 <= self.longitude <= 180):
            errors.append(f"LONGITUDE must be between -180 and 180, got {self.longitude}")
        
        # Validate prayer method
        valid_methods = ["MWL", "ISNA", "Egypt", "Makkah", "Karachi", "Tehran", "Jafari", "Algeria"]
        if self.prayer_method not in valid_methods:
            errors.append(f"PRAYER_METHOD must be one of {valid_methods}, got {self.prayer_method}")
        
        # Raise all validation errors at once
        if errors:
            error_msg = "Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
            logger.error(error_msg)
            raise ValueError(error_msg)
    
    def is_admin(self, user_id: int) -> bool:
        """
        Check if a user ID is in the admin list.
        
        Args:
            user_id: The Telegram user ID to check.
            
        Returns:
            True if the user is an admin, False otherwise.
        """
        return user_id in self.admin_ids
    
    @property
    def database_path(self) -> Path:
        """
        Get the database file path from the database URL.
        
        Returns:
            Path object for the database file.
        """
        # Extract path from sqlite URL
        if self.database_url.startswith("sqlite:///"):
            return Path(self.database_url.replace("sqlite:///", ""))
        return Path("data/bot.db")
    
    def __repr__(self) -> str:
        """Safe string representation (hides sensitive data)."""
        return (
            f"Config("
            f"telegram_bot_token='***', "
            f"group_chat_id={self.group_chat_id}, "
            f"admin_ids={self.admin_ids}, "
            f"timezone='{self.timezone}', "
            f"prayer_method='{self.prayer_method}', "
            f"latitude={self.latitude}, "
            f"longitude={self.longitude}"
            f")"
        )


def get_config() -> Config:
    """
    Factory function to create and return a Config instance.
    
    This function creates a new Config instance each time it's called.
    For a singleton pattern, use the module-level 'config' variable instead.
    
    Returns:
        A validated Config instance.
        
    Raises:
        ValueError: If configuration validation fails.
    """
    return Config()


# Module-level singleton instance
# Import this for shared access to configuration
try:
    config = Config()
except ValueError as e:
    # Log but don't crash on import - allows for testing
    logger.warning(f"Config not initialized: {e}")
    config = None  # type: ignore
