# Built-in modules
import asyncio
import datetime
import logging
import os
import sys
from urllib.parse import urlparse

from db.group_admin import get_allowed_notify_groups, update_group_last_notify_date
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TOKEN")
REDIS_URL = os.getenv("REDIS_URL")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN not found in environment variables")
if not REDIS_URL:
    raise ValueError("REDIS_URL not found in environment variables")


# Aiogram
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# FSM
from aiogram.fsm.storage.redis import RedisStorage

# AsyncIOScheduler
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# db
from db.pool import close_pool, init_pool
from db.queries import get_allowed_notify_user, update_last_notify_date

# Routes
from handlers.admin_commands.admin import router as admin_router
from handlers.admin_commands.mailing_to_user import router as mailing_to_user_router
from handlers.admin_commands.timetable_parsing import router as timetable_parsing_router
from handlers.admin_commands.withdrawal_callbacks import (
    router as withdrawal_callbacks_router,
)
from handlers.admin_commands.withdrawal_open import router as withdrawal_open_router

# Admin withdrawals
from handlers.admin_commands.withdrawals import router as withdrawals_router
from handlers.agreement_callback import router as agreement_callback_router
from handlers.bot_blocked_by_user import router as blocked_by_user_router
from handlers.commands.info import router as info_router

# Handlers
from handlers.commands.start import router as start_router
from handlers.commands.statistic import router as statistic_router
from handlers.for_admins import router as for_admins_router
from handlers.profile_callback import router as profile_router
from handlers.report import router as report_router
from handlers.start_callback import router as start_callback_router
from handlers.text import router as text_router
from handlers.timetable import get_timetable
from handlers.timetable_callback import router as timetable_router
from keyboard.timetable import timetable_keyboard

# Middleware
from middleware.agreement import AgreementMiddleware
from middleware.group_check import GroupCheckMiddleware
from middleware.is_blocked import BlockedMiddleware
from middleware.last_activity import LastActivityMiddleware
from middleware.private_chat import PrivateChatMiddleware

# ================== UTILITIES ==================


def sanitize_url_for_logging(url: str) -> str:
    """Удаляет чувствительные данные из URL для логирования"""
    if "@" in url:
        protocol = url.split("://", 1)
        return f"{protocol}://***@***"
    return "***"




def is_valid_url(url: str, max_length: int = 2048) -> bool:
    """Проверяет валидность URL"""
    if not isinstance(url, str) or len(url) > max_length:
        return False
    try:
        result = urlparse(url)
        return all(
            [
                result.scheme in ("http", "https"),
                result.netloc,
                result.netloc.count(".") > 0,  # Минимум одна точка в домене
            ]
        )
    except Exception:
        return False


# ================== LOGGING SETUP ==================

logging.getLogger("apscheduler").setLevel(logging.WARNING)

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s - %(filename)s:%(lineno)d - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)

logger = logging.getLogger(__name__)

# ================== RATE LIMITER ==================
class RateLimiter:
    """Простой rate limiter на основе token bucket"""

    def __init__(self, rate: int = 20, per: float = 1.0):
        self.rate = rate
        self.per = per
        self.allowance = rate
        self.last_check = asyncio.get_event_loop().time()

    async def acquire(self):
        """Ждет, пока не будет возможность выполнить операцию"""
        current = asyncio.get_event_loop().time()
        time_passed = current - self.last_check
        self.last_check = current

        self.allowance += time_passed * (self.rate / self.per)
        self.allowance = min(self.allowance, self.rate)

        if self.allowance < 1.0:
            sleep_time = (1.0 - self.allowance) * (self.per / self.rate)
            await asyncio.sleep(sleep_time)
            self.allowance = 0.0
        else:
            self.allowance -= 1.0


# ================== BOT MANAGER ==================
class BotManager:
    def __init__(self):
        self.bot: Bot = Bot(
            BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
        self.dp: Dispatcher | None = None
        self.pool = None

        # Сигнал "нужно начать завершение работы" (можно выставить вручную,
        # например командой администратора, не дожидаясь остановки polling)
        self._shutdown_event = asyncio.Event()
        # Сигнал "завершение работы полностью выполнено"
        self._shutdown_done = asyncio.Event()
        # Защита от параллельного/повторного вызова shutdown()
        self._shutdown_lock = asyncio.Lock()

        self.scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
        self.send_queue: asyncio.Queue = asyncio.Queue()
        self.group_send_queue: asyncio.Queue = asyncio.Queue()
        self.rate_limiter = RateLimiter(rate=20, per=1.0)  # 20 сообщений/сек

        self._tasks: list[asyncio.Task] = []
        self.polling_task: asyncio.Task | None = None
        self._redis_available = False

    async def _verify_redis_connection(self) -> bool:
        """Проверяет доступность Redis перед инициализацией"""
        try:
            import redis.asyncio as aioredis

            redis = await asyncio.wait_for(
                aioredis.from_url(REDIS_URL, decode_responses=True), timeout=5.0
            )
            await redis.ping()
            await redis.close()
            logger.info("✅ Redis connection verified")
            return True
        except asyncio.TimeoutError:
            logger.error("❌ Redis connection timeout")
            return False
        except Exception as e:
            logger.error(
                f"❌ Redis connection failed: {sanitize_url_for_logging(REDIS_URL)} - {e}"
            )
            return False

    async def _start_polling(self):
        try:
            logger.info("🚀 Starting polling...")
            await self.dp.start_polling(self.bot)
            logger.info("📴 Polling завершился штатно (например, по сигналу)")
        except asyncio.CancelledError:
            logger.info("📴 Polling cancelled")
        except Exception as e:
            logger.error(f"❌ Polling error: {e}", exc_info=True)

    async def initialize(self):
        try:
            logger.info("🔧 Initializing BotManager...")

            # Проверка Redis
            logger.info("🔗 Connecting to Redis...")
            self._redis_available = await self._verify_redis_connection()

            if not self._redis_available:
                raise ConnectionError(
                    "Redis is not available. Cannot initialize FSM storage."
                )

            # FSM с Redis
            storage = RedisStorage.from_url(
                REDIS_URL,
                state_ttl=24 * 60 * 60,
                data_ttl=24 * 60 * 60,
            )
            self.dp = Dispatcher(storage=storage)
            logger.info("✅ Redis connected successfully")

            self.dp["manager"] = self

            # Роутеры
            self.dp.include_routers(
                start_router,
                agreement_callback_router,
                admin_router,
                mailing_to_user_router,
                withdrawals_router,
                withdrawal_open_router,
                withdrawal_callbacks_router,
                profile_router,
                timetable_parsing_router,
                timetable_router,
                blocked_by_user_router,
                info_router,
                statistic_router,
                start_callback_router,
                report_router,
                for_admins_router,
                text_router,
            )

            # Middleware
            self.dp.message.middleware(BlockedMiddleware())
            self.dp.callback_query.middleware(BlockedMiddleware())
            self.dp.message.middleware(PrivateChatMiddleware())
            self.dp.callback_query.middleware(PrivateChatMiddleware())
            self.dp.message.middleware(LastActivityMiddleware())
            self.dp.callback_query.middleware(LastActivityMiddleware())
            self.dp.message.middleware(AgreementMiddleware())
            self.dp.callback_query.middleware(AgreementMiddleware())
            self.dp.message.middleware(GroupCheckMiddleware())
            self.dp.callback_query.middleware(GroupCheckMiddleware())

            logger.info("✅ Routers and middleware configured")

            # База данных
            logger.info("🗄️ Initializing database pool...")
            self.pool = await asyncio.wait_for(init_pool(), timeout=10.0)
            logger.info("✅ Database pool initialized")

            # Фоновые задачи
            sender_task = asyncio.create_task(
                self.sender_worker(), name="sender_worker"
            )
            self._tasks.append(sender_task)
            logger.info("✅ Sender worker started")

            group_sender_task = asyncio.create_task(
                self.group_sender_worker(), name="group_sender_worker"
            )
            self._tasks.append(group_sender_task)
            logger.info("✅ Group sender worker started")

            await self.start_scheduler()
            logger.info("✅ Scheduler started")

            # 🚀 Запуск polling
            polling_task = asyncio.create_task(self._start_polling(), name="polling")
            self._tasks.append(polling_task)
            self.polling_task = polling_task

            logger.info("✅ BotManager initialized successfully")

        except asyncio.TimeoutError:
            logger.error("❌ Initialization timeout")
            await self.shutdown()
            raise
        except Exception as e:
            logger.error(f"❌ Initialization failed: {e}", exc_info=True)
            await self.shutdown()
            raise

    # ================== SCHEDULER ==================

    async def start_scheduler(self):
        try:
            self.scheduler.add_job(
                self.process_notifications,
                CronTrigger(second=0),
                id="schedule_dispatcher",
                replace_existing=True,
                max_instances=1,
                misfire_grace_time=59,
            )

            self.scheduler.add_job(
                self.process_group_notifications,
                CronTrigger(second=0),
                id="group_schedule_dispatcher",
                replace_existing=True,
                max_instances=1,
                misfire_grace_time=59,
            )

            self.scheduler.start()

            logger.info("📅 Scheduler started")

        except Exception as e:
            logger.error(
                f"❌ Scheduler start failed: {e}",
                exc_info=True,
            )
            raise

    async def process_notifications(self):
        try:
            users = await asyncio.wait_for(
                get_allowed_notify_user(),
                timeout=10.0,
            )

            if not users:
                logger.debug("No users to notify")
                return

            logger.debug(f"Processing notifications for {len(users)} users")

            for user in users:
                try:
                    await self.send_schedule_to_user(user)
                except Exception as e:
                    logger.error(f"Error processing user {user[0]}: {e}")
                    continue

        except asyncio.TimeoutError:
            logger.warning("⚠️ Database query timeout in process_notifications")
        except Exception as e:
            logger.error(f"❌ Error in process_notifications: {e}", exc_info=True)

    async def process_group_notifications(self):
        try:
            groups = await asyncio.wait_for(
                get_allowed_notify_groups(),
                timeout=10.0,
            )

            if not groups:
                logger.debug("No groups to notify")
                return

            logger.debug(
                f"Processing group notifications for {len(groups)} groups"
            )

            for group in groups:
                try:
                    await self.send_schedule_to_group(group)

                except Exception as e:
                    logger.error(
                        f"Error processing group {group[0]}: {e}",
                        exc_info=True,
                    )
                    continue

        except asyncio.TimeoutError:
            logger.warning(
                "⚠️ Database query timeout in process_group_notifications"
            )

        except Exception as e:
            logger.error(
                f"❌ Error in process_group_notifications: {e}",
                exc_info=True,
            )

    async def send_schedule_to_user(self, user):
        try:
            user_id = user[0]


            group_name = user[6]
            study_form = user[14]

            if not isinstance(group_name, str) or len(group_name) > 100:
                logger.error(f"Invalid group_name for user {user_id}: {group_name}")
                return

            today = datetime.datetime.now().date()

            try:
                result, urls = await asyncio.wait_for(
                    get_timetable(group_name=group_name, offset=0, form=study_form),
                    timeout=10.0,
                )
            except asyncio.TimeoutError:
                logger.warning(f"Timetable fetch timeout for user {user_id}")
                return

            if not result:
                logger.debug(f"No timetable result for user {user_id}")
                return

            schedule_text = result[0] if isinstance(result, tuple) else result

            if any(
                phrase in schedule_text
                for phrase in [
                    "Дата находится вне диапазона учебного семестра",
                    "Нет занятий",
                ]
            ):
                logger.debug(f"No classes for user {user_id}")
                return


            await self.send_queue.put((user_id, schedule_text, urls))

            try:
                await asyncio.wait_for(
                    update_last_notify_date(user_id, today), timeout=5.0
                )
            except asyncio.TimeoutError:
                logger.warning(f"Failed to update notify date for user {user_id}")

        except Exception as e:
            logger.error(f"❌ Error in send_schedule_to_user: {e}", exc_info=True)

    async def send_schedule_to_group(self, group):
        try:
            group_id = group[0]
            group_name = group[5]
            study_form = group[6]
            message_thread_id = group[7]

            today = datetime.datetime.now().date()

            result, urls = await asyncio.wait_for(
                get_timetable(
                    group_name=group_name,
                    offset=0,
                    form=study_form,
                ),
                timeout=10.0,
            )

            if not result:
                logger.debug(
                    f"No timetable result for group {group_id}"
                )
                return

            schedule_text = (
                result[0]
                if isinstance(result, tuple)
                else result
            )

            if any(
                phrase in schedule_text
                for phrase in [
                    "Дата находится вне диапазона учебного семестра",
                    "Нет занятий",
                ]
            ):
                logger.debug(
                    f"No classes for group {group_id}"
                )

                # Важно: помечаем как отправленное,
                # чтобы каждую минуту не проверять эту же группу.
                await update_group_last_notify_date(
                    group_id,
                    today,
                )

                return

            await self.group_send_queue.put(
                (
                    group_id,
                    schedule_text,
                    urls,
                    message_thread_id
                )
            )

            await asyncio.wait_for(
                update_group_last_notify_date(group_id, today),
                timeout=5.0,
            )

        except asyncio.TimeoutError:
            logger.warning(
                f"Timetable fetch timeout for group {group_id}"
            )

        except Exception as e:
            logger.error(
                f"❌ Error in send_schedule_to_group "
                f"{group_id}: {e}",
                exc_info=True,
            )

    async def sender_worker(self):
        logger.info("🚀 Sender worker started")

        while not self._shutdown_event.is_set():
            try:
                user_id, text, urls = await asyncio.wait_for(
                    self.send_queue.get(), timeout=1.0
                )
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                logger.info("Sender worker cancelled")
                break
            except Exception as e:
                logger.error(f"Error getting message from queue: {e}")
                continue

            try:
                await self.rate_limiter.acquire()

                await self.bot.send_message(
                    chat_id=user_id, text=text, reply_markup=timetable_keyboard(urls=urls)
                )
                logger.debug(f"✅ Message sent to {user_id}")

            except Exception as e:
                logger.error(f"❌ Send error to {user_id}: {e}")
            finally:
                self.send_queue.task_done()

    async def group_sender_worker(self):
        logger.info("🚀 Group sender worker started")

        while not self._shutdown_event.is_set():
            try:
                group_id, text, urls, message_thread_id = await asyncio.wait_for(
                    self.group_send_queue.get(),
                    timeout=1.0,
                )

            except asyncio.TimeoutError:
                continue

            except asyncio.CancelledError:
                logger.info("Group sender worker cancelled")
                break

            except Exception as e:
                logger.error(
                    f"Error getting group message from queue: {e}"
                )
                continue

            try:
                await self.rate_limiter.acquire()


                await self.bot.send_message(
                    chat_id=group_id,
                    text=text,
                    message_thread_id=message_thread_id,
                    parse_mode="HTML"
                )

                logger.debug(
                    f"✅ Group message sent to {group_id}"
                )

            except Exception as e:
                logger.error(
                    f"❌ Group send error to {group_id}: {e}",
                    exc_info=True,
                )

            finally:
                self.group_send_queue.task_done()

    # ================== SHUTDOWN ==================

    async def shutdown(self):
        async with self._shutdown_lock:
            if self._shutdown_done.is_set():
                logger.debug("Shutdown already completed, skipping")
                return

            logger.info("🛑 Starting graceful shutdown...")
            self._shutdown_event.set()

            # Отменяем фоновые задачи (sender_worker, polling — если ещё жив)
            try:
                for task in self._tasks:
                    if not task.done():
                        task.cancel()

                await asyncio.wait_for(
                    asyncio.gather(*self._tasks, return_exceptions=True), timeout=5.0
                )
                logger.info("✅ All tasks cancelled")

            except asyncio.TimeoutError:
                logger.warning("⚠️ Some tasks did not shutdown gracefully")
            except Exception as e:
                logger.error(f"Error cancelling tasks: {e}")

            # Закрываем Dispatcher storage
            try:
                if self.dp and hasattr(self.dp, "storage") and self.dp.storage:
                    await self.dp.storage.close()
                    logger.info("✅ Storage closed")
            except Exception as e:
                logger.error(f"Error closing storage: {e}")

            # Закрываем bot session
            try:
                await self.bot.session.close()
                logger.info("✅ Bot session closed")
            except Exception as e:
                logger.error(f"Error closing bot session: {e}")

            # Закрываем database pool
            try:
                if self.pool:
                    await close_pool()
                    logger.info("✅ Database pool closed")
            except Exception as e:
                logger.error(f"Error closing database: {e}")

            # Останавливаем scheduler
            try:
                if self.scheduler.running:
                    self.scheduler.shutdown(wait=False)
                    logger.info("✅ Scheduler stopped")
            except Exception as e:
                logger.error(f"Error stopping scheduler: {e}")

            logger.info("🎯 BotManager shutdown complete")
            self._shutdown_done.set()

    def trigger_shutdown(self):
        """Сигнал для начала shutdown (сам shutdown не выполняет).
        Можно вызывать вручную, например из admin-команды бота."""
        if not self._shutdown_event.is_set():
            self._shutdown_event.set()
            logger.info("Shutdown triggered")

    async def wait_for_shutdown(self, timeout: float = 3600.0):
        shutdown_waiter = asyncio.ensure_future(self._shutdown_event.wait())
        waiters = {shutdown_waiter}
        if self.polling_task is not None:
            waiters.add(self.polling_task)

        try:
            done, _ = await asyncio.wait(
                waiters, timeout=timeout, return_when=asyncio.FIRST_COMPLETED
            )
        finally:
            if not shutdown_waiter.done():
                shutdown_waiter.cancel()

        if not done:
            logger.warning("⚠️ Shutdown timeout exceeded, forcing shutdown")
        elif self.polling_task in done and not self._shutdown_event.is_set():
            logger.info("📴 Polling завершился — инициируем полное завершение работы")

        # В любом случае переходим к полному shutdown
        self.trigger_shutdown()


# ================== MAIN ==================


async def main():
    manager = BotManager()
    exit_code = 0

    try:
        await manager.initialize()
        logger.info("✅ BotManager initialized successfully")
        logger.info("⏹️ Press Ctrl+C to stop the bot")

        await manager.wait_for_shutdown()

    except KeyboardInterrupt:
        logger.info("👋 Keyboard interrupt received")

    except Exception as e:
        logger.error(f"❌ Unexpected error in main: {e}", exc_info=True)
        exit_code = 1

    finally:
        await manager.shutdown()
        sys.exit(exit_code)


if __name__ == "__main__":
    try:
        import selectors
        asyncio.run(
            main(),
            loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()),
        )
    except KeyboardInterrupt:
        logger.info("👋 Application terminated by user")
    except Exception as e:
        logger.error(f"💥 Fatal error: {e}", exc_info=True)
    finally:
        logger.info("🎯 Application stopped completely")
