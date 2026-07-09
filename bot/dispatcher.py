"""
Dispatcher Module

Sets up the aiogram bot dispatcher with all routers and middleware.
This is the central hub for routing messages to appropriate handlers.
"""

import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from bot.config import Config
from bot.handlers import prayers, admin, quran, hadith, library, challenges, settings

logger = logging.getLogger(__name__)


def create_bot(config: Config) -> Bot:
    """
    Create and configure the Telegram Bot instance.
    
    Args:
        config: Application configuration.
        
    Returns:
        Configured Bot instance.
    """
    return Bot(
        token=config.telegram_bot_token,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML
        )
    )


def create_dispatcher() -> Dispatcher:
    """
    Create and configure the Dispatcher with all routers.
    
    The dispatcher handles incoming updates and routes them
    to the appropriate handlers.
    
    Returns:
        Configured Dispatcher instance with all routers attached.
    """
    # Create dispatcher
    dp = Dispatcher()
    
    # Include routers in order of priority
    # Admin commands should be processed first
    dp.include_router(admin.router)
    dp.include_router(settings.router)  # User settings and location
    dp.include_router(prayers.router)
    dp.include_router(quran.router)
    dp.include_router(hadith.router)
    dp.include_router(library.router)
    dp.include_router(challenges.router)
    
    logger.info("Dispatcher created with routers: admin, settings, prayers, quran, hadith, library, challenges")
    
    return dp
    
    return dp


async def on_startup(bot: Bot, config: Config) -> None:
    """
    Callback executed when the bot starts.
    
    Performs startup tasks like sending admin notification.
    
    Args:
        bot: The Bot instance.
        config: Application configuration.
    """
    logger.info("Bot starting up...")
    
    # Get bot info
    bot_info = await bot.get_me()
    logger.info(f"Bot: @{bot_info.username} (ID: {bot_info.id})")
    
    # Notify first admin that bot has started
    if config.admin_ids:
        try:
            await bot.send_message(
                chat_id=config.admin_ids[0],
                text=(
                    f"Bot started successfully.\n"
                    f"Bot: @{bot_info.username}"
                )
            )
            logger.info(f"Startup notification sent to admin {config.admin_ids[0]}")
        except Exception as e:
            logger.warning(f"Failed to send startup notification: {e}")


async def on_shutdown(bot: Bot) -> None:
    """
    Callback executed when the bot shuts down.
    
    Performs cleanup tasks.
    
    Args:
        bot: The Bot instance.
    """
    logger.info("Bot shutting down...")
    
    # Close bot session
    await bot.session.close()
    logger.info("Bot session closed")
