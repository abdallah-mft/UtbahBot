"""
Formatting Utilities Module

Contains functions for formatting messages sent by the bot.
Ensures consistent styling across all bot communications.

Design principles:
- Bilingual support (Arabic primary, English secondary)
- No emojis by default (as per specification)
- Respectful, non-spammy communication
- Clear and readable formatting
"""

from datetime import date, datetime
from typing import Dict, Optional

from bot.utils.localization import Messages, DEFAULT_LANGUAGE


def format_prayer_times_message(
    prayer_times,
    date: date,
    timezone: str,
    lang: str = DEFAULT_LANGUAGE
) -> str:
    """
    Format the prayer times message for display.
    
    Args:
        prayer_times: PrayerTimes object or dictionary.
        date: The date of the prayer times.
        timezone: Timezone name for display.
        lang: Language code ('ar' or 'en').
        
    Returns:
        Formatted HTML message string.
    """
    # Format date based on language
    if lang == "ar":
        # Arabic date format
        days_ar = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
        months_ar = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
                     "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
        day_name = days_ar[date.weekday()]
        month_name = months_ar[date.month - 1]
        date_str = f"{day_name}، {date.day} {month_name} {date.year}"
    else:
        date_str = date.strftime("%A, %d %B %Y")
    
    # Build message
    lines = [
        Messages.get("prayer_times_header", lang),
        f"<i>{date_str}</i>",
        Messages.get("prayer_location", lang),
        "",
    ]
    
    # Add each prayer time
    if hasattr(prayer_times, 'to_dict'):
        times_dict = prayer_times.to_dict()
    else:
        times_dict = prayer_times
    
    for prayer_name, prayer_time in times_dict.items():
        time_str = prayer_time.strftime("%H:%M")
        translated_name = Messages.get_prayer_name(prayer_name, lang)
        lines.append(f"<b>{translated_name}:</b> {time_str}")
    
    lines.append("")
    lines.append(Messages.get("prayer_blessing", lang))
    
    return "\n".join(lines)


def format_prayer_reminder(
    prayer_name: str,
    prayer_time: datetime,
    is_test: bool = False,
    lang: str = DEFAULT_LANGUAGE
) -> str:
    """
    Format a prayer reminder message.
    
    Creates a respectful, non-spammy reminder for a specific prayer.
    
    Args:
        prayer_name: Name of the prayer (English).
        prayer_time: Time of the prayer.
        is_test: Whether this is a test reminder.
        lang: Language code.
        
    Returns:
        Formatted HTML message string.
    """
    time_str = prayer_time.strftime("%H:%M")
    translated_name = Messages.get_prayer_name(prayer_name, lang)
    
    # Get prayer-specific reminder
    reminder_text = Messages.get_prayer_reminder(prayer_name, lang)
    
    # Build message
    if is_test:
        if lang == "ar":
            header = "<b>تذكير تجريبي بالصلاة</b>"
        else:
            header = "<b>Test Prayer Reminder</b>"
    else:
        if lang == "ar":
            header = f"<b>صلاة {translated_name}</b>"
        else:
            header = f"<b>{prayer_name} Prayer</b>"
    
    time_label = Messages.get("time", lang)
    
    message = (
        f"{header}\n"
        f"{time_label}: {time_str}\n\n"
        f"{reminder_text}"
    )
    
    return message


def format_next_prayer_message(
    prayer_name: str,
    prayer_time: datetime,
    time_remaining: str,
    lang: str = DEFAULT_LANGUAGE
) -> str:
    """
    Format the next prayer information message.
    
    Args:
        prayer_name: Name of the next prayer.
        prayer_time: Time of the next prayer.
        time_remaining: Formatted time remaining string.
        lang: Language code.
        
    Returns:
        Formatted HTML message string.
    """
    time_str = prayer_time.strftime("%H:%M")
    translated_name = Messages.get_prayer_name(prayer_name, lang)
    
    next_label = Messages.get("next_prayer", lang)
    time_label = Messages.get("time", lang)
    remaining_label = Messages.get("remaining", lang)
    
    return (
        f"<b>{next_label}: {translated_name}</b>\n"
        f"{time_label}: {time_str}\n"
        f"{remaining_label}: {time_remaining}"
    )


def format_quran_verse(
    arabic_text: str,
    translation: str = "",
    surah_name: str = None,
    surah_number: int = 1,
    ayah_number: int = 1,
    surah_name_ar: str = None,
    surah_name_en: str = None,
    lang: str = DEFAULT_LANGUAGE
) -> str:
    """
    Format a Quran verse for display.
    
    Args:
        arabic_text: Arabic text of the verse.
        translation: Translation of the verse.
        surah_name: Name of the surah (legacy).
        surah_number: Surah number.
        ayah_number: Ayah number.
        surah_name_ar: Arabic surah name.
        surah_name_en: English surah name.
        lang: Language code.
        
    Returns:
        Formatted HTML message.
    """
    header = Messages.get("quran_verse_of_day", lang)
    surah_label = Messages.get("quran_surah", lang)
    ayah_label = Messages.get("quran_ayah", lang)
    
    # Use appropriate surah name based on language
    if surah_name:
        display_name = surah_name
    elif lang == "ar" and surah_name_ar:
        display_name = surah_name_ar
    elif surah_name_en:
        display_name = surah_name_en
    else:
        display_name = str(surah_number)
    
    message = (
        f"{header}\n\n"
        f"<blockquote>{arabic_text}</blockquote>\n\n"
    )
    
    if translation:
        message += f"<i>{translation}</i>\n\n"
    
    message += f"[{surah_label} {display_name} ({surah_number}) - {ayah_label} {ayah_number}]"
    
    return message


def format_hadith(
    arabic_text: str,
    translation: str = "",
    source: str = "",
    grade: str = "",
    narrator: str = None,
    book: str = None,
    number: str = None,
    lang: str = DEFAULT_LANGUAGE
) -> str:
    """
    Format a hadith for display.
    
    Args:
        arabic_text: Arabic text of the hadith.
        translation: Translation of the hadith.
        source: Source collection (e.g., Bukhari, Muslim).
        grade: Authenticity grade.
        narrator: Narrator of the hadith (optional).
        book: Book name (optional).
        number: Hadith number (optional).
        lang: Language code.
        
    Returns:
        Formatted HTML message.
    """
    header = Messages.get("hadith_of_day", lang)
    source_label = Messages.get("hadith_source", lang)
    grade_label = Messages.get("hadith_grade", lang)
    
    # Translate grade
    if grade.lower() == "sahih":
        grade_text = Messages.get("hadith_sahih", lang)
    elif grade.lower() == "hasan":
        grade_text = Messages.get("hadith_hasan", lang)
    else:
        grade_text = grade
    
    message = (
        f"{header}\n\n"
        f"<blockquote>{arabic_text}</blockquote>\n\n"
    )
    
    if translation:
        message += f"<i>{translation}</i>\n\n"
    
    # Build source line
    source_info = source
    if number:
        source_info += f" #{number}"
    
    message += f"{source_label}: {source_info}\n"
    message += f"{grade_label}: {grade_text}"
    
    if narrator:
        if lang == "ar":
            message += f"\nالراوي: {narrator}"
        else:
            message += f"\nNarrator: {narrator}"
    
    return message


def format_tafsir(
    tafsir_text: str,
    source: str,
    surah_name: str,
    ayah_number: int,
    lang: str = DEFAULT_LANGUAGE
) -> str:
    """
    Format tafsir for display.
    
    Args:
        tafsir_text: The tafsir explanation.
        source: Source of the tafsir.
        surah_name: Surah name.
        ayah_number: Ayah number.
        lang: Language code.
        
    Returns:
        Formatted HTML message.
    """
    header = Messages.get("tafsir_title", lang)
    source_label = Messages.get("tafsir_source", lang)
    surah_label = Messages.get("quran_surah", lang)
    ayah_label = Messages.get("quran_ayah", lang)
    
    message = (
        f"{header}\n"
        f"[{surah_label} {surah_name} - {ayah_label} {ayah_number}]\n\n"
        f"{tafsir_text}\n\n"
        f"{source_label}: {source}"
    )
    
    return message


def format_book_info(
    title: str,
    author: str,
    category: str,
    language: str,
    description: str = None,
    lang: str = DEFAULT_LANGUAGE
) -> str:
    """
    Format book information for display.
    
    Args:
        title: Book title.
        author: Author name.
        category: Book category.
        language: Book language.
        description: Book description (optional).
        lang: UI language code.
        
    Returns:
        Formatted HTML message.
    """
    category_translated = Messages.get_category_name(category, lang)
    
    if lang == "ar":
        message = (
            f"<b>{title}</b>\n\n"
            f"المؤلف: {author}\n"
            f"القسم: {category_translated}\n"
            f"اللغة: {language}"
        )
        if description:
            message += f"\n\n{description}"
    else:
        message = (
            f"<b>{title}</b>\n\n"
            f"Author: {author}\n"
            f"Category: {category_translated}\n"
            f"Language: {language}"
        )
        if description:
            message += f"\n\n{description}"
    
    return message


def format_admin_notification(
    action: str,
    admin_name: str,
    details: str = None
) -> str:
    """
    Format an admin action notification.
    
    Args:
        action: The action performed.
        admin_name: Name of the admin.
        details: Additional details (optional).
        
    Returns:
        Formatted HTML message string.
    """
    message = (
        f"<b>Admin Action</b>\n"
        f"Admin: {admin_name}\n"
        f"Action: {action}"
    )
    
    if details:
        message += f"\nDetails: {details}"
    
    return message


def format_error_message(error_type: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """
    Format an error message for users.
    
    Args:
        error_type: Type of error that occurred.
        lang: Language code.
        
    Returns:
        Formatted error message string.
    """
    return Messages.get("error_general", lang)


def escape_html(text: str) -> str:
    """
    Escape HTML special characters in text.
    
    Args:
        text: Text to escape.
        
    Returns:
        Escaped text safe for HTML parsing.
    """
    return (
        text
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
