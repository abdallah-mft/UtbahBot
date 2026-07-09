"""
Admin Handlers Module

Handles all administrative commands.
Commands in this module are restricted to users in ADMIN_IDS.
"""

import logging
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ChatMemberUpdated
from aiogram.filters import Command, ChatMemberUpdatedFilter, IS_MEMBER, IS_NOT_MEMBER

from bot.services.scheduler_enhanced import EnhancedSchedulerService
from bot.services.content_loader import ContentLoaderService
from bot.utils.timezone import get_current_time
from bot.database import models as db

logger = logging.getLogger(__name__)

# Create router for admin handlers
router = Router(name="admin")


def admin_only(func):
    """
    Decorator to restrict handler to admin users only.
    
    Checks if the user's ID is in the ADMIN_IDS configuration.
    Non-admin users receive no response (silent rejection).
    """
    async def wrapper(message: Message, config, *args, **kwargs):
        if not config.is_admin(message.from_user.id):
            logger.warning(
                f"Unauthorized admin command attempt by user {message.from_user.id}: "
                f"{message.text}"
            )
            # Silent rejection - don't reveal admin commands exist
            return
        return await func(message, config, *args, **kwargs)
    return wrapper


@router.message(Command("admin"))
async def cmd_admin(message: Message, config) -> None:
    """
    Handle /admin command.
    
    Shows available admin commands to authorized users.
    
    Args:
        message: The incoming message.
        config: Application configuration.
    """
    if not config.is_admin(message.from_user.id):
        logger.warning(f"Unauthorized /admin attempt by user {message.from_user.id}")
        return
    
    logger.info(f"Admin help requested by admin {message.from_user.id}")
    
    admin_help = (
        "<b>Admin Commands</b>\n\n"
        "<b>General:</b>\n"
        "/admin - Show this help\n"
        "/status - Bot and scheduler status\n"
        "/getconfig - View current configuration\n\n"
        "<b>Prayer Management:</b>\n"
        "/testprayer - Send test prayer reminder\n"
        "/recalculate - Recalculate prayer times\n"
        "/pauseprayers - Pause prayer reminders\n"
        "/resumeprayers - Resume prayer reminders\n\n"
        "<b>Content Management:</b>\n"
        "/testquran - Send test Quran verse\n"
        "/testhadith - Send test Hadith\n"
        "/testadhkar - Send test Adhkar\n"
        "/pausequran - Pause Quran posting\n"
        "/resumequran - Resume Quran posting\n"
        "/pausehadith - Pause Hadith posting\n"
        "/resumehadith - Resume Hadith posting\n"
        "/loadsample - Load sample data\n"
        "/contentstats - View content statistics\n\n"
        "<b>Library Management:</b>\n"
        "/uploadbook - Start book upload process\n"
        "/managebooks - Delete books from library\n\n"
        "<b>Communication:</b>\n"
        "/broadcast [message] - Send message to all groups and users"
    )
    
    await message.reply(admin_help)


@router.message(Command("status"))
async def cmd_status(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """
    Handle /status command.
    
    Shows the current status of the bot and scheduler.
    
    Args:
        message: The incoming message.
        config: Application configuration.
        scheduler_service: Scheduler service instance.
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Status requested by admin {message.from_user.id}")
    
    # Get scheduler status
    scheduler_status = scheduler_service.get_status()
    
    # Get current time
    current_time = get_current_time(config.timezone)
    
    status_text = (
        "<b>Bot Status</b>\n\n"
        f"<b>Time:</b> {current_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"<b>Timezone:</b> {config.timezone}\n"
        f"<b>Prayer Method:</b> {config.prayer_method}\n"
        f"<b>Location:</b> {config.latitude}, {config.longitude}\n\n"
        f"<b>Scheduler:</b>\n"
        f"  Running: {scheduler_status['running']}\n"
        f"  Active Jobs: {scheduler_status['job_count']}\n"
        f"  Prayer Reminders: {'Enabled' if scheduler_status['prayers_enabled'] else 'Paused'}\n\n"
        f"<b>Scheduled Prayers:</b>\n"
    )
    
    # Add scheduled prayer times
    for job in scheduler_status.get('prayer_jobs', []):
        status_text += f"  {job['name']}: {job['next_run']}\n"
    
    await message.reply(status_text)


@router.message(Command("testprayer"))
async def cmd_test_prayer(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """
    Handle /testprayer command.
    
    Sends a test prayer reminder immediately or schedules it.
    Usage: /testprayer [HH:MM] [prayer_name]
    Examples:
        /testprayer           → Send now
        /testprayer 15:30     → Schedule at 15:30
        /testprayer 15:30 Asr → Schedule Asr reminder at 15:30
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Test prayer requested by admin {message.from_user.id}")
    
    args = message.text.replace("/testprayer", "").strip().split()
    schedule_time = None
    prayer_name = None
    
    for arg in args:
        if ":" in arg:
            schedule_time = arg
        elif arg.lower() in ["fajr", "dhuhr", "asr", "maghrib", "isha"]:
            prayer_name = arg.title()
    
    try:
        if schedule_time:
            await scheduler_service.schedule_test_at_time(
                "prayer", schedule_time, prayer_name=prayer_name or "Test"
            )
            await message.reply(f"✅ Prayer reminder scheduled for {schedule_time}")
        else:
            await scheduler_service.send_test_reminder()
            await message.reply("Test prayer reminder sent to the group.")
        logger.info("Test prayer reminder sent/scheduled successfully")
    except Exception as e:
        logger.error(f"Failed to send test prayer reminder: {e}", exc_info=True)
        await message.reply(f"Failed: {str(e)}")


@router.message(Command("recalculate"))
async def cmd_recalculate(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """
    Handle /recalculate command.
    
    Forces recalculation of today's prayer times and reschedules reminders.
    
    Args:
        message: The incoming message.
        config: Application configuration.
        scheduler_service: Scheduler service instance.
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Prayer recalculation requested by admin {message.from_user.id}")
    
    try:
        await scheduler_service.recalculate_prayers()
        await message.reply(
            "Prayer times recalculated and reminders rescheduled.\n"
            "Use /status to see the new schedule."
        )
        logger.info("Prayer times recalculated successfully")
    except Exception as e:
        logger.error(f"Failed to recalculate prayers: {e}", exc_info=True)
        await message.reply(f"Failed to recalculate: {str(e)}")


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, config, bot) -> None:
    """
    Handle /broadcast command.
    
    Sends a message to ALL active groups AND all registered users.
    
    Args:
        message: The incoming message.
        config: Application configuration.
        bot: Bot instance.
    """
    if not config.is_admin(message.from_user.id):
        return
    
    # Extract broadcast message (remove /broadcast from start)
    broadcast_text = message.text.replace("/broadcast", "", 1).strip()
    
    if not broadcast_text:
        await message.reply(
            "📢 <b>Broadcast Message</b>\n\n"
            "Usage: /broadcast [message]\n\n"
            "This will send the message to:\n"
            "• All active groups\n"
            "• All registered users"
        )
        return
    
    logger.info(f"Broadcast requested by admin {message.from_user.id}: {broadcast_text[:50]}...")
    
    # Track successes and failures
    groups_success = 0
    groups_failed = 0
    users_success = 0
    users_failed = 0
    
    await message.reply("📤 Sending broadcast message...")
    
    try:
        # Send to all active groups
        active_groups = await db.get_all_active_groups()
        for group in active_groups:
            try:
                await bot.send_message(chat_id=group['chat_id'], text=broadcast_text)
                groups_success += 1
            except Exception as e:
                logger.error(f"Failed to broadcast to group {group['chat_id']}: {e}")
                groups_failed += 1
        
        # Send to all registered users
        all_users = await db.get_all_users_for_broadcast()
        for user in all_users:
            try:
                # Skip if user is the admin who sent the command
                if user['telegram_id'] == message.from_user.id:
                    continue
                await bot.send_message(chat_id=user['telegram_id'], text=broadcast_text)
                users_success += 1
            except Exception as e:
                logger.error(f"Failed to broadcast to user {user['telegram_id']}: {e}")
                users_failed += 1
        
        # Send summary
        summary = (
            f"✅ <b>Broadcast Complete</b>\n\n"
            f"📢 <b>Groups:</b>\n"
            f"• Sent: {groups_success}\n"
            f"• Failed: {groups_failed}\n\n"
            f"👤 <b>Users:</b>\n"
            f"• Sent: {users_success}\n"
            f"• Failed: {users_failed}"
        )
        await message.reply(summary)
        logger.info(f"Broadcast complete: {groups_success} groups, {users_success} users")
        
    except Exception as e:
        logger.error(f"Failed to broadcast: {e}", exc_info=True)
        await message.reply(f"Failed to broadcast: {str(e)}")


@router.message(Command("pauseprayers"))
async def cmd_pause_prayers(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """
    Handle /pauseprayers command.
    
    Pauses all prayer reminder jobs.
    
    Args:
        message: The incoming message.
        config: Application configuration.
        scheduler_service: Scheduler service instance.
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Pause prayers requested by admin {message.from_user.id}")
    
    try:
        scheduler_service.pause_prayer_reminders()
        await message.reply("Prayer reminders paused. Use /resumeprayers to resume.")
        logger.info("Prayer reminders paused")
    except Exception as e:
        logger.error(f"Failed to pause prayers: {e}", exc_info=True)
        await message.reply(f"Failed to pause: {str(e)}")


@router.message(Command("resumeprayers"))
async def cmd_resume_prayers(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """
    Handle /resumeprayers command.
    
    Resumes all prayer reminder jobs.
    
    Args:
        message: The incoming message.
        config: Application configuration.
        scheduler_service: Scheduler service instance.
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Resume prayers requested by admin {message.from_user.id}")
    
    try:
        scheduler_service.resume_prayer_reminders()
        await message.reply("Prayer reminders resumed.")
        logger.info("Prayer reminders resumed")
    except Exception as e:
        logger.error(f"Failed to resume prayers: {e}", exc_info=True)
        await message.reply(f"Failed to resume: {str(e)}")


@router.message(Command("getconfig"))
async def cmd_get_config(message: Message, config) -> None:
    """
    Handle /getconfig command.
    
    Shows the current bot configuration (sanitized).
    
    Args:
        message: The incoming message.
        config: Application configuration.
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Config view requested by admin {message.from_user.id}")
    
    config_text = (
        "<b>Current Configuration</b>\n\n"
        f"<b>Group Chat ID:</b> {config.group_chat_id}\n"
        f"<b>Admin IDs:</b> {', '.join(map(str, config.admin_ids))}\n"
        f"<b>Timezone:</b> {config.timezone}\n"
        f"<b>Prayer Method:</b> {config.prayer_method}\n"
        f"<b>Latitude:</b> {config.latitude}\n"
        f"<b>Longitude:</b> {config.longitude}\n"
        f"<b>Database:</b> {config.database_url}\n"
        f"<b>Log Level:</b> {config.log_level}"
    )
    
    await message.reply(config_text)


# ================ Phase 2 Admin Commands ================

@router.message(Command("testquran"))
async def cmd_test_quran(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """
    Handle /testquran command.
    
    Sends a test Quran verse immediately or schedules it.
    Usage: /testquran [HH:MM]
    Examples:
        /testquran        → Send now
        /testquran 15:30  → Schedule at 15:30
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Test Quran requested by admin {message.from_user.id}")
    
    args = message.text.replace("/testquran", "").strip()
    
    try:
        if args and ":" in args:
            await scheduler_service.schedule_test_at_time("quran", args)
            await message.reply(f"✅ Quran verse scheduled for {args}")
        else:
            await scheduler_service.send_test_quran()
            await message.reply("Test Quran verse sent to the group.")
    except Exception as e:
        logger.error(f"Failed to send/schedule test Quran: {e}", exc_info=True)
        await message.reply(f"Failed: {str(e)}")


@router.message(Command("testhadith"))
async def cmd_test_hadith(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """
    Handle /testhadith command.
    
    Sends a test Hadith immediately or schedules it.
    Usage: /testhadith [HH:MM]
    Examples:
        /testhadith        → Send now
        /testhadith 20:00  → Schedule at 20:00
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Test Hadith requested by admin {message.from_user.id}")
    
    args = message.text.replace("/testhadith", "").strip()
    
    try:
        if args and ":" in args:
            await scheduler_service.schedule_test_at_time("hadith", args)
            await message.reply(f"✅ Hadith scheduled for {args}")
        else:
            await scheduler_service.send_test_hadith()
            await message.reply("Test Hadith sent to the group.")
    except Exception as e:
        logger.error(f"Failed to send/schedule test Hadith: {e}", exc_info=True)
        await message.reply(f"Failed: {str(e)}")


@router.message(Command("testadhkar"))
async def cmd_test_adhkar(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """
    Handle /testadhkar command.
    
    Sends a test Adhkar immediately or schedules it.
    Usage: /testadhkar [morning|evening] [HH:MM]
    Examples:
        /testadhkar              → Send morning adhkar now
        /testadhkar evening      → Send evening adhkar now
        /testadhkar morning 3:50 → Schedule morning adhkar at 3:50
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Test Adhkar requested by admin {message.from_user.id}")
    
    args = message.text.replace("/testadhkar", "").strip().split()
    time_of_day = "morning"
    schedule_time = None
    
    for arg in args:
        if arg.lower() in ["morning", "evening"]:
            time_of_day = arg.lower()
        elif ":" in arg:
            schedule_time = arg
    
    try:
        if schedule_time:
            # Schedule for specific time
            scheduled = await scheduler_service.schedule_test_at_time(
                "adhkar", schedule_time, time_of_day=time_of_day
            )
            await message.reply(f"✅ {time_of_day.title()} Adhkar scheduled for {schedule_time}")
        else:
            # Send immediately
            await scheduler_service.send_test_adhkar(time_of_day)
            await message.reply(f"Test {time_of_day} Adhkar sent to the group.")
    except Exception as e:
        logger.error(f"Failed to send/schedule test Adhkar: {e}", exc_info=True)
        await message.reply(f"Failed: {str(e)}")


@router.message(Command("pausequran"))
async def cmd_pause_quran(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """Handle /pausequran command."""
    if not config.is_admin(message.from_user.id):
        return
    
    scheduler_service.pause_quran()
    await message.reply("Quran posting paused. Use /resumequran to resume.")


@router.message(Command("resumequran"))
async def cmd_resume_quran(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """Handle /resumequran command."""
    if not config.is_admin(message.from_user.id):
        return
    
    scheduler_service.resume_quran()
    await message.reply("Quran posting resumed.")


@router.message(Command("pausehadith"))
async def cmd_pause_hadith(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """Handle /pausehadith command."""
    if not config.is_admin(message.from_user.id):
        return
    
    scheduler_service.pause_hadith()
    await message.reply("Hadith posting paused. Use /resumehadith to resume.")


@router.message(Command("resumehadith"))
async def cmd_resume_hadith(message: Message, config, scheduler_service: EnhancedSchedulerService) -> None:
    """Handle /resumehadith command."""
    if not config.is_admin(message.from_user.id):
        return
    
    scheduler_service.resume_hadith()
    await message.reply("Hadith posting resumed.")


@router.message(Command("loadsample"))
async def cmd_load_sample(message: Message, config) -> None:
    """
    Handle /loadsample command.
    
    Loads sample Quran, Hadith, and Books data for testing.
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Sample data load requested by admin {message.from_user.id}")
    
    try:
        await message.reply("Loading sample data... Please wait.")
        
        loader = ContentLoaderService()
        await loader.create_sample_data()
        
        # Get stats after loading
        quran_count = await db.get_quran_ayah_count()
        hadith_count = await db.get_hadith_count()
        
        await message.reply(
            f"Sample data loaded successfully!\n\n"
            f"Quran verses: {quran_count}\n"
            f"Hadith: {hadith_count}"
        )
        
        await db.log_admin_action(
            message.from_user.id,
            "load_sample_data",
            f"Loaded sample data: {quran_count} verses, {hadith_count} hadith"
        )
        
    except Exception as e:
        logger.error(f"Failed to load sample data: {e}", exc_info=True)
        await message.reply(f"Failed to load sample data: {str(e)}")


@router.message(Command("contentstats"))
async def cmd_content_stats(message: Message, config) -> None:
    """
    Handle /contentstats command.
    
    Shows content statistics (Quran verses, Hadith, Books count).
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Content stats requested by admin {message.from_user.id}")
    
    try:
        quran_count = await db.get_quran_ayah_count()
        hadith_count = await db.get_hadith_count()
        categories = await db.get_all_categories()
        
        # Get current posting indices
        indices = await db.get_daily_content_index()
        
        stats_text = (
            "<b>Content Statistics</b>\n\n"
            f"<b>Quran:</b>\n"
            f"  Total verses: {quran_count}\n"
            f"  Last posted ID: {indices.get('quran_index', 0)}\n\n"
            f"<b>Hadith:</b>\n"
            f"  Total hadith: {hadith_count}\n"
            f"  Last posted ID: {indices.get('hadith_index', 0)}\n\n"
            f"<b>Library Categories:</b>\n"
        )
        
        if categories:
            for cat in categories:
                stats_text += f"  {cat.get('category', 'Unknown')}: {cat.get('count', 0)} books\n"
        else:
            stats_text += "  No books in library\n"
        
        await message.reply(stats_text)
        
    except Exception as e:
        logger.error(f"Failed to get content stats: {e}", exc_info=True)
        await message.reply(f"Failed to get stats: {str(e)}")


# Book upload state tracking (simple in-memory)
_pending_book_uploads = {}


@router.message(Command("uploadbook"))
async def cmd_upload_book(message: Message, config) -> None:
    """
    Handle /uploadbook command.
    
    Starts the book upload process. Admin sends a PDF file,
    then uses this command to add it to the library.
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Book upload initiated by admin {message.from_user.id}")
    
    help_text = (
        "<b>📚 Book Upload Instructions</b>\n\n"
        "<b>Step 1:</b> Send a PDF file to this chat\n\n"
        "<b>Step 2:</b> Reply to the PDF with:\n"
        "<code>/savebook Category | Title | Author | Description</code>\n\n"
        "<b>Categories:</b>\n"
        "• Aqidah (العقيدة)\n"
        "• Fiqh (الفقه)\n"
        "• Hadith (الحديث)\n"
        "• Seerah (السيرة)\n"
        "• Tafsir (التفسير)\n"
        "• General (عام)\n\n"
        "<b>Example:</b>\n"
        "<code>/savebook Fiqh | فقه السنة | سيد سابق | كتاب شامل في الفقه</code>"
    )
    
    await message.reply(help_text)


@router.message(Command("savebook"))
async def cmd_save_book(message: Message, config) -> None:
    """
    Handle /savebook command.
    
    Saves a book to the library. Must be used as a reply to a PDF file.
    Format: /savebook Category | Title | Author | Description
    """
    if not config.is_admin(message.from_user.id):
        return
    
    # Check if this is a reply to a message
    if not message.reply_to_message:
        await message.reply(
            "⚠️ Please reply to a PDF file with this command.\n"
            "Use /uploadbook for instructions."
        )
        return
    
    # Check if the replied message has a document
    replied = message.reply_to_message
    if not replied.document:
        await message.reply("⚠️ The replied message must be a PDF file.")
        return
    
    # Check if it's a PDF
    if not replied.document.mime_type == "application/pdf":
        await message.reply("⚠️ Only PDF files are supported.")
        return
    
    # Parse the command arguments
    args_text = message.text.replace("/savebook", "").strip()
    if not args_text:
        await message.reply(
            "⚠️ Please provide book details:\n"
            "<code>/savebook Category | Title | Author | Description</code>"
        )
        return
    
    parts = [p.strip() for p in args_text.split("|")]
    if len(parts) < 3:
        await message.reply(
            "⚠️ Invalid format. Required:\n"
            "<code>/savebook Category | Title | Author | Description</code>\n\n"
            "At minimum: Category | Title | Author"
        )
        return
    
    category = parts[0]
    title = parts[1]
    author = parts[2]
    description = parts[3] if len(parts) > 3 else ""
    
    # Validate category
    valid_categories = ["Aqidah", "Fiqh", "Hadith", "Seerah", "Tafsir", "General",
                       "العقيدة", "الفقه", "الحديث", "السيرة", "التفسير", "عام"]
    
    # Map Arabic to English categories
    category_map = {
        "العقيدة": "Aqidah",
        "الفقه": "Fiqh",
        "الحديث": "Hadith",
        "السيرة": "Seerah",
        "التفسير": "Tafsir",
        "عام": "General"
    }
    
    if category in category_map:
        category = category_map[category]
    elif category not in valid_categories:
        await message.reply(
            f"⚠️ Invalid category: {category}\n\n"
            "Valid categories: Aqidah, Fiqh, Hadith, Seerah, Tafsir, General"
        )
        return
    
    # Get file information
    file_id = replied.document.file_id
    file_name = replied.document.file_name or f"{title}.pdf"
    file_size = replied.document.file_size
    
    try:
        # Save to database
        book_id = await db.add_book(
            title=title,
            author=author,
            category=category,
            description=description,
            telegram_file_id=file_id,
            file_name=file_name,
            file_size=file_size
        )
        
        logger.info(f"Book saved: {title} by {author} (ID: {book_id})")
        
        size_mb = file_size / (1024 * 1024) if file_size else 0
        
        await message.reply(
            f"✅ <b>Book saved successfully!</b>\n\n"
            f"<b>Title:</b> {title}\n"
            f"<b>Author:</b> {author}\n"
            f"<b>Category:</b> {category}\n"
            f"<b>Size:</b> {size_mb:.2f} MB\n"
            f"<b>ID:</b> {book_id}\n\n"
            f"Users can now access this book via /library"
        )
        
    except Exception as e:
        logger.error(f"Failed to save book: {e}", exc_info=True)
        await message.reply(f"❌ Failed to save book: {str(e)}")


@router.message(Command("managebooks"))
async def cmd_manage_books(message: Message, config) -> None:
    """
    Handle /managebooks command.
    
    Shows all books with delete option for admins.
    """
    if not config.is_admin(message.from_user.id):
        return
    
    logger.info(f"Manage books requested by admin {message.from_user.id}")
    
    try:
        # Get all books from all categories
        from bot.database.models import get_all_categories
        
        all_books = []
        categories = await get_all_categories()
        
        for cat in categories:
            cat_name = cat.get('category', '')
            if cat_name:
                books = await db.get_books_by_category(cat_name)
                all_books.extend(books)
        
        if not all_books:
            await message.reply("📚 No books in the library yet.")
            return
        
        # Build response with delete buttons
        response = "<b>📚 Manage Library Books</b>\n\nClick to delete a book:\n"
        
        buttons = []
        for book in all_books[:20]:  # Limit to 20 books per page
            book_info = f"{book['title']} - {book['author']}"
            if len(book_info) > 35:
                book_info = book_info[:32] + "..."
            buttons.append([InlineKeyboardButton(
                text=f"🗑️ {book_info}",
                callback_data=f"del_book:{book['id']}"
            )])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
        
        await message.reply(response, reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Failed to list books for management: {e}", exc_info=True)
        await message.reply(f"❌ Error: {str(e)}")


@router.callback_query(F.data.startswith("del_book:"))
async def callback_delete_book(callback: CallbackQuery, config) -> None:
    """Handle book deletion callback."""
    if not config.is_admin(callback.from_user.id):
        await callback.answer("Not authorized", show_alert=True)
        return
    
    try:
        book_id = int(callback.data.replace("del_book:", ""))
        
        # Get book info before deleting
        book = await db.get_book_by_id(book_id)
        if not book:
            await callback.answer("Book not found", show_alert=True)
            return
        
        # Ask for confirmation
        confirm_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Yes, Delete", callback_data=f"confirm_del:{book_id}"),
                InlineKeyboardButton(text="❌ Cancel", callback_data="cancel_del")
            ]
        ])
        
        await callback.message.edit_text(
            f"⚠️ <b>Confirm Deletion</b>\n\n"
            f"<b>Title:</b> {book['title']}\n"
            f"<b>Author:</b> {book['author']}\n"
            f"<b>Category:</b> {book['category']}\n\n"
            f"Are you sure you want to delete this book?",
            reply_markup=confirm_keyboard
        )
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error in delete book callback: {e}", exc_info=True)
        await callback.answer("Error", show_alert=True)


@router.callback_query(F.data.startswith("confirm_del:"))
async def callback_confirm_delete(callback: CallbackQuery, config) -> None:
    """Confirm and execute book deletion."""
    if not config.is_admin(callback.from_user.id):
        await callback.answer("Not authorized", show_alert=True)
        return
    
    try:
        book_id = int(callback.data.replace("confirm_del:", ""))
        
        # Delete the book
        await db.delete_book(book_id)
        
        logger.info(f"Book {book_id} deleted by admin {callback.from_user.id}")
        
        await callback.message.edit_text(
            "✅ <b>Book deleted successfully!</b>\n\n"
            "Use /managebooks to manage more books."
        )
        await callback.answer("Deleted!")
        
    except Exception as e:
        logger.error(f"Error deleting book: {e}", exc_info=True)
        await callback.answer(f"Error: {str(e)}", show_alert=True)


@router.callback_query(F.data == "cancel_del")
async def callback_cancel_delete(callback: CallbackQuery) -> None:
    """Cancel book deletion."""
    await callback.message.edit_text(
        "❌ Deletion cancelled.\n\n"
        "Use /managebooks to manage books."
    )
    await callback.answer("Cancelled")


# =============================================================================
# Group Join/Leave Handlers - Auto-register groups
# =============================================================================

@router.my_chat_member(ChatMemberUpdatedFilter(IS_NOT_MEMBER >> IS_MEMBER))
async def on_bot_added_to_group(event: ChatMemberUpdated) -> None:
    """
    Handle when bot is added to a new group.
    
    Auto-registers the group in the database for multi-group support.
    """
    chat = event.chat
    
    # Only handle groups and supergroups
    if chat.type not in ("group", "supergroup"):
        return
    
    logger.info(f"Bot added to group: {chat.id} ({chat.title})")
    
    try:
        # Register the group in database
        await db.add_or_update_group(
            chat_id=chat.id,
            title=chat.title or "Unknown Group"
        )
        
        # Send welcome message to the group
        welcome_msg = (
            "السلام عليكم ورحمة الله وبركاته 🌙\n\n"
            "جزاكم الله خيراً على إضافتي إلى هذه المجموعة المباركة.\n\n"
            "<b>سأقوم بإرسال:</b>\n"
            "🕌 تذكير بأوقات الصلاة\n"
            "📖 آيات من القرآن الكريم\n"
            "📚 أحاديث نبوية شريفة\n"
            "🤲 أذكار الصباح والمساء\n"
            "🕋 تذكير يوم الجمعة\n\n"
            "استخدم /help لمعرفة جميع الأوامر المتاحة.\n"
            "استخدم /setlocation لتحديد موقعك للحصول على أوقات صلاة دقيقة."
        )
        
        from aiogram import Bot
        bot: Bot = event.bot
        await bot.send_message(chat.id, welcome_msg)
        
    except Exception as e:
        logger.error(f"Error registering group {chat.id}: {e}", exc_info=True)


@router.my_chat_member(ChatMemberUpdatedFilter(IS_MEMBER >> IS_NOT_MEMBER))
async def on_bot_removed_from_group(event: ChatMemberUpdated) -> None:
    """
    Handle when bot is removed from a group.
    
    Marks the group as inactive in the database.
    """
    chat = event.chat
    
    # Only handle groups and supergroups
    if chat.type not in ("group", "supergroup"):
        return
    
    logger.info(f"Bot removed from group: {chat.id} ({chat.title})")
    
    try:
        # Mark group as inactive
        await db.deactivate_group(chat.id)
    except Exception as e:
        logger.error(f"Error deactivating group {chat.id}: {e}", exc_info=True)
