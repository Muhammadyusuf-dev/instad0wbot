import os
import re
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram import F
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_USERNAME = os.getenv("CHANNEL_USERNAME", "@MuhammadyusufUS")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

if not BOT_TOKEN:
    raise ValueError("Xatolik: BOT_TOKEN topilmadi! .env faylini tekshiring.")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

INSTAGRAM_URL_RE = re.compile(
    r"https?://(?:www\.)?(?:m\.)?instagram\.com/[^\s]+",
    flags=re.IGNORECASE
)

def convert_instagram_to_kkinstagram(url: str) -> str:
    """instagram.com -> kkinstagram.com"""
    return re.sub(
        r"https?://(?:www\.)?(?:m\.)?instagram\.com",
        "https://kkinstagram.com",
        url,
        flags=re.IGNORECASE
    )

async def check_subscription(user_id: int) -> bool:
    """
    Foydalanuvchi kanalga obuna bo‘lganmi, tekshiradi.
    True -> obuna bo‘lgan, False -> obuna bo‘lmagan
    """
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status in ["member", "administrator", "creator"]
    except Exception:
        return False

@dp.message(CommandStart())
async def start_cmd(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "No username"
    full_name = message.from_user.full_name

    # 🔔 Adminga xabar yuborish
    try:
        await bot.send_message(
            chat_id=ADMIN_ID,
            text=f"👤 <b>Yangi foydalanuvchi botga start berdi:</b>\n\n"
                 f"ID: <code>{user_id}</code>\n"
                 f"Username: @{username}\n"
                 f"Ism: {full_name}",
            parse_mode="HTML"
        )
    except Exception as e:
        print("Adminga xabar yuborishda xato:", e)

    # 🔍 Foydalanuvchi obunasini tekshirish
    is_subscribed = await check_subscription(user_id)
    if not is_subscribed:
        keyboard = types.InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    types.InlineKeyboardButton(
                        text="📢 Kanalga obuna bo‘lish",
                        url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}"
                    )
                ],
                [
                    types.InlineKeyboardButton(
                        text="✅ Obuna bo‘ldim",
                        callback_data="check_subscribe"
                    )
                ]
            ]
        )
        await message.answer(
            "🚫 Botdan foydalanish uchun quyidagi kanalga obuna bo‘ling:",
            reply_markup=keyboard
        )
        return

    await message.answer(
        "👋 Salom!\nInstagram reel yoki video havolasini yuboring — "
        "men sizga videoni topib beraman! 🎬",
        parse_mode="HTML"
    )

@dp.callback_query(F.data == "check_subscribe")
async def check_subscribe_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    is_subscribed = await check_subscription(user_id)

    if is_subscribed:
        await callback.message.edit_text(
            "✅ Obuna tekshirildi! Endi Instagram havolasini yuboring 🎬"
        )
    else:
        await callback.answer("🚫 Hali obuna bo‘lmagansiz!", show_alert=True)

@dp.message(F.text)
async def handle_instagram_link(message: types.Message):
    # 🔍 Foydalanuvchi obunasini tekshirish
    user_id = message.from_user.id
    if not await check_subscription(user_id):
        keyboard = types.InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    types.InlineKeyboardButton(
                        text="📢 Kanalga obuna bo‘lish",
                        url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}"
                    )
                ],
                [
                    types.InlineKeyboardButton(
                        text="✅ Obuna bo‘ldim",
                        callback_data="check_subscribe"
                    )
                ]
            ]
        )
        await message.answer(
            "🚫 Botdan foydalanish uchun kanalga obuna bo‘lishingiz kerak!",
            reply_markup=keyboard
        )
        return

    # ✅ Agar obuna bo‘lgan bo‘lsa, davom etamiz
    text = message.text.strip()
    found = INSTAGRAM_URL_RE.findall(text)

    if not found:
        return

    url = found[0]
    converted = convert_instagram_to_kkinstagram(url)

    # Loader bilan boshlaymiz
    hidden_link = (f'<a href="{converted}">🎥</a> Mana sizning videoingiz 😁\n'
                   f'🤖 @instad0wbot orqali yuklab olindi.')
    loader_suffix = "\n\n⏳ Yuklanmoqda..."
    sent_msg = await message.answer(
        hidden_link + loader_suffix,
        parse_mode="HTML",
        disable_web_page_preview=False
    )

    await asyncio.sleep(2)

    final_text = (
        f'{hidden_link}\n\n'
        '📥 <b>Videoni yuklab olishingiz mumkin.</b>'
    )

    try:
        await bot.edit_message_text(
            text=final_text,
            chat_id=sent_msg.chat.id,
            message_id=sent_msg.message_id,
            parse_mode="HTML",
            disable_web_page_preview=False
        )
    except Exception as e:
        print("Xabarni tahrirlashda xato:", e)

async def main():
    print("🚀 Bot ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())