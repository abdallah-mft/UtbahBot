"""
Challenges Handlers Module (Phase 4)

Handles challenge and tracking commands:
- Browse and join challenges
- Track daily progress
- View personal stats and streaks

Privacy-first: All tracking is private, no public leaderboards.
"""

import logging
import random
from datetime import date

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.utils.localization import Messages, DEFAULT_LANGUAGE
from bot.database import models as db

logger = logging.getLogger(__name__)

# Create router for challenges handlers
router = Router(name="challenges")


class ChallengeStates(StatesGroup):
    """States for challenge interactions."""
    waiting_for_progress = State()


@router.message(Command("challenges", "تحديات"))
async def cmd_challenges(message: Message) -> None:
    """
    Handle /challenges command.
    
    Shows available challenges to join.
    """
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    
    logger.info(f"Challenges list requested by user {user_id}")
    
    try:
        challenges = await db.get_all_challenges()
        
        if not challenges:
            await message.reply(Messages.get("error_not_found", lang))
            return
        
        # Group challenges by category
        worship_challenges = [c for c in challenges if c.get("category") == "worship"]
        physical_challenges = [c for c in challenges if c.get("category") == "physical"]
        
        # Build keyboard
        keyboard_buttons = []
        
        # Worship challenges
        if worship_challenges:
            worship_label = Messages.get("challenges_category_worship", lang)
            keyboard_buttons.append([InlineKeyboardButton(
                text=f"--- {worship_label} ---",
                callback_data="challenge_noop"
            )])
            for challenge in worship_challenges:
                name = challenge.get("name_ar" if lang == "ar" else "name_en", "")
                keyboard_buttons.append([InlineKeyboardButton(
                    text=name,
                    callback_data=f"challenge_view:{challenge.get('id')}"
                )])
        
        # Physical challenges
        if physical_challenges:
            physical_label = Messages.get("challenges_category_physical", lang)
            keyboard_buttons.append([InlineKeyboardButton(
                text=f"--- {physical_label} ---",
                callback_data="challenge_noop"
            )])
            for challenge in physical_challenges:
                name = challenge.get("name_ar" if lang == "ar" else "name_en", "")
                keyboard_buttons.append([InlineKeyboardButton(
                    text=name,
                    callback_data=f"challenge_view:{challenge.get('id')}"
                )])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        title = Messages.get("challenges_title", lang)
        intro = Messages.get("challenges_intro", lang)
        
        await message.reply(f"{title}\n\n{intro}", reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error getting challenges: {e}", exc_info=True)
        await message.reply(Messages.get("error_general", lang))


@router.callback_query(F.data == "challenge_noop")
async def callback_noop(callback: CallbackQuery) -> None:
    """Handle category header clicks (do nothing)."""
    await callback.answer()


@router.callback_query(F.data.startswith("challenge_view:"))
async def callback_view_challenge(callback: CallbackQuery) -> None:
    """Show challenge details with join/leave options."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    challenge_id = int(callback.data.replace("challenge_view:", ""))
    
    try:
        challenge = await db.get_challenge_by_id(challenge_id)
        
        if not challenge:
            await callback.answer(Messages.get("error_not_found", lang), show_alert=True)
            return
        
        name = challenge.get("name_ar" if lang == "ar" else "name_en", "")
        description = challenge.get("description_ar" if lang == "ar" else "description_en", "")
        target = challenge.get("default_target", 1)
        unit = challenge.get("unit_ar" if lang == "ar" else "unit_en", "")
        
        # Check if user is already enrolled
        is_enrolled = await db.is_user_in_challenge(user_id, challenge_id)
        
        message_text = f"<b>{name}</b>\n\n{description}\n\n"
        if lang == "ar":
            message_text += f"الهدف اليومي: {target} {unit}"
        else:
            message_text += f"Daily target: {target} {unit}"
        
        # Build action buttons
        if is_enrolled:
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text=Messages.get("btn_log_progress", lang),
                        callback_data=f"challenge_log:{challenge_id}"
                    ),
                    InlineKeyboardButton(
                        text=Messages.get("btn_leave", lang),
                        callback_data=f"challenge_leave:{challenge_id}"
                    )
                ],
                [InlineKeyboardButton(
                    text=Messages.get("library_back", lang),
                    callback_data="challenges_back"
                )]
            ])
        else:
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text=Messages.get("btn_join", lang),
                    callback_data=f"challenge_join:{challenge_id}"
                )],
                [InlineKeyboardButton(
                    text=Messages.get("library_back", lang),
                    callback_data="challenges_back"
                )]
            ])
        
        await callback.message.edit_text(message_text, reply_markup=keyboard)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error viewing challenge: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data.startswith("challenge_join:"))
async def callback_join_challenge(callback: CallbackQuery) -> None:
    """Join a challenge."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    challenge_id = int(callback.data.replace("challenge_join:", ""))
    
    try:
        # Check if already enrolled
        if await db.is_user_in_challenge(user_id, challenge_id):
            await callback.answer(Messages.get("challenges_already_joined", lang), show_alert=True)
            return
        
        # Get challenge details
        challenge = await db.get_challenge_by_id(challenge_id)
        if not challenge:
            await callback.answer(Messages.get("error_not_found", lang), show_alert=True)
            return
        
        # Ensure user exists
        await db.ensure_user_exists(
            telegram_id=user_id,
            username=callback.from_user.username,
            first_name=callback.from_user.first_name
        )
        
        # Join the challenge
        await db.join_challenge(user_id, challenge_id)
        
        target = challenge.get("default_target", 1)
        unit = challenge.get("unit_ar" if lang == "ar" else "unit_en", "")
        
        success_msg = Messages.get("challenges_join_success", lang).format(
            target=target,
            unit=unit
        )
        
        await callback.message.edit_text(success_msg)
        await callback.answer()
        
        logger.info(f"User {user_id} joined challenge {challenge_id}")
        
    except Exception as e:
        logger.error(f"Error joining challenge: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data.startswith("challenge_leave:"))
async def callback_leave_challenge(callback: CallbackQuery) -> None:
    """Leave a challenge."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    challenge_id = int(callback.data.replace("challenge_leave:", ""))
    
    try:
        await db.leave_challenge(user_id, challenge_id)
        
        await callback.message.edit_text(Messages.get("challenges_left", lang))
        await callback.answer()
        
        logger.info(f"User {user_id} left challenge {challenge_id}")
        
    except Exception as e:
        logger.error(f"Error leaving challenge: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data == "challenges_back")
async def callback_challenges_back(callback: CallbackQuery) -> None:
    """Go back to challenges list."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    
    try:
        challenges = await db.get_all_challenges()
        
        worship_challenges = [c for c in challenges if c.get("category") == "worship"]
        physical_challenges = [c for c in challenges if c.get("category") == "physical"]
        
        keyboard_buttons = []
        
        if worship_challenges:
            worship_label = Messages.get("challenges_category_worship", lang)
            keyboard_buttons.append([InlineKeyboardButton(
                text=f"--- {worship_label} ---",
                callback_data="challenge_noop"
            )])
            for challenge in worship_challenges:
                name = challenge.get("name_ar" if lang == "ar" else "name_en", "")
                keyboard_buttons.append([InlineKeyboardButton(
                    text=name,
                    callback_data=f"challenge_view:{challenge.get('id')}"
                )])
        
        if physical_challenges:
            physical_label = Messages.get("challenges_category_physical", lang)
            keyboard_buttons.append([InlineKeyboardButton(
                text=f"--- {physical_label} ---",
                callback_data="challenge_noop"
            )])
            for challenge in physical_challenges:
                name = challenge.get("name_ar" if lang == "ar" else "name_en", "")
                keyboard_buttons.append([InlineKeyboardButton(
                    text=name,
                    callback_data=f"challenge_view:{challenge.get('id')}"
                )])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        title = Messages.get("challenges_title", lang)
        intro = Messages.get("challenges_intro", lang)
        
        await callback.message.edit_text(f"{title}\n\n{intro}", reply_markup=keyboard)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error going back: {e}", exc_info=True)
        await callback.answer()


@router.message(Command("myprogress", "mychallenge", "تقدمي"))
async def cmd_my_progress(message: Message) -> None:
    """
    Handle /myprogress command.
    
    Shows user's active challenges with today's progress.
    """
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    
    logger.info(f"Progress requested by user {user_id}")
    
    try:
        challenges = await db.get_user_active_challenges(user_id)
        
        if not challenges:
            await message.reply(Messages.get("challenges_none", lang))
            return
        
        today = date.today().isoformat()
        
        # Build progress message
        title = Messages.get("challenges_my", lang)
        progress_title = Messages.get("progress_title", lang)
        
        message_text = f"{title}\n{progress_title}\n\n"
        keyboard_buttons = []
        
        for challenge in challenges:
            name = challenge.get("name_ar" if lang == "ar" else "name_en", "")
            target = challenge.get("target", 1)
            unit = challenge.get("unit_ar" if lang == "ar" else "unit_en", "")
            user_challenge_id = challenge.get("user_challenge_id")
            challenge_id = challenge.get("challenge_id")
            
            # Get today's progress
            progress = await db.get_today_progress(user_challenge_id, today)
            value = progress.get("completed_value", 0)
            is_completed = progress.get("is_completed", 0)
            
            # Get streak
            streak = await db.get_user_streak(user_challenge_id)
            
            # Status indicator
            if is_completed:
                status = "✓"
            else:
                status = f"{value}/{target}"
            
            message_text += f"<b>{name}</b>: {status} {unit}\n"
            if streak > 0:
                streak_text = Messages.get("streak_message", lang).format(streak=streak)
                message_text += f"  <i>{streak_text}</i>\n"
            message_text += "\n"
            
            # Add log button for each challenge
            keyboard_buttons.append([InlineKeyboardButton(
                text=f"{Messages.get('btn_log_progress', lang)} - {name}",
                callback_data=f"challenge_log:{challenge_id}"
            )])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await message.reply(message_text, reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error getting progress: {e}", exc_info=True)
        await message.reply(Messages.get("error_general", lang))


@router.callback_query(F.data.startswith("challenge_log:"))
async def callback_log_progress(callback: CallbackQuery, state: FSMContext) -> None:
    """Start logging progress for a challenge."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    challenge_id = int(callback.data.replace("challenge_log:", ""))
    
    try:
        # Get user's challenge enrollment
        user_challenge = await db.get_user_challenge(user_id, challenge_id)
        
        if not user_challenge:
            await callback.answer(Messages.get("challenges_none", lang), show_alert=True)
            return
        
        name = user_challenge.get("name_ar" if lang == "ar" else "name_en", "")
        target = user_challenge.get("target", 1)
        unit = user_challenge.get("unit_ar" if lang == "ar" else "unit_en", "")
        target_type = user_challenge.get("target_type", "count")
        
        # For completion-type challenges, just mark as done
        if target_type == "completion":
            today = date.today().isoformat()
            result = await db.increment_progress(
                user_challenge.get("user_challenge_id"),
                today,
                target
            )
            
            if result.get("is_completed"):
                status = Messages.get("progress_completed", lang)
            else:
                remaining = target - result.get("value", 0)
                status = Messages.get("progress_keep_going", lang).format(
                    remaining=remaining, unit=unit
                )
            
            # Get random encouragement
            encouragements = ["encouragement_1", "encouragement_2", "encouragement_3"]
            encouragement = Messages.get(random.choice(encouragements), lang)
            
            progress_msg = Messages.get("progress_recorded", lang).format(
                value=result.get("value", 0),
                target=target,
                unit=unit,
                status=status
            )
            
            await callback.message.edit_text(f"{progress_msg}\n\n{encouragement}")
            await callback.answer()
            return
        
        # For other types, show quick buttons
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="+1", callback_data=f"progress_add:{challenge_id}:1"),
                InlineKeyboardButton(text="+5", callback_data=f"progress_add:{challenge_id}:5"),
                InlineKeyboardButton(text="+10", callback_data=f"progress_add:{challenge_id}:10"),
            ],
            [
                InlineKeyboardButton(
                    text=Messages.get("btn_done", lang) + f" ({target})",
                    callback_data=f"progress_done:{challenge_id}"
                )
            ]
        ])
        
        prompt = Messages.get("progress_log_prompt", lang).format(challenge=name)
        today = date.today().isoformat()
        progress = await db.get_today_progress(user_challenge.get("user_challenge_id"), today)
        current = progress.get("completed_value", 0)
        
        if lang == "ar":
            current_text = f"\n\nالتقدم الحالي: {current}/{target} {unit}"
        else:
            current_text = f"\n\nCurrent: {current}/{target} {unit}"
        
        await callback.message.edit_text(f"{prompt}{current_text}", reply_markup=keyboard)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error logging progress: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data.startswith("progress_add:"))
async def callback_add_progress(callback: CallbackQuery) -> None:
    """Add progress increment."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    
    parts = callback.data.split(":")
    challenge_id = int(parts[1])
    increment = int(parts[2])
    
    try:
        user_challenge = await db.get_user_challenge(user_id, challenge_id)
        
        if not user_challenge:
            await callback.answer(Messages.get("error_not_found", lang), show_alert=True)
            return
        
        today = date.today().isoformat()
        result = await db.increment_progress(
            user_challenge.get("user_challenge_id"),
            today,
            increment
        )
        
        target = user_challenge.get("target", 1)
        unit = user_challenge.get("unit_ar" if lang == "ar" else "unit_en", "")
        name = user_challenge.get("name_ar" if lang == "ar" else "name_en", "")
        
        if result.get("is_completed"):
            status = Messages.get("progress_completed", lang)
            encouragements = ["encouragement_1", "encouragement_2", "encouragement_3"]
            encouragement = Messages.get(random.choice(encouragements), lang)
            
            progress_msg = Messages.get("progress_recorded", lang).format(
                value=result.get("value", 0),
                target=target,
                unit=unit,
                status=status
            )
            
            await callback.message.edit_text(f"{progress_msg}\n\n{encouragement}")
        else:
            # Update message with new progress
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="+1", callback_data=f"progress_add:{challenge_id}:1"),
                    InlineKeyboardButton(text="+5", callback_data=f"progress_add:{challenge_id}:5"),
                    InlineKeyboardButton(text="+10", callback_data=f"progress_add:{challenge_id}:10"),
                ],
                [
                    InlineKeyboardButton(
                        text=Messages.get("btn_done", lang) + f" ({target})",
                        callback_data=f"progress_done:{challenge_id}"
                    )
                ]
            ])
            
            prompt = Messages.get("progress_log_prompt", lang).format(challenge=name)
            current = result.get("value", 0)
            
            if lang == "ar":
                current_text = f"\n\nالتقدم الحالي: {current}/{target} {unit}"
            else:
                current_text = f"\n\nCurrent: {current}/{target} {unit}"
            
            await callback.message.edit_text(f"{prompt}{current_text}", reply_markup=keyboard)
        
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error adding progress: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.callback_query(F.data.startswith("progress_done:"))
async def callback_done_progress(callback: CallbackQuery) -> None:
    """Mark challenge as done for today."""
    user_id = callback.from_user.id
    lang = await db.get_user_language(user_id)
    challenge_id = int(callback.data.replace("progress_done:", ""))
    
    try:
        user_challenge = await db.get_user_challenge(user_id, challenge_id)
        
        if not user_challenge:
            await callback.answer(Messages.get("error_not_found", lang), show_alert=True)
            return
        
        target = user_challenge.get("target", 1)
        unit = user_challenge.get("unit_ar" if lang == "ar" else "unit_en", "")
        today = date.today().isoformat()
        
        # Record full target as completed
        await db.record_progress(
            user_challenge.get("user_challenge_id"),
            today,
            target
        )
        
        status = Messages.get("progress_completed", lang)
        encouragements = ["encouragement_1", "encouragement_2", "encouragement_3"]
        encouragement = Messages.get(random.choice(encouragements), lang)
        
        progress_msg = Messages.get("progress_recorded", lang).format(
            value=target,
            target=target,
            unit=unit,
            status=status
        )
        
        await callback.message.edit_text(f"{progress_msg}\n\n{encouragement}")
        await callback.answer()
        
        logger.info(f"User {user_id} completed challenge {challenge_id}")
        
    except Exception as e:
        logger.error(f"Error completing challenge: {e}", exc_info=True)
        await callback.answer(Messages.get("error_general", lang), show_alert=True)


@router.message(Command("mystats", "stats", "إحصائياتي"))
async def cmd_my_stats(message: Message) -> None:
    """
    Handle /mystats command.
    
    Shows user's overall statistics across all challenges.
    """
    user_id = message.from_user.id
    lang = await db.get_user_language(user_id)
    
    logger.info(f"Stats requested by user {user_id}")
    
    try:
        stats = await db.get_user_stats(user_id)
        
        title = Messages.get("stats_title", lang)
        active = Messages.get("stats_active_challenges", lang).format(
            count=stats.get("active_challenges", 0)
        )
        completed = Messages.get("stats_completed_days", lang).format(
            count=stats.get("total_completed_days", 0)
        )
        
        # Get streaks for active challenges
        challenges = await db.get_user_active_challenges(user_id)
        
        message_text = f"{title}\n\n{active}\n{completed}\n"
        
        if challenges:
            if lang == "ar":
                message_text += "\n<b>سلاسل الأيام:</b>\n"
            else:
                message_text += "\n<b>Current Streaks:</b>\n"
            
            for challenge in challenges:
                name = challenge.get("name_ar" if lang == "ar" else "name_en", "")
                user_challenge_id = challenge.get("user_challenge_id")
                streak = await db.get_user_streak(user_challenge_id)
                
                if lang == "ar":
                    message_text += f"  {name}: {streak} يوم\n"
                else:
                    message_text += f"  {name}: {streak} days\n"
        
        await message.reply(message_text)
        
    except Exception as e:
        logger.error(f"Error getting stats: {e}", exc_info=True)
        await message.reply(Messages.get("error_general", lang))
