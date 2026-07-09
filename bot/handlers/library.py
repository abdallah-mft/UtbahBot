"""
Library Handlers Module (Phase 3)

Handles digital Islamic library commands and interactions:
- Browse books by category
- View book details
- Download books

Uses button-based navigation for easy browsing.
Supports bilingual Arabic/English interface.
"""

import logging

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

from bot.database.models import (
    get_books_by_category, get_book_by_id, get_all_categories,
    get_user_language, increment_book_download, search_books
)
from bot.utils.formatting import format_book_info, format_error_message
from bot.utils.localization import Messages, DEFAULT_LANGUAGE

logger = logging.getLogger(__name__)

# Create router for library handlers
router = Router(name="library")

# Book categories (slug, arabic_name, english_name)
CATEGORIES = [
    ("Aqidah", "العقيدة", "Aqidah"),
    ("Fiqh", "الفقه", "Fiqh"),
    ("Hadith", "الحديث", "Hadith"),
    ("Seerah", "السيرة", "Seerah"),
    ("Tafsir", "التفسير", "Tafsir"),
    ("General", "عام", "General"),
]


def create_category_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Create keyboard with book categories."""
    buttons = []
    
    for cat_id, name_ar, name_en in CATEGORIES:
        name = name_ar if lang == "ar" else name_en
        buttons.append([InlineKeyboardButton(
            text=name,
            callback_data=f"lib_cat:{cat_id}"
        )])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def create_books_keyboard(books: list, category: str, lang: str) -> InlineKeyboardMarkup:
    """Create keyboard with books in a category."""
    buttons = []
    
    for book in books:
        buttons.append([InlineKeyboardButton(
            text=book['title'],
            callback_data=f"lib_book:{book['id']}"
        )])
    
    # Add back button
    back_text = Messages.get("library_back", lang)
    buttons.append([InlineKeyboardButton(
        text=f"« {back_text}",
        callback_data="lib_back"
    )])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def create_book_detail_keyboard(book_id: int, has_file: bool, lang: str) -> InlineKeyboardMarkup:
    """Create keyboard for book details."""
    buttons = []
    
    if has_file:
        download_text = Messages.get("library_download", lang)
        buttons.append([InlineKeyboardButton(
            text=download_text,
            callback_data=f"lib_download:{book_id}"
        )])
    
    # Add back button
    back_text = Messages.get("library_back", lang)
    buttons.append([InlineKeyboardButton(
        text=f"« {back_text}",
        callback_data="lib_back"
    )])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("library", "books", "maktaba"))
async def cmd_library(message: Message, config) -> None:
    """
    Handle /library command.
    
    Shows the digital library category selection.
    
    Args:
        message: The incoming message.
        config: Application configuration.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    logger.info(f"Library requested by user {user_id}")
    
    try:
        title = Messages.get("library_title", lang)
        choose = Messages.get("library_choose_category", lang)
        
        response = f"{title}\n\n{choose}"
        
        keyboard = create_category_keyboard(lang)
        
        await message.reply(response, reply_markup=keyboard)
        logger.info(f"Library menu sent to user {user_id}")
        
    except Exception as e:
        logger.error(f"Error showing library: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))


@router.callback_query(F.data.startswith("lib_cat:"))
async def callback_category(callback: CallbackQuery) -> None:
    """
    Handle category selection callback.
    
    Shows books in the selected category.
    """
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        # Parse callback data
        category = callback.data.replace("lib_cat:", "")
        
        logger.info(f"Category '{category}' selected by user {user_id}")
        
        # Get category display name
        cat_name = category
        for cat_id, name_ar, name_en in CATEGORIES:
            if cat_id == category:
                cat_name = name_ar if lang == "ar" else name_en
                break
        
        # Get books in category
        books = await get_books_by_category(category)
        
        if not books:
            no_books = Messages.get("library_no_books", lang)
            await callback.answer(no_books, show_alert=True)
            return
        
        # Build response
        title = Messages.get("library_title", lang)
        choose = Messages.get("library_choose_book", lang)
        
        response = f"{title}\n<b>{cat_name}</b>\n\n{choose}"
        
        keyboard = create_books_keyboard(books, category, lang)
        
        await callback.message.edit_text(response, reply_markup=keyboard)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error showing category: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data.startswith("lib_book:"))
async def callback_book(callback: CallbackQuery) -> None:
    """
    Handle book selection callback.
    
    Shows book details with download option.
    """
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        # Parse callback data
        book_id = int(callback.data.replace("lib_book:", ""))
        
        logger.info(f"Book {book_id} selected by user {user_id}")
        
        # Get book details
        book = await get_book_by_id(book_id)
        
        if not book:
            await callback.answer(Messages.get("error_not_found", lang), show_alert=True)
            return
        
        # Format book info
        response = format_book_info(
            title=book['title'],
            author=book['author'],
            category=book['category'],
            language=book['language'],
            description=book.get('description'),
            lang=lang
        )
        
        # Create keyboard
        has_file = bool(book.get('telegram_file_id'))
        keyboard = create_book_detail_keyboard(book_id, has_file, lang)
        
        await callback.message.edit_text(response, reply_markup=keyboard)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error showing book: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data.startswith("lib_download:"))
async def callback_download(callback: CallbackQuery, bot: Bot) -> None:
    """
    Handle book download callback.
    
    Sends the book file to the user.
    """
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        # Parse callback data
        book_id = int(callback.data.replace("lib_download:", ""))
        
        logger.info(f"Book download {book_id} requested by user {user_id}")
        
        # Get book details
        book = await get_book_by_id(book_id)
        
        if not book or not book.get('telegram_file_id'):
            if lang == "ar":
                await callback.answer("الملف غير متوفر حالياً", show_alert=True)
            else:
                await callback.answer("File not available", show_alert=True)
            return
        
        # Send the file
        await bot.send_document(
            chat_id=user_id,
            document=book['telegram_file_id'],
            caption=f"📚 {book['title']}\n{book['author']}"
        )
        
        # Increment download count
        await increment_book_download(book_id)
        
        if lang == "ar":
            await callback.answer("تم إرسال الكتاب", show_alert=False)
        else:
            await callback.answer("Book sent", show_alert=False)
        
        logger.info(f"Book {book_id} sent to user {user_id}")
        
    except Exception as e:
        logger.error(f"Error downloading book: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data == "lib_back")
async def callback_back(callback: CallbackQuery) -> None:
    """
    Handle back button callback.
    
    Returns to category selection.
    """
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        title = Messages.get("library_title", lang)
        choose = Messages.get("library_choose_category", lang)
        
        response = f"{title}\n\n{choose}"
        
        keyboard = create_category_keyboard(lang)
        
        await callback.message.edit_text(response, reply_markup=keyboard)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error going back: {e}", exc_info=True)
        await callback.answer()


@router.message(Command("searchbook"))
async def cmd_search_book(message: Message, config) -> None:
    """
    Handle /searchbook command.
    
    Search for books by title or author.
    Usage: /searchbook [query]
    
    Args:
        message: The incoming message.
        config: Application configuration.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    
    try:
        # Extract search query
        query = message.text.replace("/searchbook", "").strip()
        
        if not query:
            if lang == "ar":
                await message.reply(
                    "الاستخدام: /searchbook كلمة البحث\n"
                    "مثال: /searchbook التوحيد"
                )
            else:
                await message.reply(
                    "Usage: /searchbook query\n"
                    "Example: /searchbook Tawheed"
                )
            return
        
        logger.info(f"Book search '{query}' by user {user_id}")
        
        # Search books
        books = await search_books(query)
        
        if not books:
            if lang == "ar":
                await message.reply(f"لم يتم العثور على كتب بـ '{query}'")
            else:
                await message.reply(f"No books found for '{query}'")
            return
        
        # Build response with buttons
        if lang == "ar":
            response = f"<b>نتائج البحث:</b> {len(books)} كتاب"
        else:
            response = f"<b>Search Results:</b> {len(books)} book(s)"
        
        buttons = []
        for book in books[:10]:  # Limit to 10 results
            buttons.append([InlineKeyboardButton(
                text=book['title'],
                callback_data=f"lib_book:{book['id']}"
            )])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
        
        await message.reply(response, reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error searching books: {e}", exc_info=True)
        await message.reply(format_error_message("general", lang))
