"""
Hadith Handlers Module (Phase 2)

Handles Hadith-related commands and interactions:
- Daily hadith posts (/hadith)
- Hadith lookup by collection

Only displays Sahih or Hasan authenticated hadith.
Supports bilingual Arabic/English display.
"""

import logging

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.exceptions import TelegramBadRequest

from bot.database.models import (
    get_random_hadith, get_next_hadith, get_hadith_by_id,
    get_setting, set_setting, get_user_language, get_hadith_count
)
from bot.utils.formatting import format_hadith, format_error_message
from bot.utils.localization import Messages, DEFAULT_LANGUAGE

logger = logging.getLogger(__name__)

# Create router for Hadith handlers
router = Router(name="hadith")


def create_hadith_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Create inline keyboard with 'Another Hadith' button."""
    random_text = "🔀 حديث آخر" if lang == "ar" else "🔀 Another Hadith"
    buttons = [[InlineKeyboardButton(text=random_text, callback_data="random_hadith")]]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def send_hadith_safe(message: Message, hadith_data: dict, lang: str):
    """Helper to send hadith safely, handling long messages."""
    translation = hadith_data.get('translation_en', '')
    
    # Try standard format first
    response = format_hadith(
        arabic_text=hadith_data['arabic_text'],
        translation=translation,
        source=hadith_data['source'],
        grade=hadith_data['grade'],
        narrator=hadith_data.get('narrator'),
        lang=lang
    )
    
    keyboard = create_hadith_keyboard(lang)
    
    if len(response) <= 4000:
        await message.reply(response, reply_markup=keyboard)
    else:
        # Split message if too long
        header = Messages.get("hadith_of_day", lang)
        
        # Part 1: Arabic
        part1 = f"{header}\n\n<blockquote>{hadith_data['arabic_text']}</blockquote>"
        if len(part1) > 4000:
             part1 = part1[:4000] + "..."
        await message.reply(part1)
        
        # Part 2: Info & Translation
        source_label = Messages.get("hadith_source", lang)
        grade_label = Messages.get("hadith_grade", lang)
        
        grade = hadith_data['grade']
        if grade.lower() == "sahih":
            grade_text = Messages.get("hadith_sahih", lang)
        elif grade.lower() == "hasan":
            grade_text = Messages.get("hadith_hasan", lang)
        else:
            grade_text = grade
            
        part2 = ""
        if translation:
            part2 += f"<i>{translation}</i>\n\n"
            
        part2 += f"{source_label}: {hadith_data['source']}\n"
        part2 += f"{grade_label}: {grade_text}"
        
        if hadith_data.get('narrator'):
            part2 += f"\nNarrator: {hadith_data['narrator']}" if lang != "ar" else f"\nالراوي: {hadith_data['narrator']}"
            
        if len(part2) > 4000:
             part2 = part2[:4000] + "..."
             
        await message.reply(part2, reply_markup=keyboard)


@router.message(Command("hadith", "hadithofday"))
async def cmd_hadith(message: Message, config) -> None:
    """
    Handle /hadith command.
    
    Displays the hadith of the day or a random authenticated hadith.
    
    Args:
        message: The incoming message.
        config: Application configuration.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Hadith requested by user {user_id}")
    
    try:
        # Check if we have any hadith
        hadith_count = await get_hadith_count()
        
        if hadith_count == 0:
            # No data loaded yet
            if lang == "ar":
                await message.reply(
                    "لم يتم تحميل بيانات الحديث بعد.\n"
                    "يرجى التواصل مع المشرف."
                )
            else:
                await message.reply(
                    "Hadith data has not been loaded yet.\n"
                    "Please contact an administrator."
                )
            return
        
        # Get the last posted hadith ID
        last_id_str = await get_setting("last_hadith_id", "0")
        last_id = int(last_id_str)
        
        # Get next hadith (sequential posting)
        hadith_data = await get_next_hadith(last_id)
        
        if not hadith_data:
            hadith_data = await get_random_hadith()
        
        if not hadith_data:
            await message.reply(format_error_message("not_found", lang))
            return
        
        await send_hadith_safe(message, hadith_data, lang)
        logger.info(f"Hadith sent to user {user_id}: ID {hadith_data['id']}")
        
    except Exception as e:
        logger.error(f"Error getting hadith: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.message(Command("randomhadith"))
async def cmd_random_hadith(message: Message, config) -> None:
    """
    Handle /randomhadith command.
    
    Displays a random authenticated hadith.
    
    Args:
        message: The incoming message.
        config: Application configuration.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Random hadith requested by user {user_id}")
    
    try:
        # Get random hadith (only Sahih or Hasan)
        hadith_data = await get_random_hadith()
        
        if not hadith_data:
            if lang == "ar":
                await message.reply("لا توجد أحاديث متاحة حالياً.")
            else:
                await message.reply("No hadith available at the moment.")
            return
        
        # Format the hadith
        translation = hadith_data.get('translation_en', '')
        
        response = format_hadith(
            arabic_text=hadith_data['arabic_text'],
            translation=translation,
            source=hadith_data['source'],
            grade=hadith_data['grade'],
            narrator=hadith_data.get('narrator'),
            lang=lang
        )
        
        # Create keyboard with "Another Hadith" button
        keyboard = create_hadith_keyboard(lang)
        
        await send_hadith_safe(message, hadith_data, lang)
        logger.info(f"Random hadith sent to user {user_id}")
        
    except Exception as e:
        logger.error(f"Error getting random hadith: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.callback_query(F.data == "random_hadith")
async def callback_random_hadith(callback: CallbackQuery) -> None:
    """
    Handle 'Another Hadith' button click.
    """
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        hadith_data = await get_random_hadith()
        
        if not hadith_data:
            await callback.answer(Messages.get("error_not_found", lang), show_alert=True)
            return
        
        # Check formatting length
        translation = hadith_data.get('translation_en', '')
        response = format_hadith(
            arabic_text=hadith_data['arabic_text'],
            translation=translation,
            source=hadith_data['source'],
            grade=hadith_data['grade'],
            narrator=hadith_data.get('narrator'),
            lang=lang
        )
        
        keyboard = create_hadith_keyboard(lang)
        
        if len(response) <= 4000:
            await callback.message.edit_text(response, reply_markup=keyboard)
        else:
            # Too long for edit, delete and send new
            await callback.message.delete()
            await send_hadith_safe(callback.message, hadith_data, lang)
            
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error in random hadith callback: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)