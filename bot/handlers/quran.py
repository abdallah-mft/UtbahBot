"""
Quran Handlers Module (Phase 2)

Handles Quran-related commands and interactions:
- Daily ayah posts (/quran)
- Ayah lookup (/ayah)
- Tafsir requests (inline button)
- Quran search (/searchquran)
- Favorites (/favorite, /myfavorites)

Supports bilingual Arabic/English display.
"""

import logging
import re
import aiohttp

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

from bot.database.models import (
    get_quran_ayah, get_random_quran_ayah, get_next_quran_ayah,
    get_tafsir, get_setting, set_setting, get_user_language,
    get_quran_ayah_count, search_quran, add_favorite_ayah,
    remove_favorite_ayah, get_user_favorites, is_favorite,
    get_favorites_count, save_tafsir_from_api,
    get_surah_by_number, search_surah_by_name, get_all_surahs
)
from bot.utils.formatting import format_quran_verse, format_tafsir, format_error_message
from bot.utils.localization import Messages, DEFAULT_LANGUAGE

logger = logging.getLogger(__name__)

# Create router for Quran handlers
router = Router(name="quran")

# Tafsir API configuration
TAFSIR_API_BASE = "http://api.quran-tafseer.com"


async def fetch_tafsir_from_api(surah: int, ayah: int, tafsir_id: int = 1) -> dict:
    """
    Fetch tafsir from the Quran Tafseer API.
    
    Args:
        surah: Surah number.
        ayah: Ayah number.
        tafsir_id: Tafsir source ID (1 = Ibn Kathir, 2 = Tabari, etc.)
        
    Returns:
        Tafsir data dictionary or None.
    """
    try:
        url = f"{TAFSIR_API_BASE}/tafseer/{tafsir_id}/{surah}/{ayah}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    return data
                else:
                    logger.warning(f"Tafsir API returned status {response.status}")
                    return None
    except Exception as e:
        logger.error(f"Error fetching tafsir: {e}")
        return None


def create_quran_keyboard(surah: int, ayah: int, lang: str, is_fav: bool = False) -> InlineKeyboardMarkup:
    """Create inline keyboard with tafsir and favorite buttons."""
    buttons = []
    
    # Tafsir button
    tafsir_text = "📖 التفسير" if lang == "ar" else "📖 Tafsir"
    buttons.append([InlineKeyboardButton(
        text=tafsir_text,
        callback_data=f"tafsir:{surah}:{ayah}"
    )])
    
    # Favorite button
    if is_fav:
        fav_text = "❤️ إزالة من المفضلة" if lang == "ar" else "❤️ Remove from Favorites"
        fav_callback = f"unfav:{surah}:{ayah}"
    else:
        fav_text = "🤍 إضافة للمفضلة" if lang == "ar" else "🤍 Add to Favorites"
        fav_callback = f"fav:{surah}:{ayah}"
    
    buttons.append([InlineKeyboardButton(text=fav_text, callback_data=fav_callback)])
    
    # Random verse button
    random_text = "🔀 آية أخرى" if lang == "ar" else "🔀 Another Verse"
    buttons.append([InlineKeyboardButton(text=random_text, callback_data="random_ayah")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("quran", "ayahofday", "verse"))
async def cmd_quran(message: Message, config) -> None:
    """
    Handle /quran command.
    
    Displays the verse of the day or a random verse if no data loaded.
    
    Args:
        message: The incoming message.
        config: Application configuration.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Quran verse requested by user {user_id}")
    
    try:
        # Check if we have any ayahs
        ayah_count = await get_quran_ayah_count()
        
        if ayah_count == 0:
            # No data loaded yet
            if lang == "ar":
                await message.reply(
                    "لم يتم تحميل بيانات القرآن بعد.\n"
                    "يرجى التواصل مع المشرف."
                )
            else:
                await message.reply(
                    "Quran data has not been loaded yet.\n"
                    "Please contact an administrator."
                )
            return
        
        # Get the last posted ayah ID
        last_id_str = await get_setting("last_quran_ayah_id", "0")
        last_id = int(last_id_str)
        
        # Get next ayah (sequential posting)
        ayah_data = await get_next_quran_ayah(last_id)
        
        if not ayah_data:
            ayah_data = await get_random_quran_ayah()
        
        if not ayah_data:
            await message.reply(format_error_message("not_found", lang))
            return
        
        # Update the last posted ayah ID for next time
        await set_setting("last_quran_ayah_id", str(ayah_data['id']))
        
        # Format the verse
        surah_name = ayah_data['surah_name_ar'] if lang == "ar" else ayah_data['surah_name_en']
        translation = ayah_data.get('translation_en', '')
        
        response = format_quran_verse(
            arabic_text=ayah_data['arabic_text'],
            translation=translation,
            surah_name=surah_name,
            surah_number=ayah_data['surah_number'],
            ayah_number=ayah_data['ayah_number'],
            lang=lang
        )
        
        # Check if this verse is a favorite
        is_fav = await is_favorite(user_id, ayah_data['surah_number'], ayah_data['ayah_number'])
        
        # Create keyboard with tafsir and favorite buttons
        keyboard = create_quran_keyboard(
            ayah_data['surah_number'],
            ayah_data['ayah_number'],
            lang,
            is_fav=is_fav
        )
        
        await message.reply(response, reply_markup=keyboard)
        logger.info(f"Quran verse sent to user {user_id}: {ayah_data['surah_number']}:{ayah_data['ayah_number']}")
        
    except Exception as e:
        logger.error(f"Error getting Quran verse: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.message(Command("ayah"))
async def cmd_ayah(message: Message, config) -> None:
    """
    Handle /ayah command.
    
    Look up a specific verse by surah:ayah reference.
    Usage: /ayah 2:255 or /ayah 2 255
    
    Args:
        message: The incoming message.
        config: Application configuration.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Ayah lookup requested by user {user_id}: {message.text}")
    
    try:
        # Parse the reference
        text = message.text.replace("/ayah", "").strip()
        
        if not text:
            if lang == "ar":
                await message.reply(
                    "الاستخدام: /ayah رقم_السورة:رقم_الآية\n"
                    "مثال: /ayah 2:255"
                )
            else:
                await message.reply(
                    "Usage: /ayah surah:verse\n"
                    "Example: /ayah 2:255"
                )
            return
        
        # Try to parse surah:ayah format
        match = re.match(r'(\d+)[:\s]+(\d+)', text)
        if not match:
            if lang == "ar":
                await message.reply("صيغة غير صحيحة. استخدم: /ayah 2:255")
            else:
                await message.reply("Invalid format. Use: /ayah 2:255")
            return
        
        surah = int(match.group(1))
        ayah = int(match.group(2))
        
        # Validate range
        if not (1 <= surah <= 114):
            if lang == "ar":
                await message.reply("رقم السورة يجب أن يكون بين 1 و 114")
            else:
                await message.reply("Surah number must be between 1 and 114")
            return
        
        # Get the ayah
        ayah_data = await get_quran_ayah(surah, ayah)
        
        if not ayah_data:
            if lang == "ar":
                await message.reply(f"لم يتم العثور على الآية {surah}:{ayah}")
            else:
                await message.reply(f"Verse {surah}:{ayah} not found")
            return
        
        # Format the verse
        surah_name = ayah_data['surah_name_ar'] if lang == "ar" else ayah_data['surah_name_en']
        translation = ayah_data.get('translation_en', '')
        
        response = format_quran_verse(
            arabic_text=ayah_data['arabic_text'],
            translation=translation,
            surah_name=surah_name,
            surah_number=ayah_data['surah_number'],
            ayah_number=ayah_data['ayah_number'],
            lang=lang
        )
        
        # Check if favorite
        is_fav = await is_favorite(user_id, surah, ayah)
        
        # Create keyboard with all buttons
        keyboard = create_quran_keyboard(surah, ayah, lang, is_fav=is_fav)
        
        await message.reply(response, reply_markup=keyboard)
        logger.info(f"Ayah lookup successful: {surah}:{ayah}")
        
    except Exception as e:
        logger.error(f"Error in ayah lookup: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.message(Command("randomayah"))
async def cmd_random_ayah(message: Message, config) -> None:
    """
    Handle /randomayah command.
    
    Returns a random Quran verse.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Random ayah requested by user {user_id}")
    
    try:
        ayah_data = await get_random_quran_ayah()
        
        if not ayah_data:
            await message.reply(format_error_message("not_found", lang))
            return
        
        surah_name = ayah_data['surah_name_ar'] if lang == "ar" else ayah_data['surah_name_en']
        translation = ayah_data.get('translation_en', '')
        
        response = format_quran_verse(
            arabic_text=ayah_data['arabic_text'],
            translation=translation,
            surah_name=surah_name,
            surah_number=ayah_data['surah_number'],
            ayah_number=ayah_data['ayah_number'],
            lang=lang
        )
        
        # Check if favorite
        is_fav = await is_favorite(user_id, ayah_data['surah_number'], ayah_data['ayah_number'])
        
        keyboard = create_quran_keyboard(
            ayah_data['surah_number'],
            ayah_data['ayah_number'],
            lang,
            is_fav=is_fav
        )
        
        await message.reply(response, reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error getting random ayah: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.message(Command("searchquran", "search"))
async def cmd_search_quran(message: Message, config) -> None:
    """
    Handle /searchquran command.
    
    Search Quran verses by keyword.
    Usage: /searchquran [keyword]
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Quran search requested by user {user_id}")
    
    try:
        # Parse the search query
        text = message.text.replace("/searchquran", "").replace("/search", "").strip()
        
        if not text or len(text) < 2:
            if lang == "ar":
                await message.reply(
                    "الاستخدام: /searchquran [كلمة]\n"
                    "مثال: /searchquran الرحمن"
                )
            else:
                await message.reply(
                    "Usage: /searchquran [keyword]\n"
                    "Example: /searchquran mercy"
                )
            return
        
        # Search for ayahs
        results = await search_quran(text, limit=5)
        
        if not results:
            if lang == "ar":
                await message.reply(f"لم يتم العثور على نتائج لـ \"{text}\"")
            else:
                await message.reply(f"No results found for \"{text}\"")
            return
        
        # Build response
        if lang == "ar":
            response = f"<b>🔍 نتائج البحث عن \"{text}\"</b>\n\n"
        else:
            response = f"<b>🔍 Search Results for \"{text}\"</b>\n\n"
        
        for i, ayah in enumerate(results, 1):
            surah_name = ayah['surah_name_ar'] if lang == "ar" else ayah['surah_name_en']
            arabic_text = ayah['arabic_text']
            if len(arabic_text) > 100:
                arabic_text = arabic_text[:100] + "..."
            
            response += f"<b>{i}. {surah_name} ({ayah['surah_number']}:{ayah['ayah_number']})</b>\n"
            response += f"<blockquote>{arabic_text}</blockquote>\n\n"
        
        # Add instructions
        if lang == "ar":
            response += "\nللقراءة: /ayah [سورة:آية]"
        else:
            response += "\nTo read full verse: /ayah [surah:verse]"
        
        await message.reply(response)
        logger.info(f"Search returned {len(results)} results for '{text}'")
        
    except Exception as e:
        logger.error(f"Error in Quran search: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.message(Command("favorite", "fav"))
async def cmd_favorite(message: Message, config) -> None:
    """
    Handle /favorite command.
    
    Add current verse to favorites.
    Usage: /favorite [surah:ayah] or reply to a verse
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        text = message.text.replace("/favorite", "").replace("/fav", "").strip()
        
        if not text:
            if lang == "ar":
                await message.reply(
                    "الاستخدام: /favorite [سورة:آية]\n"
                    "مثال: /favorite 2:255"
                )
            else:
                await message.reply(
                    "Usage: /favorite [surah:verse]\n"
                    "Example: /favorite 2:255"
                )
            return
        
        # Parse surah:ayah
        match = re.match(r'(\d+)[:\s]+(\d+)', text)
        if not match:
            if lang == "ar":
                await message.reply("صيغة غير صحيحة. استخدم: /favorite 2:255")
            else:
                await message.reply("Invalid format. Use: /favorite 2:255")
            return
        
        surah = int(match.group(1))
        ayah = int(match.group(2))
        
        # Check if verse exists
        verse = await get_quran_ayah(surah, ayah)
        if not verse:
            if lang == "ar":
                await message.reply(f"الآية {surah}:{ayah} غير موجودة")
            else:
                await message.reply(f"Verse {surah}:{ayah} not found")
            return
        
        # Add to favorites
        added = await add_favorite_ayah(user_id, surah, ayah)
        
        if added:
            surah_name = verse['surah_name_ar'] if lang == "ar" else verse['surah_name_en']
            if lang == "ar":
                await message.reply(f"✅ تمت إضافة {surah_name} ({surah}:{ayah}) إلى المفضلة")
            else:
                await message.reply(f"✅ Added {surah_name} ({surah}:{ayah}) to favorites")
        else:
            if lang == "ar":
                await message.reply("هذه الآية موجودة بالفعل في المفضلة")
            else:
                await message.reply("This verse is already in your favorites")
        
    except Exception as e:
        logger.error(f"Error adding favorite: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.message(Command("myfavorites", "favorites", "favs"))
async def cmd_my_favorites(message: Message, config) -> None:
    """
    Handle /myfavorites command.
    
    Show user's favorite verses.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        favorites = await get_user_favorites(user_id, limit=10)
        
        if not favorites:
            if lang == "ar":
                await message.reply(
                    "ليس لديك آيات محفوظة بعد.\n\n"
                    "استخدم /favorite [سورة:آية] لإضافة آية للمفضلة."
                )
            else:
                await message.reply(
                    "You don't have any favorites yet.\n\n"
                    "Use /favorite [surah:verse] to add a verse to favorites."
                )
            return
        
        count = await get_favorites_count(user_id)
        
        if lang == "ar":
            response = f"<b>❤️ آياتي المفضلة ({count})</b>\n\n"
        else:
            response = f"<b>❤️ My Favorites ({count})</b>\n\n"
        
        for i, ayah in enumerate(favorites, 1):
            surah_name = ayah['surah_name_ar'] if lang == "ar" else ayah['surah_name_en']
            arabic_text = ayah['arabic_text']
            if len(arabic_text) > 80:
                arabic_text = arabic_text[:80] + "..."
            
            response += f"<b>{i}. {surah_name} ({ayah['surah_number']}:{ayah['ayah_number']})</b>\n"
            response += f"{arabic_text}\n\n"
        
        if count > 10:
            if lang == "ar":
                response += f"\n...و {count - 10} آيات أخرى"
            else:
                response += f"\n...and {count - 10} more verses"
        
        await message.reply(response)
        
    except Exception as e:
        logger.error(f"Error getting favorites: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.callback_query(F.data == "random_ayah")
async def callback_random_ayah(callback: CallbackQuery) -> None:
    """Handle random ayah button callback."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        ayah_data = await get_random_quran_ayah()
        
        if not ayah_data:
            await callback.answer(Messages.get("error_not_found", lang), show_alert=True)
            return
        
        surah_name = ayah_data['surah_name_ar'] if lang == "ar" else ayah_data['surah_name_en']
        translation = ayah_data.get('translation_en', '')
        
        response = format_quran_verse(
            arabic_text=ayah_data['arabic_text'],
            translation=translation,
            surah_name=surah_name,
            surah_number=ayah_data['surah_number'],
            ayah_number=ayah_data['ayah_number'],
            lang=lang
        )
        
        # Check if favorite
        is_fav = await is_favorite(user_id, ayah_data['surah_number'], ayah_data['ayah_number'])
        
        keyboard = create_quran_keyboard(
            ayah_data['surah_number'],
            ayah_data['ayah_number'],
            lang,
            is_fav=is_fav
        )
        
        # Edit the message with new verse
        await callback.message.edit_text(response, reply_markup=keyboard)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error in random ayah callback: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data.startswith("fav:"))
async def callback_add_favorite(callback: CallbackQuery) -> None:
    """Handle add to favorites button callback."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        _, surah_str, ayah_str = callback.data.split(":")
        surah = int(surah_str)
        ayah = int(ayah_str)
        
        added = await add_favorite_ayah(user_id, surah, ayah)
        
        if added:
            if lang == "ar":
                await callback.answer("✅ تمت الإضافة للمفضلة", show_alert=False)
            else:
                await callback.answer("✅ Added to favorites", show_alert=False)
        else:
            if lang == "ar":
                await callback.answer("موجودة بالفعل في المفضلة", show_alert=False)
            else:
                await callback.answer("Already in favorites", show_alert=False)
        
        # Update the keyboard to show remove option
        keyboard = create_quran_keyboard(surah, ayah, lang, is_fav=True)
        await callback.message.edit_reply_markup(reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error adding favorite: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data.startswith("unfav:"))
async def callback_remove_favorite(callback: CallbackQuery) -> None:
    """Handle remove from favorites button callback."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        _, surah_str, ayah_str = callback.data.split(":")
        surah = int(surah_str)
        ayah = int(ayah_str)
        
        removed = await remove_favorite_ayah(user_id, surah, ayah)
        
        if removed:
            if lang == "ar":
                await callback.answer("❌ تمت الإزالة من المفضلة", show_alert=False)
            else:
                await callback.answer("❌ Removed from favorites", show_alert=False)
        else:
            if lang == "ar":
                await callback.answer("غير موجودة في المفضلة", show_alert=False)
            else:
                await callback.answer("Not in favorites", show_alert=False)
        
        # Update the keyboard to show add option
        keyboard = create_quran_keyboard(surah, ayah, lang, is_fav=False)
        await callback.message.edit_reply_markup(reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error removing favorite: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data.startswith("tafsir:"))
async def callback_tafsir(callback: CallbackQuery) -> None:
    """
    Handle tafsir button callback.
    
    Fetches tafsir from API for Ibn Kathir, Al-Tabari, and Al-Qurtubi.
    Handles message splitting if combined tafsir is too long.
    """
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        # Parse callback data
        _, surah_str, ayah_str = callback.data.split(":")
        surah = int(surah_str)
        ayah = int(ayah_str)
        
        logger.info(f"Tafsir requested for {surah}:{ayah} by user {user_id}")
        
        # Show loading message
        await callback.answer("جاري جلب التفاسير..." if lang == "ar" else "Fetching tafsirs...", show_alert=False)
        
        # Tafsir sources: 1=Ibn Kathir, 2=Al-Tabari, 3=Al-Qurtubi, 4=Al-Baghawi
        tafsir_sources = [
            {"id": 1, "name_ar": "تفسير ابن كثير", "name_en": "Ibn Kathir"},
            {"id": 2, "name_ar": "تفسير الطبري", "name_en": "Al-Tabari"},
            {"id": 3, "name_ar": "تفسير القرطبي", "name_en": "Al-Qurtubi"},
            {"id": 4, "name_ar": "تفسير البغوي", "name_en": "Al-Baghawi"}
        ]
        
        tafsir_results = []
        
        # Fetch all 3 tafsirs
        for source in tafsir_sources:
            # Check cache first
            tafsir_data = await get_tafsir(surah, ayah, tafsir_id=source["id"], language='ar')
            
            if not tafsir_data:
                # Fetch from API
                api_data = await fetch_tafsir_from_api(surah, ayah, tafsir_id=source["id"])
                
                if api_data and 'text' in api_data:
                    # Cache the tafsir
                    await save_tafsir_from_api(
                        surah=surah,
                        ayah=ayah,
                        tafsir_text=api_data['text'],
                        source=source["name_ar"],
                        tafsir_id=source["id"],
                        language="ar"
                    )
                    
                    tafsir_data = {
                        'tafsir_text': api_data['text'],
                        'source': source["name_ar"]
                    }
            
            if tafsir_data and tafsir_data.get('tafsir_text'):
                tafsir_results.append({
                    'text': tafsir_data['tafsir_text'],
                    'source': tafsir_data.get('source', source["name_ar"])
                })
        
        if not tafsir_results:
            if lang == "ar":
                await callback.message.reply("❌ التفسير غير متوفر حالياً لهذه الآية")
            else:
                await callback.message.reply("❌ Tafsir not available for this verse")
            return
        
        # Build combined message
        header = (
            f"📖 <b>التفسير - سورة {surah} آية {ayah}</b>\n"
            f"<b>Tafsir - Surah {surah}:{ayah}</b>\n\n"
        )
        
        # Telegram message limit is 4096 characters
        MAX_MESSAGE_LENGTH = 4000  # Leave some margin
        
        # Split long tafsir texts into chunks
        def split_text(text: str, max_length: int) -> list:
            """Split text into chunks at sentence boundaries."""
            if len(text) <= max_length:
                return [text]
            
            chunks = []
            current = ""
            
            # Split by sentences (Arabic and English)
            sentences = text.replace('. ', '.|').replace('؛ ', '؛|').replace('، ', '،|').split('|')
            
            for sentence in sentences:
                if len(current) + len(sentence) <= max_length:
                    current += sentence
                else:
                    if current:
                        chunks.append(current)
                    # If single sentence is too long, force split
                    if len(sentence) > max_length:
                        for i in range(0, len(sentence), max_length):
                            chunks.append(sentence[i:i+max_length])
                        current = ""
                    else:
                        current = sentence
            
            if current:
                chunks.append(current)
            
            return chunks
        
        # Prepare messages
        messages = []
        current_message = header
        
        for tafsir in tafsir_results:
            tafsir_header = f"{'─' * 40}\n📚 <b>{tafsir['source']}</b>\n\n"
            tafsir_text = tafsir['text']
            
            # Calculate available space
            available = MAX_MESSAGE_LENGTH - len(current_message) - len(tafsir_header)
            
            # If tafsir fits in current message
            if len(tafsir_text) <= available:
                current_message += tafsir_header + tafsir_text + "\n\n"
            else:
                # Save current message if it has content
                if current_message != header:
                    messages.append(current_message)
                
                # Split long tafsir
                text_chunks = split_text(tafsir_text, MAX_MESSAGE_LENGTH - len(header) - len(tafsir_header) - 50)
                
                for i, chunk in enumerate(text_chunks):
                    part_indicator = f" (الجزء {i+1}/{len(text_chunks)})" if len(text_chunks) > 1 else ""
                    msg = header + tafsir_header.replace("</b>", f"{part_indicator}</b>") + chunk + "\n\n"
                    messages.append(msg)
                
                # Start fresh
                current_message = header
        
        # Add remaining content
        if current_message != header:
            messages.append(current_message)
        
        # Send all messages
        for idx, msg in enumerate(messages):
            await callback.message.reply(msg)
            logger.info(f"Tafsir message part {idx+1}/{len(messages)} sent for {surah}:{ayah}")
        
        logger.info(f"Tafsir(s) sent for {surah}:{ayah} - {len(tafsir_results)} sources")
        
    except Exception as e:
        logger.error(f"Error getting tafsir: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.message(Command("surah"))
async def cmd_surah(message: Message, config) -> None:
    """
    Handle /surah command.
    
    Look up surah by number or name (bidirectional):
    - /surah 2 → Returns "البقرة - Al-Baqarah"
    - /surah Baqarah → Returns "Surah 2"
    - /surah البقرة → Returns "Surah 2"
    
    Args:
        message: The incoming message.
        config: Application configuration.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Surah lookup requested by user {user_id}: {message.text}")
    
    try:
        # Parse the query
        query = message.text.replace("/surah", "").strip()
        
        if not query:
            # Show usage
            if lang == "ar":
                await message.reply(
                    "📖 <b>البحث عن السور</b>\n\n"
                    "الاستخدام:\n"
                    "• /surah 2 - البحث برقم السورة\n"
                    "• /surah البقرة - البحث باسم السورة\n"
                    "• /surah Baqarah - Search by English name\n\n"
                    "مثال: /surah الفاتحة"
                )
            else:
                await message.reply(
                    "📖 <b>Surah Lookup</b>\n\n"
                    "Usage:\n"
                    "• /surah 2 - Lookup by surah number\n"
                    "• /surah Baqarah - Search by English name\n"
                    "• /surah البقرة - Search by Arabic name\n\n"
                    "Example: /surah Fatiha"
                )
            return
        
        # Check if query is a number
        if query.isdigit():
            surah_num = int(query)
            
            if surah_num < 1 or surah_num > 114:
                if lang == "ar":
                    await message.reply("❌ رقم السورة يجب أن يكون بين 1 و 114")
                else:
                    await message.reply("❌ Surah number must be between 1 and 114")
                return
            
            # Lookup by number
            surah_data = await get_surah_by_number(surah_num)
            
            if not surah_data:
                if lang == "ar":
                    await message.reply("❌ لم يتم العثور على السورة. تأكد من تحميل بيانات القرآن.")
                else:
                    await message.reply("❌ Surah not found. Make sure Quran data is loaded.")
                return
            
            # Return the name
            response = (
                f"📖 <b>سورة {surah_num}</b>\n"
                f"<b>Surah {surah_num}</b>\n\n"
                f"🕌 {surah_data['surah_name_ar']}\n"
                f"📚 {surah_data['surah_name_en']}"
            )
            await message.reply(response)
            
        else:
            # Search by name
            results = await search_surah_by_name(query)
            
            if not results:
                if lang == "ar":
                    await message.reply(f"❌ لم يتم العثور على سورة باسم \"{query}\"")
                else:
                    await message.reply(f"❌ No surah found with name \"{query}\"")
                return
            
            # Format results
            if len(results) == 1:
                surah = results[0]
                response = (
                    f"📖 <b>نتيجة البحث</b> | <b>Search Result</b>\n\n"
                    f"📌 <b>رقم السورة:</b> {surah['surah_number']}\n"
                    f"📌 <b>Surah Number:</b> {surah['surah_number']}\n\n"
                    f"🕌 {surah['surah_name_ar']}\n"
                    f"📚 {surah['surah_name_en']}"
                )
            else:
                if lang == "ar":
                    response = f"📖 <b>نتائج البحث عن \"{query}\"</b>\n\n"
                else:
                    response = f"📖 <b>Search results for \"{query}\"</b>\n\n"
                
                for surah in results[:10]:  # Limit to 10 results
                    response += f"• {surah['surah_number']}. {surah['surah_name_ar']} - {surah['surah_name_en']}\n"
                
                if len(results) > 10:
                    if lang == "ar":
                        response += f"\n... و {len(results) - 10} نتيجة أخرى"
                    else:
                        response += f"\n... and {len(results) - 10} more results"
            
            await message.reply(response)
        
        logger.info(f"Surah lookup completed for query: {query}")
        
    except Exception as e:
        logger.error(f"Error in surah lookup: {e}", exc_info=True)
        if lang == "ar":
            await message.reply("❌ حدث خطأ أثناء البحث")
        else:
            await message.reply("❌ An error occurred during search")
