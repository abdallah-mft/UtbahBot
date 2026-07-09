"""
Prayer Handlers Module

Handles all prayer-related commands and interactions.
Provides commands to view today's prayer times.
Supports bilingual Arabic/English interface.
Uses AlAdhan API for accurate prayer times.
"""

import logging
from datetime import datetime, date

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

from bot.services.aladhan_api import get_aladhan_service, AlAdhanService
from bot.utils.formatting import format_prayer_times_message, format_next_prayer_message, format_error_message
from bot.utils.timezone import get_current_time, get_timezone
from bot.utils.localization import Messages, DEFAULT_LANGUAGE
from bot.database.models import get_user_language, set_user_language, ensure_user_exists, get_user_settings

logger = logging.getLogger(__name__)

# Create router for prayer-related handlers
router = Router(name="prayers")


@router.message(Command("prayers", "prayertimes", "salat", "صلاة"))
async def cmd_prayer_times(message: Message, config) -> None:
    """
    Handle /prayers command.
    
    Displays today's prayer times for the user's location or default location.
    Uses AlAdhan API for accurate prayer times.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Prayer times requested by user {user_id}")
    
    try:
        # Check if user has custom location
        user_settings = await get_user_settings(user_id)
        
        city = None
        country = None
        location_name = ""
        
        if user_settings and (user_settings.get('city') or user_settings.get('latitude')):
            city = user_settings.get('city')
            country = user_settings.get('country')
            latitude = user_settings.get('latitude')
            longitude = user_settings.get('longitude')
            timezone = user_settings.get('timezone', config.timezone)
            method = user_settings.get('prayer_method', config.prayer_method)
            if city and country:
                location_name = f"{city}, {country}"
        else:
            # Use default location from config
            latitude = config.latitude
            longitude = config.longitude
            timezone = config.timezone
            method = config.prayer_method
        
        # Get current date
        current_time = get_current_time(timezone)
        today = current_time.date()
        
        # Get prayer times from AlAdhan API
        aladhan = get_aladhan_service(method)
        
        # Use city/country API if available (more accurate), otherwise use lat/long
        if city and country:
            prayer_data = await aladhan.get_prayer_times_by_city(
                city, country, today, method
            )
        else:
            prayer_data = await aladhan.get_prayer_times(
                latitude, longitude, today, method, timezone
            )
        
        if not prayer_data:
            await message.reply(format_error_message("prayer_calculation", lang))
            return
        
        # Format message
        if lang == "ar":
            response = f"🕌 <b>مواقيت الصلاة</b>\n"
            if location_name:
                response += f"📍 {location_name}\n"
            if prayer_data.hijri_date:
                response += f"📅 {prayer_data.hijri_date} {prayer_data.hijri_month} {prayer_data.hijri_year}\n"
            response += f"🗓 {today.strftime('%Y-%m-%d')}\n\n"
            response += f"🌅 <b>الفجر:</b> {prayer_data.fajr}\n"
            response += f"☀️ <b>الشروق:</b> {prayer_data.sunrise}\n"
            response += f"🕛 <b>الظهر:</b> {prayer_data.dhuhr}\n"
            response += f"🌤 <b>العصر:</b> {prayer_data.asr}\n"
            response += f"🌅 <b>المغرب:</b> {prayer_data.maghrib}\n"
            response += f"🌙 <b>العشاء:</b> {prayer_data.isha}\n"
            
            if not user_settings or not user_settings.get('latitude'):
                response += f"\n💡 <i>لتحديد موقعك الخاص: /setlocation</i>"
        else:
            response = f"🕌 <b>Prayer Times</b>\n"
            if location_name:
                response += f"📍 {location_name}\n"
            if prayer_data.hijri_date:
                response += f"📅 {prayer_data.hijri_date} {prayer_data.hijri_month} {prayer_data.hijri_year}\n"
            response += f"🗓 {today.strftime('%Y-%m-%d')}\n\n"
            response += f"🌅 <b>Fajr:</b> {prayer_data.fajr}\n"
            response += f"☀️ <b>Sunrise:</b> {prayer_data.sunrise}\n"
            response += f"🕛 <b>Dhuhr:</b> {prayer_data.dhuhr}\n"
            response += f"🌤 <b>Asr:</b> {prayer_data.asr}\n"
            response += f"🌅 <b>Maghrib:</b> {prayer_data.maghrib}\n"
            response += f"🌙 <b>Isha:</b> {prayer_data.isha}\n"
            
            if not user_settings or not user_settings.get('latitude'):
                response += f"\n💡 <i>To set your location: /setlocation</i>"
        
        await message.reply(response)
        logger.info(f"Prayer times sent to user {user_id}")
        
    except Exception as e:
        logger.error(f"Error getting prayer times: {e}", exc_info=True)
        await message.reply(format_error_message("prayer_calculation", lang))


@router.message(Command("nextprayer", "next"))
async def cmd_next_prayer(message: Message, config) -> None:
    """
    Handle /nextprayer command.
    
    Displays the next upcoming prayer time.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Next prayer requested by user {user_id}")
    
    try:
        # Check if user has custom location
        user_settings = await get_user_settings(user_id)
        
        city = None
        country = None
        
        if user_settings and (user_settings.get('city') or user_settings.get('latitude')):
            city = user_settings.get('city')
            country = user_settings.get('country')
            latitude = user_settings.get('latitude')
            longitude = user_settings.get('longitude')
            timezone = user_settings.get('timezone', config.timezone)
            method = user_settings.get('prayer_method', config.prayer_method)
        else:
            latitude = config.latitude
            longitude = config.longitude
            timezone = config.timezone
            method = config.prayer_method
        
        # Get current time using utility that handles numeric offsets
        tz = get_timezone(timezone)
        current_time = datetime.now(tz)
        today = current_time.date()
        
        # Get prayer times - use city/country if available
        aladhan = get_aladhan_service(method)
        
        if city and country:
            prayer_data = await aladhan.get_prayer_times_by_city(
                city, country, today, method
            )
        else:
            prayer_data = await aladhan.get_prayer_times(
                latitude, longitude, today, method, timezone
            )
        
        if not prayer_data:
            await message.reply(format_error_message("prayer_calculation", lang))
            return
        
        # Find next prayer
        next_prayer_info = aladhan.get_next_prayer(prayer_data, current_time, timezone)
        
        if next_prayer_info:
            prayer_name, prayer_time = next_prayer_info
            
            # Calculate time remaining
            time_diff = prayer_time - current_time
            hours, remainder = divmod(int(time_diff.total_seconds()), 3600)
            minutes = remainder // 60
            
            prayer_names_ar = {
                "Fajr": "الفجر", "Dhuhr": "الظهر", "Asr": "العصر",
                "Maghrib": "المغرب", "Isha": "العشاء"
            }
            
            if lang == "ar":
                prayer_ar = prayer_names_ar.get(prayer_name, prayer_name)
                if hours > 0:
                    time_remaining = f"{hours} ساعة و {minutes} دقيقة"
                else:
                    time_remaining = f"{minutes} دقيقة"
                
                response = (
                    f"⏰ <b>الصلاة القادمة</b>\n\n"
                    f"🕌 <b>{prayer_ar}</b>\n"
                    f"🕐 {prayer_time.strftime('%H:%M')}\n"
                    f"⏳ بعد {time_remaining}"
                )
            else:
                if hours > 0:
                    time_remaining = f"{hours}h {minutes}m"
                else:
                    time_remaining = f"{minutes}m"
                
                response = (
                    f"⏰ <b>Next Prayer</b>\n\n"
                    f"🕌 <b>{prayer_name}</b>\n"
                    f"🕐 {prayer_time.strftime('%H:%M')}\n"
                    f"⏳ In {time_remaining}"
                )
        else:
            response = Messages.get("all_prayers_passed", lang)
        
        await message.reply(response)
        logger.info(f"Next prayer info sent to user {user_id}")
        
    except Exception as e:
        logger.error(f"Error getting next prayer: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    """
    Handle /start command.
    
    Sends a welcome message with available commands.
    Ensures user is registered in the database.
    
    Args:
        message: The incoming message.
    """
    user_id = message.from_user.id
    logger.info(f"Start command from user {user_id}")
    
    # Ensure user exists in database
    await ensure_user_exists(
        telegram_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name
    )
    
    # Get user's preferred language
    lang = await get_user_language(user_id)
    
    welcome_text = Messages.get("welcome", lang)
    await message.reply(welcome_text)


@router.message(Command("help", "مساعدة"))
async def cmd_help(message: Message) -> None:
    """
    Handle /help command.
    
    Displays available commands and their descriptions.
    
    Args:
        message: The incoming message.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Help command from user {user_id}")
    
    help_text = Messages.get("help", lang)
    await message.reply(help_text)


@router.message(Command("lang", "language", "لغة"))
async def cmd_language(message: Message) -> None:
    """
    Handle /lang command.
    
    Shows language selection options.
    
    Args:
        message: The incoming message.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Language command from user {user_id}")
    
    # Create language selection keyboard
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="العربية", callback_data="lang:ar"),
            InlineKeyboardButton(text="English", callback_data="lang:en")
        ]
    ])
    
    current = Messages.get("lang_current", lang)
    choose = Messages.get("lang_choose", lang)
    
    await message.reply(f"{current}\n\n{choose}", reply_markup=keyboard)


@router.callback_query(F.data.startswith("lang:"))
async def callback_language(callback: CallbackQuery) -> None:
    """
    Handle language selection callback.
    
    Updates user's preferred language.
    """
    user_id = callback.from_user.id
    new_lang = callback.data.replace("lang:", "")
    
    logger.info(f"Language changed to '{new_lang}' by user {user_id}")
    
    try:
        # Update user's language preference
        await set_user_language(user_id, new_lang)
        
        # Confirm change
        confirm = Messages.get("lang_changed", new_lang)
        await callback.message.edit_text(confirm)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error changing language: {e}", exc_info=True)
        await callback.answer("Error", show_alert=True)
