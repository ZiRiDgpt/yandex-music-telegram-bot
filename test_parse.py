import asyncio

from src import yandex_music_api as ya


async def main():
    # Example track found via web search.
    url = "https://music.yandex.ru/track/33958934"
    info = await ya.fetch_yandex_track_info(url)
    print(info)

if __name__ == "__main__":
    asyncio.run(main())

