# Yandex Music Track Info Bot (Telegram)

Бот принимает ссылку на трек в `music.yandex.ru` и возвращает:
название, артиста и длительность.

## Что умеет

1. Сообщения вида `https://music.yandex.ru/track/<id>` (или с вложенным `album/.../track/...`)
2. Достаёт данные о треке через библиотеку `yandex-music` (Yandex Music API) и возвращает название, артиста и длительность.

## Установка

```powershell
cd "c:\Users\wergh\Rezume\yandex-music-telegram-bot"
python -m pip install -r requirements.txt
```

## Запуск

1. Создайте бота у `@BotFather`, получите `BOT_TOKEN`
2. Откройте `.env.example`, заполните `BOT_TOKEN`
3. Переименуйте файл в `.env`
4. Запустите:

```powershell
python .\src\main.py
```

## Использование

Отправьте боту ссылку на трек Yandex Music.

Пример:
`https://music.yandex.ru/album/39837251/track/146408458?utm_source=web&utm_medium=copy_link`

Важно: нужна именно ссылка на трек, чтобы в URL был фрагмент `/track/<id>`.

## Ссылка для документа (https://...)

Самый простой вариант для текста `https://...` — это ссылка в формате:
`https://t.me/<ваш_bot_username>`

Её можно получить после создания бота в `@BotFather` (в Telegram откройте профиль бота и скопируйте ссылку).

> Примечание: если вам нужно именно `https://<домен>/...` (webhook), скажите — добавлю webhook-режим.
