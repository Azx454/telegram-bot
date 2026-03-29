import os
import re
import asyncio
import logging
import time
from threading import Thread
from flask import Flask
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

# --- АНТИ-СОН ---
flask_app = Flask('')

@flask_app.route('/')
def home():
    return "Bot is alive!"

def run_flask():
    flask_app.run(host='0.0.0.0', port=8000)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN не задан!")

bot = Bot(token=TOKEN)
dp = Dispatcher()

user_data = {}

GROUP_LINK = "https://t.me/+gAjyaXQPy9gxN2My"
ADMIN_IDS = {8095704696, 7936631769}
DATA_FILE = "users.txt"


def load_users():
    users = {}
    if not os.path.exists(DATA_FILE):
        return users
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(":")
            if len(parts) == 4:
                uid, nick, password, ts = parts
                users[int(uid)] = {"nick": nick, "password": password, "joined_at": int(ts)}
    return users


def save_user(uid, nick, password, joined_at):
    with open(DATA_FILE, "a", encoding="utf-8") as f:
        f.write(f"{uid}:{nick}:{password}:{joined_at}\n")


@dp.message(Command("myid"))
async def myid(msg: types.Message):
    await msg.answer(f"🆔 Твой Telegram ID: <code>{msg.from_user.id}</code>", parse_mode="HTML")


@dp.message(Command("getusers"))
async def get_users(msg: types.Message):
    if msg.from_user.id not in ADMIN_IDS:
        await msg.answer("❌ У тебя нет доступа к этой команде.")
        return
    if not os.path.exists(DATA_FILE):
        await msg.answer("📭 Файл пуст — пока никто не зарегистрировался.")
        return
    with open(DATA_FILE, "rb") as f:
        await msg.answer_document(types.BufferedInputFile(f.read(), filename="users.txt"))


@dp.message(Command("stats"))
async def stats(msg: types.Message):
    uid = msg.from_user.id
    users = load_users()
    if uid not in users:
        await msg.answer("❌ Ты ещё не зарегистрирован. Напиши /start чтобы начать.")
        return
    user = users[uid]
    hours = int((time.time() - user["joined_at"]) / 3600)
    minutes = int((time.time() - user["joined_at"]) % 3600 / 60)
    await msg.answer(
        f"📊 <b>Твоя статистика</b>\n\n"
        f"🎮 Ник: <b>{user['nick']}</b>\n"
        f"⏱ В группе: <b>{hours} ч. {minutes} мин.</b>",
        parse_mode="HTML"
    )


@dp.message(Command("start"))
async def start(msg: types.Message):
    user_data.pop(msg.from_user.id, None)

    users = load_users()
    if msg.from_user.id in users:
        user = users[msg.from_user.id]
        hours = int((time.time() - user["joined_at"]) / 3600)
        minutes = int((time.time() - user["joined_at"]) % 3600 / 60)
        await msg.answer(
            f"✅ Ты уже зарегистрирован!\n\n"
            f"🎮 Ник: <b>{user['nick']}</b>\n"
            f"⏱ В группе: <b>{hours} ч. {minutes} мин.</b>\n\n"
            f"Используй /stats чтобы посмотреть статистику.",
            parse_mode="HTML"
        )
        return

    await msg.answer(
        "👋 Привет!\n\n"
        "Напиши ник в формате:\n"
        "👉 Ivan_Petrov"
    )


@dp.message()
async def handle_message(msg: types.Message):
    uid = msg.from_user.id

    if uid not in user_data:
        nick = msg.text.strip()
        if not re.match(r'^[A-Z][a-z]+_[A-Z][a-z]+$', nick):
            await msg.answer("❌ Неверный формат! Пример: Ivan_Petrov")
            return

        users = load_users()
        nicks = [u["nick"] for u in users.values()]
        if nick in nicks:
            await msg.answer("❌ Такой ник уже занят! Выбери другой.")
            return

        user_data[uid] = {"nick": nick}
        await msg.answer("🔒 Придумай любой пароль (НЕ от SAMP):")
        return

    if "password" not in user_data[uid]:
        password = msg.text.strip()
        user_data[uid]["password"] = password
        joined_at = int(time.time())

        save_user(uid, user_data[uid]["nick"], password, joined_at)

        await msg.answer(
            f"✅ Данные сохранены!\n\n"
            f"👉 Вступай:\n{GROUP_LINK}"
        )
        user_data.pop(uid, None)


async def main():
    await bot.set_my_commands([
        types.BotCommand(command="start", description="🚀 Регистрация"),
        types.BotCommand(command="stats", description="📊 Моя статистика"),
    ])
    await bot.set_my_commands([
        types.BotCommand(command="start", description="🚀 Регистрация"),
        types.BotCommand(command="stats", description="📊 Моя статистика"),
        types.BotCommand(command="getusers", description="📁 Получить список пользователей"),
    ], scope=types.BotCommandScopeChat(chat_id=8095704696))
    await bot.set_my_commands([
        types.BotCommand(command="start", description="🚀 Регистрация"),
        types.BotCommand(command="stats", description="📊 Моя статистика"),
        types.BotCommand(command="getusers", description="📁 Получить список пользователей"),
    ], scope=types.BotCommandScopeChat(chat_id=7936631769))
    await dp.start_polling(bot)

if __name__ == "__main__":
    keep_alive()
    asyncio.run(main())
