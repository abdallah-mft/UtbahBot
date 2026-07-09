"""
User Settings Handlers Module

Handles user location setup, notification preferences,
and individual settings management.

Commands:
- /setlocation - Set user location via city/country or coordinates
- /notifications - Manage notification preferences
- /mysettings - View current settings
"""

import logging
from typing import Optional

from aiogram import Router, F
from aiogram.types import (
    Message, CallbackQuery, 
    InlineKeyboardMarkup, InlineKeyboardButton,
    Location, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
)
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.services.aladhan_api import get_aladhan_service, AlAdhanService
from bot.database import models as db
from bot.utils.localization import Messages

logger = logging.getLogger(__name__)

# Create router for user settings handlers
router = Router(name="settings")


# FSM States for location setup
class LocationSetup(StatesGroup):
    waiting_for_method = State()
    waiting_for_country = State()
    waiting_for_city = State()
    waiting_for_location = State()
    confirming = State()


# Popular countries with Arabic names
POPULAR_COUNTRIES = [
    ("Algeria", "الجزائر"),
    ("Morocco", "المغرب"),
    ("Tunisia", "تونس"),
    ("Egypt", "مصر"),
    ("Saudi Arabia", "السعودية"),
    ("UAE", "الإمارات"),
    ("Jordan", "الأردن"),
    ("Palestine", "فلسطين"),
    ("Syria", "سوريا"),
    ("Iraq", "العراق"),
    ("Libya", "ليبيا"),
    ("Sudan", "السودان"),
    ("Yemen", "اليمن"),
    ("Kuwait", "الكويت"),
    ("Qatar", "قطر"),
    ("Bahrain", "البحرين"),
    ("Oman", "عمان"),
    ("Lebanon", "لبنان"),
]


def get_country_keyboard() -> InlineKeyboardMarkup:
    """Create keyboard with popular countries."""
    buttons = []
    row = []
    for i, (country_en, country_ar) in enumerate(POPULAR_COUNTRIES):
        row.append(InlineKeyboardButton(
            text=f"{country_ar}",
            callback_data=f"country:{country_en}"
        ))
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    
    # Add other option
    buttons.append([
        InlineKeyboardButton(text="🌍 دولة أخرى / Other", callback_data="country:other")
    ])
    buttons.append([
        InlineKeyboardButton(text="❌ إلغاء / Cancel", callback_data="location:cancel")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_location_method_keyboard(lang: str = "ar") -> InlineKeyboardMarkup:
    """Create keyboard for location input method selection."""
    if lang == "ar":
        return InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🏙️ اختيار المدينة والدولة",
                    callback_data="locmethod:city"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📍 مشاركة الموقع المباشر",
                    callback_data="locmethod:gps"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ إلغاء",
                    callback_data="location:cancel"
                )
            ]
        ])
    else:
        return InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🏙️ Select City & Country",
                    callback_data="locmethod:city"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📍 Share Live Location",
                    callback_data="locmethod:gps"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Cancel",
                    callback_data="location:cancel"
                )
            ]
        ])


def get_location_share_keyboard(lang: str = "ar") -> ReplyKeyboardMarkup:
    """Create reply keyboard for sharing location."""
    if lang == "ar":
        return ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="📍 مشاركة موقعي", request_location=True)],
                [KeyboardButton(text="❌ إلغاء")]
            ],
            resize_keyboard=True,
            one_time_keyboard=True
        )
    else:
        return ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="📍 Share My Location", request_location=True)],
                [KeyboardButton(text="❌ Cancel")]
            ],
            resize_keyboard=True,
            one_time_keyboard=True
        )


def get_notifications_keyboard(settings: dict, lang: str = "ar") -> InlineKeyboardMarkup:
    """Create keyboard for notification settings."""
    def get_toggle(enabled: bool) -> str:
        return "✅" if enabled else "⭕"
    
    notifications_enabled = settings.get("notifications_enabled", 0) == 1
    prayer_notif = settings.get("prayer_notifications", 1) == 1
    adhkar_notif = settings.get("adhkar_notifications", 1) == 1
    jumuah_notif = settings.get("jumuah_notifications", 1) == 1
    quran_notif = settings.get("quran_notifications", 0) == 1
    hadith_notif = settings.get("hadith_notifications", 0) == 1
    
    if lang == "ar":
        return InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(notifications_enabled)} تفعيل الإشعارات",
                    callback_data=f"notif:master:{0 if notifications_enabled else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(prayer_notif)} تذكير الصلاة",
                    callback_data=f"notif:prayer:{0 if prayer_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(adhkar_notif)} الأذكار",
                    callback_data=f"notif:adhkar:{0 if adhkar_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(jumuah_notif)} تذكير الجمعة",
                    callback_data=f"notif:jumuah:{0 if jumuah_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(quran_notif)} آية اليوم",
                    callback_data=f"notif:quran:{0 if quran_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(hadith_notif)} حديث اليوم",
                    callback_data=f"notif:hadith:{0 if hadith_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="✅ تم",
                    callback_data="notif:done"
                )
            ]
        ])
    else:
        return InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(notifications_enabled)} Enable Notifications",
                    callback_data=f"notif:master:{0 if notifications_enabled else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(prayer_notif)} Prayer Reminders",
                    callback_data=f"notif:prayer:{0 if prayer_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(adhkar_notif)} Adhkar",
                    callback_data=f"notif:adhkar:{0 if adhkar_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(jumuah_notif)} Jumuah Reminder",
                    callback_data=f"notif:jumuah:{0 if jumuah_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(quran_notif)} Verse of the Day",
                    callback_data=f"notif:quran:{0 if quran_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"{get_toggle(hadith_notif)} Hadith of the Day",
                    callback_data=f"notif:hadith:{0 if hadith_notif else 1}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="✅ Done",
                    callback_data="notif:done"
                )
            ]
        ])


@router.message(Command("setlocation", "موقعي", "location"))
async def cmd_set_location(message: Message, state: FSMContext) -> None:
    """Handle /setlocation command - start location setup flow."""
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    
    logger.info(f"Location setup started by user {user_id}")
    
    # Ensure user exists
    await db.ensure_user_exists(
        telegram_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name
    )
    
    if lang == "ar":
        text = (
            "📍 <b>إعداد الموقع</b>\n\n"
            "لتلقي مواقيت الصلاة الدقيقة والإشعارات، "
            "نحتاج لمعرفة موقعك.\n\n"
            "اختر طريقة تحديد الموقع:"
        )
    else:
        text = (
            "📍 <b>Location Setup</b>\n\n"
            "To receive accurate prayer times and notifications, "
            "we need to know your location.\n\n"
            "Choose how to set your location:"
        )
    
    await state.set_state(LocationSetup.waiting_for_method)
    await message.reply(
        text,
        reply_markup=get_location_method_keyboard(lang)
    )


@router.callback_query(F.data.startswith("locmethod:"), StateFilter(LocationSetup.waiting_for_method))
async def process_location_method(callback: CallbackQuery, state: FSMContext) -> None:
    """Process location method selection."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    method = callback.data.split(":")[1]
    
    if method == "city":
        # Show country selection
        if lang == "ar":
            text = "🌍 <b>اختر دولتك:</b>"
        else:
            text = "🌍 <b>Select your country:</b>"
        
        await state.set_state(LocationSetup.waiting_for_country)
        await callback.message.edit_text(
            text,
            reply_markup=get_country_keyboard()
        )
    
    elif method == "gps":
        # Request location sharing
        if lang == "ar":
            text = (
                "📍 <b>مشاركة الموقع</b>\n\n"
                "اضغط على الزر أدناه لمشاركة موقعك الحالي."
            )
        else:
            text = (
                "📍 <b>Share Location</b>\n\n"
                "Press the button below to share your current location."
            )
        
        await state.set_state(LocationSetup.waiting_for_location)
        await callback.message.delete()
        await callback.message.answer(
            text,
            reply_markup=get_location_share_keyboard(lang)
        )
    
    await callback.answer()


@router.callback_query(F.data.startswith("country:"), StateFilter(LocationSetup.waiting_for_country))
async def process_country_selection(callback: CallbackQuery, state: FSMContext) -> None:
    """Process country selection."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    country = callback.data.split(":")[1]
    
    if country == "other":
        # Ask user to type country name
        if lang == "ar":
            text = "🌍 اكتب اسم دولتك (بالإنجليزية):"
        else:
            text = "🌍 Type your country name (in English):"
        
        await callback.message.edit_text(text)
        await state.update_data(waiting_for_country_text=True)
        return
    
    await state.update_data(country=country)
    
    # Ask for city
    if lang == "ar":
        text = f"🏙️ <b>دولتك: {country}</b>\n\nاكتب اسم مدينتك (بالإنجليزية):"
    else:
        text = f"🏙️ <b>Country: {country}</b>\n\nType your city name (in English):"
    
    await state.set_state(LocationSetup.waiting_for_city)
    await callback.message.edit_text(text)
    await callback.answer()


@router.message(StateFilter(LocationSetup.waiting_for_country))
async def process_country_text(message: Message, state: FSMContext) -> None:
    """Process manually typed country."""
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    country = message.text.strip()
    
    if country in ["❌ إلغاء", "❌ Cancel"]:
        await state.clear()
        await message.reply("❌ تم الإلغاء" if lang == "ar" else "❌ Cancelled",
                           reply_markup=ReplyKeyboardRemove())
        return
    
    await state.update_data(country=country)
    
    if lang == "ar":
        text = f"🏙️ <b>دولتك: {country}</b>\n\nاكتب اسم مدينتك (بالإنجليزية):"
    else:
        text = f"🏙️ <b>Country: {country}</b>\n\nType your city name (in English):"
    
    await state.set_state(LocationSetup.waiting_for_city)
    await message.reply(text)


@router.message(StateFilter(LocationSetup.waiting_for_city))
async def process_city(message: Message, state: FSMContext) -> None:
    """Process city input and verify location."""
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    city = message.text.strip()
    
    if city in ["❌ إلغاء", "❌ Cancel"]:
        await state.clear()
        await message.reply("❌ تم الإلغاء" if lang == "ar" else "❌ Cancelled",
                           reply_markup=ReplyKeyboardRemove())
        return
    
    data = await state.get_data()
    country = data.get("country", "")
    
    # Try to get coordinates from API
    aladhan = get_aladhan_service()
    coords = await aladhan.get_location_coords(city, country)
    
    if not coords:
        if lang == "ar":
            text = (
                f"❌ لم أتمكن من العثور على <b>{city}, {country}</b>\n\n"
                "تأكد من كتابة الاسم بشكل صحيح (بالإنجليزية) وحاول مرة أخرى:"
            )
        else:
            text = (
                f"❌ Could not find <b>{city}, {country}</b>\n\n"
                "Make sure the name is correct (in English) and try again:"
            )
        await message.reply(text)
        return
    
    latitude, longitude, timezone = coords
    
    # Get appropriate calculation method for this country
    from bot.services.aladhan_api import COUNTRY_METHOD_MAP
    prayer_method = COUNTRY_METHOD_MAP.get(country.lower().strip(), "MWL")
    
    # Store in state for confirmation
    await state.update_data(
        city=city,
        country=country,
        latitude=latitude,
        longitude=longitude,
        timezone=timezone
    )
    
    # Get prayer times preview using city/country API (most accurate)
    from datetime import date
    prayer_data = await aladhan.get_prayer_times_by_city(
        city, country, date.today(), method=prayer_method
    )
    
    if prayer_data:
        if lang == "ar":
            text = (
                f"✅ <b>تم العثور على موقعك!</b>\n\n"
                f"📍 <b>{city}, {country}</b>\n"
                f"🕐 المنطقة الزمنية: {timezone}\n\n"
                f"<b>مواقيت الصلاة اليوم:</b>\n"
                f"🌅 الفجر: {prayer_data.fajr}\n"
                f"☀️ الشروق: {prayer_data.sunrise}\n"
                f"🕛 الظهر: {prayer_data.dhuhr}\n"
                f"🌤 العصر: {prayer_data.asr}\n"
                f"🌅 المغرب: {prayer_data.maghrib}\n"
                f"🌙 العشاء: {prayer_data.isha}\n\n"
                "هل هذا صحيح؟"
            )
        else:
            text = (
                f"✅ <b>Location found!</b>\n\n"
                f"📍 <b>{city}, {country}</b>\n"
                f"🕐 Timezone: {timezone}\n\n"
                f"<b>Today's Prayer Times:</b>\n"
                f"🌅 Fajr: {prayer_data.fajr}\n"
                f"☀️ Sunrise: {prayer_data.sunrise}\n"
                f"🕛 Dhuhr: {prayer_data.dhuhr}\n"
                f"🌤 Asr: {prayer_data.asr}\n"
                f"🌅 Maghrib: {prayer_data.maghrib}\n"
                f"🌙 Isha: {prayer_data.isha}\n\n"
                "Is this correct?"
            )
    else:
        if lang == "ar":
            text = f"✅ <b>موقعك: {city}, {country}</b>\n\nهل تريد حفظ هذا الموقع؟"
        else:
            text = f"✅ <b>Location: {city}, {country}</b>\n\nDo you want to save this location?"
    
    confirm_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ نعم / Yes" if lang == "ar" else "✅ Yes",
                callback_data="location:confirm"
            ),
            InlineKeyboardButton(
                text="❌ لا / No" if lang == "ar" else "❌ No",
                callback_data="location:cancel"
            )
        ]
    ])
    
    await state.set_state(LocationSetup.confirming)
    await message.reply(text, reply_markup=confirm_keyboard)


@router.message(StateFilter(LocationSetup.waiting_for_location), F.location)
async def process_shared_location(message: Message, state: FSMContext) -> None:
    """Process shared GPS location."""
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    
    location = message.location
    latitude = location.latitude
    longitude = location.longitude
    
    # Get prayer times to verify location
    aladhan = get_aladhan_service()
    from datetime import date
    prayer_data = await aladhan.get_prayer_times(
        latitude, longitude, date.today()
    )
    
    # Store in state
    await state.update_data(
        latitude=latitude,
        longitude=longitude,
        city="",
        country="",
        timezone=prayer_data.timezone if prayer_data else "UTC"
    )
    
    if prayer_data:
        if lang == "ar":
            text = (
                f"✅ <b>تم استلام موقعك!</b>\n\n"
                f"🌐 الإحداثيات: {latitude:.4f}, {longitude:.4f}\n\n"
                f"<b>مواقيت الصلاة اليوم:</b>\n"
                f"🌅 الفجر: {prayer_data.fajr}\n"
                f"☀️ الشروق: {prayer_data.sunrise}\n"
                f"🕛 الظهر: {prayer_data.dhuhr}\n"
                f"🌤 العصر: {prayer_data.asr}\n"
                f"🌅 المغرب: {prayer_data.maghrib}\n"
                f"🌙 العشاء: {prayer_data.isha}\n\n"
                "هل تريد حفظ هذا الموقع؟"
            )
        else:
            text = (
                f"✅ <b>Location received!</b>\n\n"
                f"🌐 Coordinates: {latitude:.4f}, {longitude:.4f}\n\n"
                f"<b>Today's Prayer Times:</b>\n"
                f"🌅 Fajr: {prayer_data.fajr}\n"
                f"☀️ Sunrise: {prayer_data.sunrise}\n"
                f"🕛 Dhuhr: {prayer_data.dhuhr}\n"
                f"🌤 Asr: {prayer_data.asr}\n"
                f"🌅 Maghrib: {prayer_data.maghrib}\n"
                f"🌙 Isha: {prayer_data.isha}\n\n"
                "Do you want to save this location?"
            )
    else:
        if lang == "ar":
            text = f"✅ <b>تم استلام موقعك!</b>\n\nهل تريد حفظ هذا الموقع؟"
        else:
            text = f"✅ <b>Location received!</b>\n\nDo you want to save this location?"
    
    confirm_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ نعم / Yes",
                callback_data="location:confirm"
            ),
            InlineKeyboardButton(
                text="❌ لا / No",
                callback_data="location:cancel"
            )
        ]
    ])
    
    await state.set_state(LocationSetup.confirming)
    await message.reply(text, reply_markup=confirm_keyboard, reply_to_message_id=None)


@router.message(StateFilter(LocationSetup.waiting_for_location))
async def process_location_cancel_text(message: Message, state: FSMContext) -> None:
    """Handle cancel during location sharing."""
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    
    if message.text in ["❌ إلغاء", "❌ Cancel"]:
        await state.clear()
        await message.reply(
            "❌ تم الإلغاء" if lang == "ar" else "❌ Cancelled",
            reply_markup=ReplyKeyboardRemove()
        )


@router.callback_query(F.data == "location:confirm", StateFilter(LocationSetup.confirming))
async def confirm_location(callback: CallbackQuery, state: FSMContext) -> None:
    """Confirm and save user location."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    
    data = await state.get_data()
    
    # Get appropriate prayer method for the country
    from bot.services.aladhan_api import COUNTRY_METHOD_MAP
    country = data.get("country", "")
    prayer_method = COUNTRY_METHOD_MAP.get(country.lower().strip(), "MWL")
    
    # Save to database
    await db.create_or_update_user_settings(
        user_id=user_id,
        latitude=data.get("latitude"),
        longitude=data.get("longitude"),
        city=data.get("city"),
        country=country,
        timezone=data.get("timezone"),
        prayer_method=prayer_method,
        notifications_enabled=True
    )
    
    await state.clear()
    
    if lang == "ar":
        text = (
            "✅ <b>تم حفظ موقعك بنجاح!</b>\n\n"
            "الآن يمكنك:\n"
            "• عرض مواقيت الصلاة: /prayers\n"
            "• تفعيل الإشعارات: /notifications\n"
            "• عرض إعداداتك: /mysettings"
        )
    else:
        text = (
            "✅ <b>Location saved successfully!</b>\n\n"
            "Now you can:\n"
            "• View prayer times: /prayers\n"
            "• Enable notifications: /notifications\n"
            "• View your settings: /mysettings"
        )
    
    await callback.message.edit_text(text)
    await callback.answer("✅ تم الحفظ!" if lang == "ar" else "✅ Saved!")
    logger.info(f"User {user_id} saved location: {data.get('city')}, {data.get('country')}")


@router.callback_query(F.data == "location:cancel")
async def cancel_location(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel location setup."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    
    await state.clear()
    await callback.message.edit_text(
        "❌ تم إلغاء إعداد الموقع" if lang == "ar" else "❌ Location setup cancelled"
    )
    await callback.answer()


@router.message(Command("notifications", "إشعارات", "تنبيهات"))
async def cmd_notifications(message: Message) -> None:
    """Handle /notifications command - manage notification settings."""
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    
    # Check if user has location set
    settings = await db.get_user_settings(user_id)
    
    if not settings or not settings.get("latitude"):
        if lang == "ar":
            text = (
                "⚠️ <b>يجب تحديد موقعك أولاً!</b>\n\n"
                "لتلقي الإشعارات، نحتاج لمعرفة موقعك لحساب مواقيت الصلاة.\n\n"
                "استخدم /setlocation لتحديد موقعك."
            )
        else:
            text = (
                "⚠️ <b>You need to set your location first!</b>\n\n"
                "To receive notifications, we need your location to calculate prayer times.\n\n"
                "Use /setlocation to set your location."
            )
        await message.reply(text)
        return
    
    # Create default settings if not exist
    if not settings.get("notifications_enabled"):
        settings = {
            "notifications_enabled": 0,
            "prayer_notifications": 1,
            "adhkar_notifications": 1,
            "jumuah_notifications": 1,
            "quran_notifications": 0,
            "hadith_notifications": 0,
        }
    
    if lang == "ar":
        text = (
            "🔔 <b>إعدادات الإشعارات</b>\n\n"
            "اختر الإشعارات التي تريد تلقيها:"
        )
    else:
        text = (
            "🔔 <b>Notification Settings</b>\n\n"
            "Choose which notifications you want to receive:"
        )
    
    await message.reply(
        text,
        reply_markup=get_notifications_keyboard(settings, lang)
    )


@router.callback_query(F.data.startswith("notif:"))
async def process_notification_toggle(callback: CallbackQuery) -> None:
    """Process notification setting toggle."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    
    parts = callback.data.split(":")
    setting_type = parts[1]
    
    if setting_type == "done":
        await callback.message.edit_text(
            "✅ تم حفظ إعدادات الإشعارات!" if lang == "ar" else "✅ Notification settings saved!"
        )
        await callback.answer()
        return
    
    new_value = int(parts[2]) == 1
    
    # Update the specific setting
    if setting_type == "master":
        await db.update_user_notification_settings(user_id, notifications_enabled=new_value)
    elif setting_type == "prayer":
        await db.update_user_notification_settings(user_id, prayer_notifications=new_value)
    elif setting_type == "adhkar":
        await db.update_user_notification_settings(user_id, adhkar_notifications=new_value)
    elif setting_type == "jumuah":
        await db.update_user_notification_settings(user_id, jumuah_notifications=new_value)
    elif setting_type == "quran":
        await db.update_user_notification_settings(user_id, quran_notifications=new_value)
    elif setting_type == "hadith":
        await db.update_user_notification_settings(user_id, hadith_notifications=new_value)
    
    # Refresh settings and keyboard
    settings = await db.get_user_settings(user_id)
    
    if lang == "ar":
        text = (
            "🔔 <b>إعدادات الإشعارات</b>\n\n"
            "اختر الإشعارات التي تريد تلقيها:"
        )
    else:
        text = (
            "🔔 <b>Notification Settings</b>\n\n"
            "Choose which notifications you want to receive:"
        )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_notifications_keyboard(settings, lang)
    )
    await callback.answer()


@router.message(Command("mysettings", "إعداداتي"))
async def cmd_my_settings(message: Message) -> None:
    """Handle /mysettings command - show user's current settings."""
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    
    settings = await db.get_user_settings(user_id)
    
    if not settings:
        if lang == "ar":
            text = (
                "⚙️ <b>إعداداتك</b>\n\n"
                "لم يتم إعداد أي إعدادات بعد.\n\n"
                "استخدم:\n"
                "• /setlocation - لتحديد موقعك\n"
                "• /notifications - لإدارة الإشعارات\n"
                "• /lang - لتغيير اللغة"
            )
        else:
            text = (
                "⚙️ <b>Your Settings</b>\n\n"
                "No settings configured yet.\n\n"
                "Use:\n"
                "• /setlocation - Set your location\n"
                "• /notifications - Manage notifications\n"
                "• /lang - Change language"
            )
    else:
        location_str = ""
        if settings.get("city") and settings.get("country"):
            location_str = f"{settings['city']}, {settings['country']}"
        elif settings.get("latitude"):
            location_str = f"({settings['latitude']:.4f}, {settings['longitude']:.4f})"
        else:
            location_str = "غير محدد" if lang == "ar" else "Not set"
        
        notif_status = "✅ مفعلة" if settings.get("notifications_enabled") else "❌ معطلة"
        if lang != "ar":
            notif_status = "✅ Enabled" if settings.get("notifications_enabled") else "❌ Disabled"
        
        if lang == "ar":
            text = (
                "⚙️ <b>إعداداتك</b>\n\n"
                f"📍 <b>الموقع:</b> {location_str}\n"
                f"🕐 <b>المنطقة الزمنية:</b> {settings.get('timezone', 'غير محدد')}\n"
                f"🔔 <b>الإشعارات:</b> {notif_status}\n\n"
                "<b>للتعديل:</b>\n"
                "• /setlocation - تغيير الموقع\n"
                "• /notifications - إدارة الإشعارات\n"
                "• /lang - تغيير اللغة"
            )
        else:
            text = (
                "⚙️ <b>Your Settings</b>\n\n"
                f"📍 <b>Location:</b> {location_str}\n"
                f"🕐 <b>Timezone:</b> {settings.get('timezone', 'Not set')}\n"
                f"🔔 <b>Notifications:</b> {notif_status}\n\n"
                "<b>To edit:</b>\n"
                "• /setlocation - Change location\n"
                "• /notifications - Manage notifications\n"
                "• /lang - Change language"
            )
    
    await message.reply(text)


@router.message(Command("feedback"))
async def cmd_feedback(message: Message, config, bot) -> None:
    """
    Handle /feedback command.
    
    Allows users to send feedback/suggestions to the admin.
    Usage: /feedback [message]
    
    Args:
        message: The incoming message.
        config: Application configuration.
        bot: Bot instance for sending to admin.
    """
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    
    logger.info(f"Feedback command from user {user_id}")
    
    # Extract feedback message
    feedback_text = message.text.replace("/feedback", "", 1).strip()
    
    if not feedback_text:
        if lang == "ar":
            await message.reply(
                "💬 <b>إرسال ملاحظاتك</b>\n\n"
                "استخدم هذا الأمر لإرسال اقتراحات أو ملاحظات للمشرف.\n\n"
                "الاستخدام: /feedback [رسالتك]\n\n"
                "مثال:\n"
                "<code>/feedback أقترح إضافة ميزة البحث في الأحاديث</code>"
            )
        else:
            await message.reply(
                "💬 <b>Send Your Feedback</b>\n\n"
                "Use this command to send suggestions or feedback to the admin.\n\n"
                "Usage: /feedback [your message]\n\n"
                "Example:\n"
                "<code>/feedback I suggest adding a hadith search feature</code>"
            )
        return
    
    # Get user info
    user = message.from_user
    user_name = user.first_name or "Unknown"
    username = f"@{user.username}" if user.username else "No username"
    
    # Format message for admin
    admin_message = (
        "📬 <b>New Feedback Received</b>\n\n"
        f"👤 <b>From:</b> {user_name}\n"
        f"🆔 <b>User ID:</b> <code>{user_id}</code>\n"
        f"📧 <b>Username:</b> {username}\n\n"
        f"💬 <b>Message:</b>\n"
        f"{feedback_text}"
    )
    
    try:
        # Send to all admins
        sent_count = 0
        for admin_id in config.admin_ids:
            try:
                await bot.send_message(chat_id=admin_id, text=admin_message)
                sent_count += 1
            except Exception as e:
                logger.error(f"Failed to send feedback to admin {admin_id}: {e}")
        
        if sent_count > 0:
            if lang == "ar":
                await message.reply(
                    "✅ <b>تم إرسال ملاحظاتك!</b>\n\n"
                    "شكراً لك على المشاركة. سيتم مراجعة رسالتك قريباً."
                )
            else:
                await message.reply(
                    "✅ <b>Feedback Sent!</b>\n\n"
                    "Thank you for your input. Your message will be reviewed soon."
                )
            logger.info(f"Feedback from user {user_id} sent to {sent_count} admin(s)")
        else:
            raise Exception("Failed to send to any admin")
            
    except Exception as e:
        logger.error(f"Error sending feedback: {e}", exc_info=True)
        if lang == "ar":
            await message.reply("❌ حدث خطأ أثناء إرسال ملاحظاتك. يرجى المحاولة لاحقاً.")
        else:
            await message.reply("❌ An error occurred while sending your feedback. Please try again later.")
