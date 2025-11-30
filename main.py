import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramAPIError
from aiogram.client.default import DefaultBotProperties

# --- 1. BOT TOKENI VA KANALLAR RO'YXATI ---
TOKEN = os.getenv("TOKEN") 

if not TOKEN:
    logging.error("TOKEN muhit o'zgaruvchisi topilmadi. Iltimos, server sozlamalarini tekshiring.")

CHANNELS = [
    {'id': '@kinochiuzzb', 'title': 'Uzb Tarjima Kino Kanali'},
    {'id': '@khollmirzayev7', 'title': 'Shaxsiy Blog/Kanal'}, 
]

# --- KINO KODLARI VA ULARGA MOS FAYL ID'LARI (YANGILANGAN) ---
# MUHIM: 'RATATUY_FILE_ID' o'rniga o'zingiz topgan uzun IDni joylashtiring!
RATATUY_FILE_ID = "UZUN_RATATUY_VIDEOSI_FILE_IDSI_SHU_YERGA_KIRITILADI" 

MOVIE_DATABASE = {
    # 1-KOD: Ratatuy uchun (Fayl ID orqali yuboriladi)
    '1': RATATUY_FILE_ID, 
    
    # Qolganlari avvalgidek link sifatida qolsin (agar siz buni xohlasangiz)
    '1234': 'https://t.me/kinochiuzzb/2', 
    '5678': 'https://t.me/khollmirzaev7/5', 
    # Keyingi kinolarni Fayl ID orqali qo'shish uchun:
    # '2': 'KEYINGI_KINONING_FILE_IDSI',
}

# --- 2. BOTNING ASOSIY OB'EKTLARINI YARATISH ---
default_props = DefaultBotProperties(parse_mode=ParseMode.HTML)
bot = Bot(token=TOKEN, default=default_props)

dp = Dispatcher()
logging.basicConfig(level=logging.INFO)

# --- 3. YORDAMCHI FUNKSIYA: OBUNANI TEKSHIRISH (O'zgarishsiz) ---
async def check_subscription(user_id):
    """Foydalanuvchining barcha majburiy kanallarga obuna bo'lganligini tekshiradi."""
    is_subscribed = True
    not_subscribed_channels = []
    
    for channel in CHANNELS:
        try:
            member = await bot.get_chat_member(chat_id=channel['id'], user_id=user_id)
            
            if member.status not in ['member', 'creator', 'administrator']:
                is_subscribed = False
                channel_url = f"https://t.me/{channel['id'].replace('@', '')}"
                not_subscribed_channels.append({
                    'title': channel['title'],
                    'url': channel_url
                })
                
        except TelegramBadRequest as e:
            logging.error(f"Kanalni tekshirishda xatolik: {channel['id']} - {e}")
            is_subscribed = False

    return is_subscribed, not_subscribed_channels

# --- 4. START BUYRUG'INI QAYTA ISHLASH (O'zgarishsiz) ---
@dp.message(lambda message: message.text == '/start')
async def handle_start(message: types.Message):
    # ... (kod o'zgarishsiz) ...
    user_id = message.from_user.id
    is_subscribed, not_subscribed_channels = await check_subscription(user_id)

    if is_subscribed:
        # Markdown ishlatish uchun HTML formatini o'chirib, to'g'ridan-to'g'ri yuborish
        await message.reply(
            "🎉 <b>Tabriklaymiz!</b> Siz barcha majburiy kanallarga obuna bo'ldingiz.\n\nIltimos, izlayotgan <b>kinoning kodini</b> kiriting:",
            parse_mode=ParseMode.HTML
        )
    else:
        # ... (obuna tugmalari) ...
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
            "🛑 <b>Uzr,</b> kinoni olish uchun quyidagi kanallarga obuna bo'lishingiz shart:",
            reply_markup=keyboard,
            parse_mode=ParseMode.HTML
        )

# --- 5. OBUNANI QAYTA TEKSHIRISH (O'zgarishsiz) ---
@dp.callback_query(lambda c: c.data == 'check_subs')
async def process_callback_check_subs(callback_query: types.CallbackQuery):
    # ... (kod o'zgarishsiz) ...
    user_id = callback_query.from_user.id
    
    await bot.answer_callback_query(callback_query.id, text="Tekshirilmoqda...", show_alert=False) 

    is_subscribed, _ = await check_subscription(user_id)
    
    if is_subscribed:
        await bot.send_message(
            user_id, 
            "✅ <b>A'lo!</b> Obuna muvaffaqiyatli tekshirildi.\n\nEndi <b>kinoning kodini</b> kiriting:",
            parse_mode=ParseMode.HTML
        )
        try:
            await bot.delete_message(user_id, callback_query.message.message_id)
        except:
            pass 
    else:
        await bot.send_message(
            user_id, 
            "❌ <b>Tekshirish muvaffaqiyatsiz!</b> Iltimos, barcha kanallarga obuna bo'ling va qaytadan tekshirish tugmasini bosing.",
            parse_mode=ParseMode.HTML
        )

# --- 6. KINO KODINI QAYTA ISHLASH (YANGI MANTIQ BILAN) ---
@dp.message()
async def handle_movie_code(message: types.Message):
    user_id = message.from_user.id
    code = message.text.strip() 
    
    is_subscribed, _ = await check_subscription(user_id)
    
    if not is_subscribed:
        await handle_start(message)
        return

    if code in MOVIE_DATABASE:
        movie_data = MOVIE_DATABASE[code]
        
        # Agar bu FAYL ID bo'lsa (ya'ni 1-kod)
        if code == '1':
            if movie_data == RATATUY_FILE_ID:
                await message.reply("⏳ Kino yuborilmoqda. Iltimos, kuting...")
            
            try:
                # Fayl ID orqali video yuborish
                await bot.send_video(
                    chat_id=user_id, 
                    video=movie_data, 
                    caption=f"🎥 **Mana siz so'ragan kino!**\n\n**Kod:** `{code}` - Ratatuy",
                    parse_mode=ParseMode.MARKDOWN
                )
                await bot.send_message(user_id, "✅ Kino muvaffaqiyatli yuborildi. Yana kod kiriting.")
                
            except TelegramAPIError as e:
                logging.error(f"Kino yuborishda xatolik: {e}")
                await message.reply(
                    f"❌ Uzr, kinoni yuborishda xatolik yuz berdi. (Sabab: {e.args[0]}) \n\nIltimos, **Ratatuy IDsi to'g'ri ekanligini tekshiring!**"
                )
            
        # Agar bu oddiy LINK bo'lsa (ya'ni 1234, 5678 kodlari)
        else:
            await message.reply(
                f"🎥 **Mana siz so'ragan kino!**\n\n**Kod:** `{code}`\n\n<a href='{movie_data}'>🎞 Kinoni Ko'rish</a>",
                parse_mode=ParseMode.HTML # HTML parse_mode linklar uchun yaxshi
            )
    else:
        await message.reply("⚠️ **Xatolik!** Kiritingiz kod bazadan topilmadi.\n\nIltimos, kodni tekshirib qayta kiriting.")


# --- 7. BOTNI ISHGA TUSHIRISH (O'zgarishsiz) ---
async def main():
    if not TOKEN:
        logging.critical("Bot tokeni mavjud emas. Ishga tushirish to'xtatildi.")
        return
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot o'chirildi")