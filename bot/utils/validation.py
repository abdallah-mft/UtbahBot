"""
Validation Utilities Module

Contains input validation functions used throughout the bot.
Ensures data integrity and security.
"""

import re
import logging
from typing import Optional, List, Tuple
from datetime import datetime, date

logger = logging.getLogger(__name__)


def validate_telegram_id(user_id: int) -> bool:
    """
    Validate a Telegram user ID.
    
    Telegram user IDs are positive integers.
    
    Args:
        user_id: The user ID to validate.
        
    Returns:
        True if valid, False otherwise.
    """
    return isinstance(user_id, int) and user_id > 0


def validate_chat_id(chat_id: int) -> bool:
    """
    Validate a Telegram chat ID.
    
    Chat IDs can be positive (private) or negative (groups/channels).
    Supergroup IDs start with -100.
    
    Args:
        chat_id: The chat ID to validate.
        
    Returns:
        True if valid, False otherwise.
    """
    return isinstance(chat_id, int) and chat_id != 0


def validate_coordinates(latitude: float, longitude: float) -> Tuple[bool, Optional[str]]:
    """
    Validate geographic coordinates.
    
    Args:
        latitude: Latitude in degrees (-90 to 90).
        longitude: Longitude in degrees (-180 to 180).
        
    Returns:
        Tuple of (is_valid, error_message).
    """
    if not isinstance(latitude, (int, float)):
        return False, "Latitude must be a number"
    
    if not isinstance(longitude, (int, float)):
        return False, "Longitude must be a number"
    
    if not (-90 <= latitude <= 90):
        return False, f"Latitude must be between -90 and 90, got {latitude}"
    
    if not (-180 <= longitude <= 180):
        return False, f"Longitude must be between -180 and 180, got {longitude}"
    
    return True, None


def validate_prayer_method(method: str) -> bool:
    """
    Validate a prayer calculation method.
    
    Args:
        method: The method name to validate.
        
    Returns:
        True if valid, False otherwise.
    """
    valid_methods = ["MWL", "ISNA", "Egypt", "Makkah", "Karachi", "Tehran", "Jafari", "Algeria"]
    return method in valid_methods


def validate_timezone(timezone_name: str) -> bool:
    """
    Validate a timezone name.
    
    Args:
        timezone_name: The timezone name to validate.
        
    Returns:
        True if valid, False otherwise.
    """
    import pytz
    
    try:
        pytz.timezone(timezone_name)
        return True
    except pytz.exceptions.UnknownTimeZoneError:
        return False


def validate_date_string(date_str: str, format_str: str = "%Y-%m-%d") -> Tuple[bool, Optional[date]]:
    """
    Validate a date string and parse it.
    
    Args:
        date_str: The date string to validate.
        format_str: Expected date format.
        
    Returns:
        Tuple of (is_valid, parsed_date or None).
    """
    try:
        parsed = datetime.strptime(date_str, format_str).date()
        return True, parsed
    except ValueError:
        return False, None


def validate_time_string(time_str: str, format_str: str = "%H:%M") -> Tuple[bool, Optional[datetime]]:
    """
    Validate a time string and parse it.
    
    Args:
        time_str: The time string to validate.
        format_str: Expected time format.
        
    Returns:
        Tuple of (is_valid, parsed_time or None).
    """
    try:
        parsed = datetime.strptime(time_str, format_str)
        return True, parsed
    except ValueError:
        return False, None


def sanitize_text(text: str, max_length: int = 4096) -> str:
    """
    Sanitize text for safe use in Telegram messages.
    
    Args:
        text: The text to sanitize.
        max_length: Maximum allowed length.
        
    Returns:
        Sanitized text.
    """
    if not text:
        return ""
    
    # Remove any null bytes
    text = text.replace('\x00', '')
    
    # Truncate if too long
    if len(text) > max_length:
        text = text[:max_length - 3] + "..."
    
    return text


def validate_command_args(
    args: str,
    min_args: int = 0,
    max_args: int = None
) -> Tuple[bool, List[str], Optional[str]]:
    """
    Validate and parse command arguments.
    
    Args:
        args: The argument string.
        min_args: Minimum required arguments.
        max_args: Maximum allowed arguments (None for unlimited).
        
    Returns:
        Tuple of (is_valid, parsed_args, error_message).
    """
    if not args:
        parsed = []
    else:
        parsed = args.split()
    
    if len(parsed) < min_args:
        return False, parsed, f"Expected at least {min_args} argument(s)"
    
    if max_args is not None and len(parsed) > max_args:
        return False, parsed, f"Expected at most {max_args} argument(s)"
    
    return True, parsed, None


def is_valid_username(username: str) -> bool:
    """
    Validate a Telegram username format.
    
    Telegram usernames are 5-32 characters, alphanumeric with underscores.
    
    Args:
        username: The username to validate (without @).
        
    Returns:
        True if valid, False otherwise.
    """
    if not username:
        return False
    
    # Remove @ if present
    if username.startswith('@'):
        username = username[1:]
    
    # Check length
    if not (5 <= len(username) <= 32):
        return False
    
    # Check format
    pattern = r'^[a-zA-Z][a-zA-Z0-9_]{4,31}$'
    return bool(re.match(pattern, username))
