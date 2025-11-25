import os  # << TOKENni muhit o'zgaruvchisidan olish uchun
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.client.default import DefaultBotProperties # Aiogram 3.x versiyasiga moslash uchun


# 1. BOT TOKENI VA KANALLAR RO'YXATI
# TOKENni to'g'ridan-to'g'ri kodda saqlash o'rniga, os.getenv orqali olamiz.
# Serverda (Render/Railway) 'TOKEN' nomli muhit o'zgaruvchisiga qiymatni kiritishingiz kerak.
TOKEN = os.getenv("TOKEN") 

if not TOKEN:
    logging.error("TOKEN muhit o'zgaruvchisi topilmadi. Iltimos, server sozlamalarini tekshiring.")
    # Agar mahalliy ishga tushirmoqchi bo'lsangiz, .env faylidan o'qish mumkin.

# Foydalanuvchi obuna bo'lishi kerak bo'lgan kanallar ro'yxati
# KANAL ID'larini to'g'ri ekanligiga ishonch hosil qiling
CHANNELS = [
    {'id': '@kinochiuzzb', 'title': 'Uzb Tarjima Kino Kanali'},
    {'id': '@khollmirzayev7', 'title': 'Shaxsiy Blog/Kanal'}, 
]

# Kino kodlari va ularga mos fayl ID'lari (yoki Linklar)
MOVIE_DATABASE = {
    '1234': 'https://t.me/kinochiuzzb/2', 
    '5678': 'https://t.me/khollmirzaev7/5', 
    # Keyingi kinolarni shu yerga qo'shing
}

# 2. BOTNING ASOSIY OB'EKTLARINI YARATISH
# Aiogram 3.x uchun parse_mode ni DefaultBotProperties orqali kiritish
default_props = DefaultBotProperties(parse_mode=ParseMode.HTML)
bot = Bot(token=TOKEN, default=default_props)

dp = Dispatcher()
logging.basicConfig(level=logging.INFO)


# 3. YORDAMCHI FUNKSIYA: OBUNANI TEKSHIRISH
async def check_subscription(user_id):
    """Foydalanuvchining barcha majburiy kanallarga obuna bo'lganligini tekshiradi."""
    is_subscribed = True
    not_subscribed_channels = []
    
    for channel in CHANNELS:
        try:
            # get_chat_member() orqali obunani tekshiramiz
            member = await bot.get_chat_member(chat_id=channel['id'], user_id=user_id)
            
            # Agar status 'member', 'creator' yoki 'administrator' bo'lmasa, demak obuna yo'q
            if member.status not in ['member', 'creator', 'administrator']:
                is_subscribed = False
                channel_url = f"https://t.me/{channel['id'].replace('@', '')}"
                not_subscribed_channels.append({
                    'title': channel['title'],
                    'url': channel_url
                })
                
        except TelegramBadRequest as e:
            # Agar bot kanal admini bo'lmasa, bu xato yuzaga keladi.
            logging.error(f"Kanalni tekshirishda xatolik: {channel['id']} - {e}")
            is_subscribed = False

    return is_subscribed, not_subscribed_channels

# 4. START BUYRUG'INI QAYTA ISHLASH (Asosiy mantiq)
@dp.message(lambda message: message.text == '/start')
async def handle_start(message: types.Message):
    user_id = message.from_user.id
    is_subscribed, not_subscribed_channels = await check_subscription(user_id)

    if is_subscribed:
        await message.reply("🎉 **Tabriklaymiz!** Siz barcha majburiy kanallarga obuna bo'ldingiz.\n\nIltimos, izlayotgan **kinoning kodini** kiriting:")
    else:
        # Inline tugmalar ro'yxatini yaratish
        inline_keyboard_buttons = []
        for channel in not_subscribed_channels:
            inline_keyboard_buttons.append(
                [types.InlineKeyboardButton(text=f"👉 {channel['title']} 👈", url=channel['url'])]
            )
        
        inline_keyboard_buttons.append(
            [types.InlineKeyboardButton(text="✅ Obunani Tekshirish", callback_data="check_subs")]
        )
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=inline_keyboard_buttons)
        
        await message.reply(
            "🛑 **Uzr,** kinoni olish uchun quyidagi kanallarga obuna bo'lishingiz shart:",
            reply_markup=keyboard
        )

# 5. OBUNANI QAYTA TEKSHIRISH (Inline tugma bosilganda)
@dp.callback_query(lambda c: c.data == 'check_subs')
async def process_callback_check_subs(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    
    await bot.answer_callback_query(callback_query.id, text="Tekshirilmoqda...", show_alert=False) 

    is_subscribed, _ = await check_subscription(user_id)
    
    if is_subscribed:
        await bot.send_message(
            user_id, 
            "✅ **A'lo!** Obuna muvaffaqiyatli tekshirildi.\n\nEndi **kinoning kodini** kiriting:"
        )
        try:
            await bot.delete_message(user_id, callback_query.message.message_id)
        except:
            pass 
    else:
        await bot.send_message(
            user_id, 
            "❌ **Tekshirish muvaffaqiyatsiz!** Iltimos, barcha kanallarga obuna bo'ling va qaytadan tekshirish tugmasini bosing."
        )


# 6. KINO KODINI QAYTA ISHLASH (Barcha oddiy xabarlar uchun)
@dp.message()
async def handle_movie_code(message: types.Message):
    user_id = message.from_user.id
    code = message.text.strip() 
    
    # 1. Avval obunani tekshiramiz
    is_subscribed, _ = await check_subscription(user_id)
    
    if not is_subscribed:
        await handle_start(message)
        return

    # 2. Obuna bor, kodni bazadan tekshiramiz
    if code in MOVIE_DATABASE:
        movie_link = MOVIE_DATABASE[code]
        
        await message.reply(
            f"🎥 **Mana siz so'ragan kino!**\n\n**Kod:** `{code}`\n\n[Kinoni Ko'rish]({movie_link})",
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        await message.reply("⚠️ **Xatolik!** Kiritingiz kod bazadan topilmadi.\n\nIltimos, kodni tekshirib qayta kiriting.")


# 7. BOTNI ISHGA TUSHIRISH
async def main():
    if not TOKEN:
        # Token bo'lmasa, ishga tushirmaymiz
        logging.critical("Bot tokeni mavjud emas. Ishga tushirish to'xtatildi.")
        return
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot o'chirildi")

        