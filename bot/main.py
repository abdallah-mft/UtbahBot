"""
Main Entry Point

Initializes and runs the Islamic Telegram Bot.
This module sets up logging, initializes all components,
and starts the bot with the scheduler.
"""

import asyncio
import logging
import sys
from pathlib import Path

from bot.config import get_config, Config
from bot.dispatcher import create_bot, create_dispatcher, on_startup, on_shutdown
from bot.database.db import init_database
from bot.services.scheduler_enhanced import EnhancedSchedulerService
from bot.services.aladhan_api import get_aladhan_service, AlAdhanService
from bot.utils.timezone import get_timezone


def setup_logging(config: Config) -> None:
    """
    Configure logging for the application.
    
    Sets up both file and console logging with appropriate
    formatting and log levels.
    
    Args:
        config: Application configuration for log level.
    """
    # Create logs directory if it doesn't exist
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Configure log format
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    
    # Get log level from config
    log_level = getattr(logging, config.log_level.upper(), logging.INFO)
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format=log_format,
        datefmt=date_format,
        handlers=[
            # Console handler
            logging.StreamHandler(sys.stdout),
            # File handler for general logs
            logging.FileHandler(logs_dir / "bot.log", encoding="utf-8"),
        ]
    )
    
    # Create separate handler for scheduler logs
    scheduler_logger = logging.getLogger("apscheduler")
    scheduler_handler = logging.FileHandler(logs_dir / "scheduler.log", encoding="utf-8")
    scheduler_handler.setFormatter(logging.Formatter(log_format, date_format))
    scheduler_logger.addHandler(scheduler_handler)
    
    # Reduce noise from external libraries
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    logging.getLogger("aiosqlite").setLevel(logging.WARNING)
    
    logging.info("Logging configured successfully")


def ensure_directories() -> None:
    """
    Ensure all required directories exist.
    
    Creates the directory structure defined in the specification
    if directories don't already exist.
    """
    directories = [
        Path("data"),
        Path("data/quran"),
        Path("data/hadith"),
        Path("data/books"),
        Path("logs"),
        Path("scripts"),
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
    
    logging.info("Directory structure verified")


async def main() -> None:
    """
    Main entry point for the bot.
    
    Initializes all components and starts the bot polling loop
    with the scheduler running in the background.
    """
    # Ensure directories exist first
    ensure_directories()
    
    # Load configuration
    try:
        config = get_config()
    except ValueError as e:
        print(f"Configuration error: {e}")
        print("\nPlease copy .env.example to .env and configure your settings.")
        sys.exit(1)
    
    # Setup logging with configuration
    setup_logging(config)
    
    logger = logging.getLogger(__name__)
    logger.info("=" * 50)
    logger.info("Islamic Telegram Bot - Phase 1")
    logger.info("=" * 50)
    logger.info(f"Configuration: {config}")
    
    # Initialize database
    logger.info("Initializing database...")
    await init_database(config)
    
    # Create bot and dispatcher
    logger.info("Creating bot and dispatcher...")
    bot = create_bot(config)
    dp = create_dispatcher()
    
    # Store config in dispatcher for access in handlers
    dp["config"] = config
    dp["bot"] = bot
    
    # Initialize services
    logger.info("Initializing services...")
    
    # AlAdhan API service for prayer times
    aladhan_service = get_aladhan_service(config.prayer_method)
    dp["aladhan_service"] = aladhan_service
    
    # Keep legacy prayer_service reference for compatibility
    dp["prayer_service"] = aladhan_service
    
    # Enhanced Scheduler service with multi-group and user support
    scheduler_service = EnhancedSchedulerService(
        bot=bot,
        config=config
    )
    dp["scheduler_service"] = scheduler_service
    
    # Start scheduler
    logger.info("Starting scheduler...")
    await scheduler_service.start()
    
    # Perform startup tasks
    await on_startup(bot, config)
    
    try:
        # Start polling
        logger.info("Starting bot polling...")
        await dp.start_polling(
            bot,
            allowed_updates=["message", "callback_query", "my_chat_member"],
            drop_pending_updates=True
        )
    except Exception as e:
        logger.error(f"Bot polling error: {e}", exc_info=True)
        raise
    finally:
        # Cleanup
        logger.info("Shutting down...")
        await scheduler_service.stop()
        await on_shutdown(bot)
        logger.info("Bot stopped")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped by user")
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)
