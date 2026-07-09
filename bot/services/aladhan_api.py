"""
Prayer Times API Service Module

This module now uses the MuslimSalat API as the primary source for
prayer times because the previous provider (AlAdhan) is blocked on
the target server. The interface remains the same so existing
handlers continue to work.

MuslimSalat docs: https://muslimsalat.com/
"""

import calendar
import logging
import os
import urllib.parse
import aiohttp
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

import pytz
from dotenv import load_dotenv

from bot.database import models as db

logger = logging.getLogger(__name__)

# Ensure .env is loaded even if config was not imported first
load_dotenv()

# MuslimSalat API settings
MUSLIM_SALAT_BASE_URL = "https://muslimsalat.com"
MUSLIM_SALAT_API_KEY = os.getenv("MUSLIM_SALAT_API", "").strip()

# Legacy AlAdhan endpoint retained only for Hijri conversion fallback
ALADHAN_BASE_URL = "https://api.aladhan.com/v1"

# Calculation Methods
CALCULATION_METHODS = {
    "MWL": 3,           # Muslim World League
    "ISNA": 2,          # Islamic Society of North America
    "Egypt": 5,         # Egyptian General Authority of Survey
    "Makkah": 4,        # Umm al-Qura University, Makkah
    "Karachi": 1,       # University of Islamic Sciences, Karachi
    "Tehran": 7,        # Institute of Geophysics, University of Tehran
    "Jafari": 0,        # Shia Ithna-Ansari
    "Algeria": 3,       # Similar to MWL
    "Gulf": 8,          # Gulf Region
    "Kuwait": 9,        # Kuwait
    "Qatar": 10,        # Qatar
    "Singapore": 11,    # Singapore
    "France": 12,       # France
    "Turkey": 13,       # Turkey
    "Russia": 14,       # Russia
}

# Country to method mapping for automatic selection
COUNTRY_METHOD_MAP = {
    "egypt": "Egypt",
    "saudi arabia": "Makkah",
    "saudi": "Makkah",
    "makkah": "Makkah",
    "mecca": "Makkah",
    "pakistan": "Karachi",
    "iran": "Tehran",
    "algeria": "Algeria",
    "kuwait": "Kuwait",
    "qatar": "Qatar",
    "uae": "Gulf",
    "united arab emirates": "Gulf",
    "bahrain": "Gulf",
    "oman": "Gulf",
    "singapore": "Singapore",
    "france": "France",
    "turkey": "Turkey",
    "russia": "Russia",
    "usa": "ISNA",
    "united states": "ISNA",
    "canada": "ISNA",
}


@dataclass
class PrayerTimesData:
    """Container for prayer times data from API."""
    fajr: str
    sunrise: str
    dhuhr: str
    asr: str
    maghrib: str
    isha: str
    imsak: str = ""
    midnight: str = ""
    firstthird: str = ""
    lastthird: str = ""
    date: date = None
    hijri_date: str = ""
    hijri_month: str = ""
    hijri_year: str = ""
    hijri_weekday: str = ""
    timezone: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    method: str = ""
    
    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary."""
        return {
            "Fajr": self.fajr,
            "Sunrise": self.sunrise,
            "Dhuhr": self.dhuhr,
            "Asr": self.asr,
            "Maghrib": self.maghrib,
            "Isha": self.isha,
            "Imsak": self.imsak,
            "Midnight": self.midnight,
        }
    
    def get_prayer_times_only(self) -> Dict[str, str]:
        """Get only the five obligatory prayers."""
        return {
            "Fajr": self.fajr,
            "Dhuhr": self.dhuhr,
            "Asr": self.asr,
            "Maghrib": self.maghrib,
            "Isha": self.isha,
        }
    
    def get_datetime(self, prayer_name: str, timezone: str) -> Optional[datetime]:
        """Convert prayer time string to datetime."""
        from bot.utils.timezone import get_timezone
        
        time_str = getattr(self, prayer_name.lower(), None)
        if not time_str or not self.date:
            return None
        
        try:
            # Parse time (HH:MM format)
            hour, minute = map(int, time_str.split(':')[:2])
            
            # MuslimSalat returns 12-hour format times
            # Dhuhr, Asr, Maghrib, Isha are always PM (after noon)
            # Fajr and Sunrise are always AM (before noon)
            pm_prayers = {"dhuhr", "asr", "maghrib", "isha"}
            if prayer_name.lower() in pm_prayers and hour < 12:
                hour += 12
            
            tz = get_timezone(timezone)
            return tz.localize(datetime(
                self.date.year, self.date.month, self.date.day,
                hour, minute, 0
            ))
        except (ValueError, AttributeError):
            return None


class AlAdhanService:
    """
    Service for interacting with AlAdhan API.
    
    Provides methods to:
    - Get prayer times for a specific day
    - Get monthly prayer calendar
    - Get prayer times by city/country
    - Convert Gregorian to Hijri dates
    """
    
    def __init__(self, default_method: str = "MWL"):
        """
        Initialize the AlAdhan service.
        
        Args:
            default_method: Default calculation method.
        """
        self.default_method = default_method
        self.session: Optional[aiohttp.ClientSession] = None
        logger.info(f"AlAdhanService initialized with method: {default_method}")

    @staticmethod
    def _clean_time(value: str) -> str:
        """Normalize time strings to HH:MM without offsets."""
        return value.split(" ")[0].strip() if value else ""

    @staticmethod
    def _safe_float(value: object) -> Optional[float]:
        """Convert to float if possible."""
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _candidate_locations(
        self,
        latitude: Optional[float],
        longitude: Optional[float],
        timezone: Optional[str],
        city: Optional[str] = None,
        country: Optional[str] = None
    ) -> List[str]:
        """Build a list of fallback location strings for MuslimSalat."""
        locations: List[str] = []

        if city and country:
            locations.append(f"{city},{country}")
        elif city:
            locations.append(city)

        if timezone:
            tz_city = timezone.split("/")[-1].replace("_", " ")
            if tz_city:
                locations.append(tz_city)

        if latitude is not None and longitude is not None:
            locations.append(f"{latitude:.4f},{longitude:.4f}")

        # Last-resort default that matches the shipped config
        locations.append("Algiers")

        # Preserve order but remove duplicates
        return list(dict.fromkeys(locations))

    async def _cache_prayer_data(
        self,
        prayer_data: PrayerTimesData,
        method: str,
    ) -> None:
        """Persist prayer times in the cache table."""
        try:
            timings = {
                "Fajr": prayer_data.fajr,
                "Sunrise": prayer_data.sunrise,
                "Dhuhr": prayer_data.dhuhr,
                "Asr": prayer_data.asr,
                "Maghrib": prayer_data.maghrib,
                "Isha": prayer_data.isha,
                "Imsak": prayer_data.imsak,
                "Midnight": prayer_data.midnight,
                "Firstthird": prayer_data.firstthird,
                "Lastthird": prayer_data.lastthird,
            }

            await db.cache_prayer_times(
                date_str=prayer_data.date.strftime("%Y-%m-%d") if prayer_data.date else date.today().strftime("%Y-%m-%d"),
                latitude=prayer_data.latitude or 0.0,
                longitude=prayer_data.longitude or 0.0,
                timings=timings,
                method=method,
                timezone=prayer_data.timezone or "UTC",
                hijri_date=prayer_data.hijri_date,
                hijri_month=prayer_data.hijri_month,
                hijri_year=prayer_data.hijri_year,
            )
        except Exception as exc:  # Cache failures should not break main flow
            logger.warning(f"Failed to cache prayer times: {exc}")

    async def _fetch_muslim_salat(
        self,
        location: str,
        calc_date: date,
        timezone: str,
        latitude_hint: Optional[float] = None,
        longitude_hint: Optional[float] = None,
        method: str = "MWL",
    ) -> Optional[PrayerTimesData]:
        """Call MuslimSalat API for a given textual location."""
        if not MUSLIM_SALAT_API_KEY:
            logger.error("MUSLIM_SALAT_API key is missing; prayer times cannot be fetched")
            return None

        url_location = urllib.parse.quote(location)
        url = f"{MUSLIM_SALAT_BASE_URL}/{url_location}.json"

        params = {
            "key": MUSLIM_SALAT_API_KEY,
            "timeformat": 0,
        }

        offset = (calc_date - date.today()).days
        if offset:
            params["date"] = offset

        try:
            session = await self._get_session()
            async with session.get(url, params=params, timeout=10) as response:
                if response.status != 200:
                    logger.error(f"MuslimSalat API HTTP {response.status} for location '{location}'")
                    return None

                data = await response.json()

                if data.get("status_code") != 1:
                    logger.error(f"MuslimSalat rejected request for '{location}': {data.get('status_description')}")
                    return None

                items = data.get("items") or []
                if not items:
                    logger.error(f"MuslimSalat returned no items for '{location}'")
                    return None

                item = items[0]
                tz_used = data.get("timezone") or timezone or "UTC"
                lat_val = self._safe_float(data.get("latitude"))
                lon_val = self._safe_float(data.get("longitude"))
                date_for = item.get("date_for")

                prayer_date = calc_date
                if date_for:
                    try:
                        prayer_date = datetime.strptime(date_for, "%Y-%m-%d").date()
                    except ValueError:
                        prayer_date = calc_date

                prayer_data = PrayerTimesData(
                    fajr=self._clean_time(item.get("fajr")),
                    sunrise=self._clean_time(item.get("shurooq")),
                    dhuhr=self._clean_time(item.get("dhuhr")),
                    asr=self._clean_time(item.get("asr")),
                    maghrib=self._clean_time(item.get("maghrib")),
                    isha=self._clean_time(item.get("isha")),
                    imsak=self._clean_time(item.get("imsak")),
                    midnight=self._clean_time(item.get("midnight")),
                    firstthird=self._clean_time(item.get("firstthird")),
                    lastthird=self._clean_time(item.get("lastthird")),
                    date=prayer_date,
                    hijri_date=item.get("hijri_date", ""),
                    hijri_month=item.get("hijri_month", ""),
                    hijri_year=item.get("hijri_year", ""),
                    hijri_weekday=item.get("hijri_weekday", ""),
                    timezone=tz_used,
                    latitude=lat_val if lat_val is not None else latitude_hint,
                    longitude=lon_val if lon_val is not None else longitude_hint,
                    method=method,
                )

                return prayer_data

        except aiohttp.ClientError as exc:
            logger.error(f"Network error while calling MuslimSalat: {exc}")
            return None
        except Exception as exc:
            logger.error(f"Unexpected error calling MuslimSalat: {exc}", exc_info=True)
            return None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    async def close(self) -> None:
        """Close the aiohttp session."""
        if self.session and not self.session.closed:
            await self.session.close()
    
    def _get_method_id(self, method: str) -> int:
        """Get the API method ID for a calculation method."""
        return CALCULATION_METHODS.get(method, CALCULATION_METHODS["MWL"])
    
    async def get_prayer_times(
        self,
        latitude: float,
        longitude: float,
        calc_date: date = None,
        method: str = None,
        timezone: str = "Africa/Algiers"
    ) -> Optional[PrayerTimesData]:
        """
        Get prayer times for a specific location and date.
        
        Args:
            latitude: Location latitude.
            longitude: Location longitude.
            calc_date: Date to get times for (defaults to today).
            method: Calculation method (defaults to service default).
            timezone: Timezone string.
            
        Returns:
            PrayerTimesData object or None on error.
        """
        if calc_date is None:
            calc_date = date.today()

        method = method or self.default_method

        # Check cache first
        date_str = calc_date.strftime("%Y-%m-%d")
        cached = await db.get_cached_prayer_times_new(
            date_str, latitude, longitude, method
        )

        if cached:
            logger.debug(f"Using cached prayer times for {date_str}")
            return PrayerTimesData(
                fajr=cached['fajr'],
                sunrise=cached['sunrise'],
                dhuhr=cached['dhuhr'],
                asr=cached['asr'],
                maghrib=cached['maghrib'],
                isha=cached['isha'],
                imsak=cached.get('imsak', ''),
                midnight=cached.get('midnight', ''),
                date=calc_date,
                hijri_date=cached.get('hijri_date', ''),
                hijri_month=cached.get('hijri_month', ''),
                hijri_year=cached.get('hijri_year', ''),
                timezone=cached.get('timezone', timezone),
                latitude=latitude,
                longitude=longitude,
                method=method
            )

        # Try multiple textual locations to satisfy MuslimSalat requirements
        candidates = self._candidate_locations(latitude, longitude, timezone)
        for location in candidates:
            prayer_data = await self._fetch_muslim_salat(
                location=location,
                calc_date=calc_date,
                timezone=timezone,
                latitude_hint=latitude,
                longitude_hint=longitude,
                method=method,
            )
            if prayer_data:
                await self._cache_prayer_data(prayer_data, method)
                logger.info(f"Fetched prayer times via MuslimSalat for {location}")
                return prayer_data

        logger.error("Unable to fetch prayer times from MuslimSalat after trying all locations")
        return None
    
    def _get_method_for_country(self, country: str) -> str:
        """Get the appropriate calculation method for a country."""
        country_lower = country.lower().strip()
        return COUNTRY_METHOD_MAP.get(country_lower, self.default_method)
    
    async def get_prayer_times_by_city(
        self,
        city: str,
        country: str,
        calc_date: date = None,
        method: str = None
    ) -> Optional[PrayerTimesData]:
        """
        Get prayer times using city and country names.
        
        Args:
            city: City name.
            country: Country name.
            calc_date: Date to get times for.
            method: Calculation method (auto-selected based on country if not provided).
            
        Returns:
            PrayerTimesData object or None on error.
        """
        if calc_date is None:
            calc_date = date.today()

        if method is None:
            method = self._get_method_for_country(country)

        # MuslimSalat works with textual locations; try city+country first
        location = f"{city},{country}" if country else city
        prayer_data = await self._fetch_muslim_salat(
            location=location,
            calc_date=calc_date,
            timezone="",
            method=method,
        )

        if prayer_data:
            await self._cache_prayer_data(prayer_data, method)
            return prayer_data

        logger.error(f"Unable to fetch prayer times for {location} via MuslimSalat")
        return None
    
    async def get_monthly_calendar(
        self,
        latitude: float,
        longitude: float,
        month: int,
        year: int,
        method: str = None,
        timezone: str = "Africa/Algiers"
    ) -> Optional[List[PrayerTimesData]]:
        """
        Get prayer times for an entire month.
        
        Args:
            latitude: Location latitude.
            longitude: Location longitude.
            month: Month number (1-12).
            year: Year (4 digits).
            method: Calculation method.
            timezone: Timezone string.
            
        Returns:
            List of PrayerTimesData objects or None on error.
        """
        method = method or self.default_method

        try:
            days_in_month = calendar.monthrange(year, month)[1]
            results: List[PrayerTimesData] = []

            for day in range(1, days_in_month + 1):
                calc_date = date(year, month, day)
                prayer_data = await self.get_prayer_times(
                    latitude=latitude,
                    longitude=longitude,
                    calc_date=calc_date,
                    method=method,
                    timezone=timezone,
                )
                if prayer_data:
                    results.append(prayer_data)

            return results if results else None

        except Exception as e:
            logger.error(f"Error fetching monthly calendar: {e}", exc_info=True)
            return None
    
    async def get_location_coords(
        self,
        city: str,
        country: str
    ) -> Optional[Tuple[float, float, str]]:
        """
        Get coordinates for a city/country.
        
        Returns:
            Tuple of (latitude, longitude, timezone) or None on error.
        """
        try:
            location = f"{city},{country}" if country else city
            prayer_data = await self._fetch_muslim_salat(
                location=location,
                calc_date=date.today(),
                timezone="UTC",
                method=self._get_method_for_country(country or ""),
            )

            if prayer_data and prayer_data.latitude is not None and prayer_data.longitude is not None:
                return (
                    prayer_data.latitude,
                    prayer_data.longitude,
                    prayer_data.timezone or "UTC",
                )
            return None

        except Exception as e:
            logger.error(f"Error getting location coords: {e}")
            return None
    
    async def convert_to_hijri(
        self,
        gregorian_date: date
    ) -> Optional[Dict[str, str]]:
        """
        Convert Gregorian date to Hijri.
        
        Returns:
            Dictionary with hijri date info or None.
        """
        date_param = gregorian_date.strftime("%d-%m-%Y")
        url = f"{ALADHAN_BASE_URL}/gToH/{date_param}"
        
        try:
            session = await self._get_session()
            async with session.get(url) as response:
                if response.status != 200:
                    return None
                
                data = await response.json()
                
                if data.get("code") != 200:
                    return None
                
                hijri = data["data"]["hijri"]
                return {
                    "day": hijri.get("day", ""),
                    "month": hijri.get("month", {}).get("ar", ""),
                    "month_en": hijri.get("month", {}).get("en", ""),
                    "year": hijri.get("year", ""),
                    "weekday": hijri.get("weekday", {}).get("ar", ""),
                    "weekday_en": hijri.get("weekday", {}).get("en", ""),
                }
                
        except Exception as e:
            logger.error(f"Error converting to Hijri: {e}")
            return None
    
    def get_next_prayer(
        self, 
        prayer_data: PrayerTimesData, 
        current_time: datetime,
        timezone: str
    ) -> Optional[Tuple[str, datetime]]:
        """
        Get the next prayer from prayer times data.
        
        Args:
            prayer_data: Prayer times for the day.
            current_time: Current datetime.
            timezone: Timezone string.
            
        Returns:
            Tuple of (prayer_name, prayer_datetime) or None.
        """
        prayer_order = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]
        
        for prayer_name in prayer_order:
            prayer_dt = prayer_data.get_datetime(prayer_name, timezone)
            if prayer_dt and prayer_dt > current_time:
                return (prayer_name, prayer_dt)
        
        return None
    
    def is_jumuah(self, calc_date: date) -> bool:
        """Check if a date is Friday (Jumuah)."""
        return calc_date.weekday() == 4  # Friday = 4


# Singleton instance
_aladhan_service: Optional[AlAdhanService] = None


def get_aladhan_service(method: str = "MWL") -> AlAdhanService:
    """Get or create the AlAdhan service singleton."""
    global _aladhan_service
    if _aladhan_service is None:
        _aladhan_service = AlAdhanService(default_method=method)
    return _aladhan_service
