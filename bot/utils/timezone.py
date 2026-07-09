"""
Timezone Utilities Module

Handles timezone operations for the bot.
All times in the bot should be timezone-aware.

Default timezone: Africa/Algiers (as per specification)
"""

import logging
from datetime import datetime
from typing import Optional

import pytz
from pytz import timezone as pytz_timezone
from pytz.exceptions import UnknownTimeZoneError

logger = logging.getLogger(__name__)

# Default timezone for Algeria
DEFAULT_TIMEZONE = "Africa/Algiers"

# Map numeric UTC offsets to common IANA timezone names
OFFSET_TO_TIMEZONE = {
    "-12": "Etc/GMT+12",
    "-11": "Pacific/Midway",
    "-10": "Pacific/Honolulu",
    "-9": "America/Anchorage",
    "-8": "America/Los_Angeles",
    "-7": "America/Denver",
    "-6": "America/Chicago",
    "-5": "America/New_York",
    "-4": "America/Caracas",
    "-3": "America/Sao_Paulo",
    "-2": "Atlantic/South_Georgia",
    "-1": "Atlantic/Azores",
    "0": "UTC",
    "1": "Africa/Algiers",
    "2": "Africa/Cairo",
    "3": "Asia/Qatar",
    "4": "Asia/Dubai",
    "5": "Asia/Karachi",
    "5.5": "Asia/Kolkata",
    "6": "Asia/Dhaka",
    "7": "Asia/Bangkok",
    "8": "Asia/Singapore",
    "9": "Asia/Tokyo",
    "10": "Australia/Sydney",
    "11": "Pacific/Noumea",
    "12": "Pacific/Auckland",
}


def get_timezone(timezone_name: str = DEFAULT_TIMEZONE) -> pytz.BaseTzInfo:
    """
    Get a pytz timezone object by name or UTC offset.
    
    Args:
        timezone_name: Name of the timezone (e.g., 'Africa/Algiers') or
                       a numeric UTC offset (e.g., '3' for UTC+3).
        
    Returns:
        pytz timezone object.
        
    Raises:
        ValueError: If timezone name is invalid.
    """
    if not timezone_name:
        timezone_name = DEFAULT_TIMEZONE
    
    # Handle numeric UTC offsets from MuslimSalat API
    tz_str = str(timezone_name).strip()
    if tz_str.lstrip('-').replace('.', '', 1).isdigit():
        mapped_tz = OFFSET_TO_TIMEZONE.get(tz_str)
        if mapped_tz:
            logger.debug(f"Mapped UTC offset {tz_str} to {mapped_tz}")
            timezone_name = mapped_tz
        else:
            # Fall back to Etc/GMT notation (note: signs are reversed)
            try:
                offset = float(tz_str)
                if offset >= 0:
                    timezone_name = f"Etc/GMT-{int(offset)}" if offset != 0 else "UTC"
                else:
                    timezone_name = f"Etc/GMT+{int(abs(offset))}"
                logger.debug(f"Using Etc/GMT notation: {timezone_name}")
            except ValueError:
                timezone_name = DEFAULT_TIMEZONE
    
    try:
        tz = pytz_timezone(timezone_name)
        logger.debug(f"Loaded timezone: {timezone_name}")
        return tz
    except UnknownTimeZoneError:
        logger.warning(f"Unknown timezone: {timezone_name}, falling back to {DEFAULT_TIMEZONE}")
        return pytz_timezone(DEFAULT_TIMEZONE)


def get_current_time(timezone_name: str = DEFAULT_TIMEZONE) -> datetime:
    """
    Get the current time in the specified timezone.
    
    Args:
        timezone_name: Name of the timezone.
        
    Returns:
        Current datetime in the specified timezone.
    """
    tz = get_timezone(timezone_name)
    return datetime.now(tz)


def localize_datetime(
    dt: datetime,
    timezone_name: str = DEFAULT_TIMEZONE
) -> datetime:
    """
    Localize a naive datetime to a specific timezone.
    
    Args:
        dt: Naive datetime to localize.
        timezone_name: Target timezone name.
        
    Returns:
        Timezone-aware datetime.
    """
    tz = get_timezone(timezone_name)
    
    if dt.tzinfo is not None:
        # Already timezone-aware, convert instead
        return dt.astimezone(tz)
    
    return tz.localize(dt)


def convert_timezone(
    dt: datetime,
    from_tz: str,
    to_tz: str
) -> datetime:
    """
    Convert a datetime from one timezone to another.
    
    Args:
        dt: Datetime to convert.
        from_tz: Source timezone name.
        to_tz: Target timezone name.
        
    Returns:
        Converted datetime in target timezone.
    """
    source_tz = get_timezone(from_tz)
    target_tz = get_timezone(to_tz)
    
    # If naive, assume it's in the source timezone
    if dt.tzinfo is None:
        dt = source_tz.localize(dt)
    
    return dt.astimezone(target_tz)


def format_time(
    dt: datetime,
    include_date: bool = False,
    include_seconds: bool = False
) -> str:
    """
    Format a datetime for display.
    
    Args:
        dt: Datetime to format.
        include_date: Whether to include the date.
        include_seconds: Whether to include seconds.
        
    Returns:
        Formatted time string.
    """
    if include_seconds:
        time_format = "%H:%M:%S"
    else:
        time_format = "%H:%M"
    
    if include_date:
        return dt.strftime(f"%Y-%m-%d {time_format}")
    
    return dt.strftime(time_format)


def get_utc_offset(timezone_name: str = DEFAULT_TIMEZONE) -> str:
    """
    Get the UTC offset for a timezone.
    
    Args:
        timezone_name: Name of the timezone.
        
    Returns:
        UTC offset string (e.g., '+01:00').
    """
    tz = get_timezone(timezone_name)
    now = datetime.now(tz)
    offset = now.strftime('%z')
    
    # Format as +HH:MM
    return f"{offset[:3]}:{offset[3:]}"


def is_same_day(
    dt1: datetime,
    dt2: datetime,
    timezone_name: str = DEFAULT_TIMEZONE
) -> bool:
    """
    Check if two datetimes are on the same day in a timezone.
    
    Args:
        dt1: First datetime.
        dt2: Second datetime.
        timezone_name: Timezone to compare in.
        
    Returns:
        True if same day, False otherwise.
    """
    tz = get_timezone(timezone_name)
    
    # Convert both to the target timezone
    if dt1.tzinfo is None:
        dt1 = tz.localize(dt1)
    else:
        dt1 = dt1.astimezone(tz)
    
    if dt2.tzinfo is None:
        dt2 = tz.localize(dt2)
    else:
        dt2 = dt2.astimezone(tz)
    
    return dt1.date() == dt2.date()


def get_midnight(
    date_obj: Optional[datetime] = None,
    timezone_name: str = DEFAULT_TIMEZONE
) -> datetime:
    """
    Get midnight (00:00:00) for a date in a timezone.
    
    Args:
        date_obj: Date to get midnight for (default: today).
        timezone_name: Timezone name.
        
    Returns:
        Datetime at midnight.
    """
    tz = get_timezone(timezone_name)
    
    if date_obj is None:
        date_obj = datetime.now(tz)
    
    # Get just the date
    if hasattr(date_obj, 'date'):
        date_only = date_obj.date()
    else:
        date_only = date_obj
    
    # Create midnight datetime
    midnight = datetime.combine(date_only, datetime.min.time())
    
    return tz.localize(midnight)
