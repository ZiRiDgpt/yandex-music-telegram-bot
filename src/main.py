import asyncio
import logging
import os
import re
from typing import Optional

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import CommandStart
from aiogram.filters import Command
from aiogram.enums import ChatAction
from aiogram.types import Message
from dotenv import load_dotenv

from yandex_music_api import TrackInfo, extract_track_id, fetch_yandex_track_info


load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(name)s  %(message)s",
)
log = logging.getLogger("yandex-music-telegram-bot")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
if not BOT_TOKEN:
    raise RuntimeError(
        "Не задан BOT_TOKEN. Заполните файл .env (или установите переменную окружения BOT_TOKEN)."
    )


URL_RE = re.compile(r"https?://[^\s]+", re.IGNORECASE)

router = Router()

# Небольшой in-memory кэш, чтобы повторные запросы не дёргали Yandex лишний раз.
_cache: dict[str, TrackInfo] = {}
_cache_max = 64
_FETCH_TIMEOUT_SEC = 15


def _extract_yandex_music_url(text: str) -> Optional[str]:
    if not text:
        return None
    for u in URL_RE.findall(text):
        if "music.yandex.ru" in u:
            return u.strip(").,]}>\"'")
    return None


@router.message(CommandStart())
async def start_handler(message: Message):
    log.info("Got /start from chat_id=%s", message.chat.id)
    await message.answer(
        "Пришлите ссылку на ТРЕК в Yandex Музыке (в ссылке должен быть `/track/<id>`).\n"
        "Например: https://music.yandex.ru/album/39837251/track/146408458?utm_source=web&utm_medium=copy_link"
    )


# На случай нестандартных префиксов (например, в группах) продублируем start-хендлер явно.
@router.message(Command("start"))
async def start_fallback_handler(message: Message):
    # Если отработал основной handler, этот обычно не успеет сработать, но для безопасности оставляем.
    log.info("Got /start (fallback) from chat_id=%s", message.chat.id)
    await start_handler(message)


async def _with_typing(bot: Bot, chat_id: int, coro):
    """Показывает 'печатает...' пока выполняется coro."""
    stop = asyncio.Event()

    async def _ticker():
        while not stop.is_set():
            try:
                await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
            except Exception:
                pass
            await asyncio.sleep(2.5)

    task = asyncio.create_task(_ticker())
    try:
        return await coro
    finally:
        stop.set()
        task.cancel()


@router.message()
async def any_message_handler(message: Message):
    y_url = _extract_yandex_music_url(message.text or message.caption or "")
    if not y_url:
        await message.answer("Не вижу ссылку на music.yandex.ru. Пришлите URL трека.")
        return

    # Кэшируем по id трека, чтобы url с разными utm-параметрами
    # (или разными форматами album/.../track/...) давали одинаковый результат.
    track_id = extract_track_id(y_url)
    cache_key = track_id or y_url
    if not track_id:
        await message.answer(
            "Эта ссылка не содержит id трека (нет `/track/<id>`).\n"
            "Нужна именно ссылка на ТРЕК, например: `.../album/<album_id>/track/<id>`."
        )
        return
    if cache_key in _cache:
        info = _cache[cache_key]
        await message.answer(
            f"Название: {info.title}\nАртист: {info.artist}\nДлительность: {info.duration}"
        )
        return

    try:
        await message.answer("Проверяю трек, подождите...")
        bot = message.bot
        chat_id = message.chat.id

        async def _fetch():
            return await fetch_yandex_track_info(y_url)

        info = await _with_typing(
            bot,
            chat_id,
            asyncio.wait_for(_fetch(), timeout=_FETCH_TIMEOUT_SEC),
        )
    except Exception as exc:
        if isinstance(exc, asyncio.TimeoutError):
            await message.answer(
                f"Трек обрабатывается слишком долго (>{_FETCH_TIMEOUT_SEC}с). "
                "Попробуйте повторить запрос позже."
            )
            return
        await message.answer(
            "Не удалось получить данные трека.\n"
            "Возможные причины: ссылка некорректна или API Yandex Music не отдал данные.\n\n"
            f"Ошибка: {type(exc).__name__}: {exc}"
        )
        return

    # Simple cache eviction: drop arbitrary oldest-ish by key order.
    if len(_cache) >= _cache_max:
        _cache.pop(next(iter(_cache.keys())), None)
    _cache[cache_key] = info

    await message.answer(
        f"Название: {info.title}\nАртист: {info.artist}\nДлительность: {info.duration}"
    )


async def main():
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    log.info("Polling started")
    # Уменьшаем polling_timeout, чтобы бот отвечал на /start быстрее после запуска.
    await dp.start_polling(bot, polling_timeout=1)


if __name__ == "__main__":
    asyncio.run(main())

