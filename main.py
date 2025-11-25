from aiogram.client.default import DefaultBotProperties
# ... qolgan importlar
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest

# 1. BOT TOKENI VA KANALLAR RO'YXATI
# O'zingizning bot tokeningiz
TOKEN = "8515303910:AAEDPMfIH69E30CB5naji4p42PrpUZVe_V8" 

# Foydalanuvchi obuna bo'lishi kerak bo'lgan kanallar ro'yxati
# Chat_ID sifatida @username yoki -100 bilan boshlangan raqamli ID ishlatiladi
CHANNELS = [
    # Kanal 1: uzb_tarjimakino
    # Raqamli ID ishlatish ishonchliroq, lekin @username ham ishlaydi (bot administrator bo'lsa)
    {'id': '@kinochiuzzb', 'title': 'Uzb Tarjima Kino Kanali'},
    
    # Kanal 2: Sizning shaxsiy profilingiz/kanalingiz
    {'id': '@khollmirzayev7', 'title': 'Shaxsiy Blog/Kanal'}, 
]

# Kino kodlari va ularga mos fayl ID'lari (yoki Linklar)
MOVIE_DATABASE = {
    '1234': 'https://t.me/kinochiuzzb/2', # Misol: Kod 1234 uchun kinoning linki
    '5678': 'https://t.me/khollmirzaev7/5', # Misol: Kod 5678 uchun kinoning linki
    # Haqiqiy kinolaringiz kodlari va linklarini shu yerga kiriting!
}

# 2. BOTNING ASOSIY OB'EKTLARINI YARATISH
# DefaultBotProperties obyektini yaratish
default_props = DefaultBotProperties(parse_mode=ParseMode.HTML)

# Botni yaratishda 'parse_mode' o'rniga 'default' argumentidan foydalanish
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
            # get_chat_member(chat_id, user_id) orqali obunani tekshiramiz
            member = await bot.get_chat_member(chat_id=channel['id'], user_id=user_id)
            
            # Agar status 'member', 'creator' yoki 'administrator' bo'lmasa, demak obuna yo'q
            # 'left' yoki 'kicked' bo'lsa
            if member.status not in ['member', 'creator', 'administrator']:
                is_subscribed = False
                # Obuna tugmasi uchun URL yaratamiz
                channel_url = f"https://t.me/{channel['id'].replace('@', '')}"
                not_subscribed_channels.append({
                    'title': channel['title'],
                    'url': channel_url
                })
                
        except TelegramBadRequest as e:
            # Agar bot kanal admini bo'lmasa yoki kanal topilmasa, bu xato yuzaga keladi.
            logging.error(f"Kanalni tekshirishda xatolik: {channel['id']} - {e}")
            is_subscribed = False
            # Bu yerda bot ishlamay qolmasligi uchun break/continue ishlatish mumkin

    return is_subscribed, not_subscribed_channels

# 4. START BUYRUG'INI QAYTA ISHLASH (Asosiy mantiq)
@dp.message(lambda message: message.text == '/start')
async def handle_start(message: types.Message):
    user_id = message.from_user.id
    is_subscribed, not_subscribed_channels = await check_subscription(user_id)

    if is_subscribed:
        # Obuna bo'lgan bo'lsa, kodni so'raymiz
        await message.reply("🎉 **Tabriklaymiz!** Siz barcha majburiy kanallarga obuna bo'ldingiz.\n\nIltimos, izlayotgan **kinoning kodini** kiriting:")
    else:
        # Obuna bo'lmagan bo'lsa, obuna tugmalarini yuboramiz
        
        # Inline tugmalar ro'yxatini yaratish
        inline_keyboard_buttons = []
        for channel in not_subscribed_channels:
            # Har bir obuna bo'lmagan kanal uchun alohida tugma
            inline_keyboard_buttons.append(
                [types.InlineKeyboardButton(text=f"👉 {channel['title']} 👈", url=channel['url'])]
            )
        
        # Oxirida tekshirish tugmasini qo'shamiz
        inline_keyboard_buttons.append(
            [types.InlineKeyboardButton(text="✅ Obunani Tekshirish", callback_data="check_subs")]
        )
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=inline_keyboard_buttons)
        
        # Xabarni yuborish
        await message.reply(
            "🛑 **Uzr,** kinoni olish uchun quyidagi kanallarga obuna bo'lishingiz shart:",
            reply_markup=keyboard
        )

# 5. OBUNANI QAYTA TEKSHIRISH (Inline tugma bosilganda)
@dp.callback_query(lambda c: c.data == 'check_subs')
async def process_callback_check_subs(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    
    # Oldingi yuklanish belgisini o'chirish
    await bot.answer_callback_query(callback_query.id, text="Tekshirilmoqda...", show_alert=False) 

    is_subscribed, _ = await check_subscription(user_id)
    
    if is_subscribed:
        # Obuna bo'lgan bo'lsa
        await bot.send_message(
            user_id, 
            "✅ **A'lo!** Obuna muvaffaqiyatli tekshirildi.\n\nEndi **kinoning kodini** kiriting:"
        )
        # Oldingi ogohlantirish xabarini o'chirish (tozalik uchun)
        try:
            await bot.delete_message(user_id, callback_query.message.message_id)
        except:
            pass # Agar xabarni o'chirishda xatolik bo'lsa (masalan, eski xabar bo'lsa)
    else:
        # Hali ham obuna bo'lmagan bo'lsa, ogohlantiramiz
        await bot.send_message(
            user_id, 
            "❌ **Tekshirish muvaffaqiyatsiz!** Iltimos, barcha kanallarga obuna bo'ling va qaytadan tekshirish tugmasini bosing."
        )


# 6. KINO KODINI QAYTA ISHLASH (Barcha oddiy xabarlar uchun)
@dp.message()
async def handle_movie_code(message: types.Message):
    user_id = message.from_user.id
    code = message.text.strip() # Foydalanuvchi yuborgan matn
    
    # 1. Avval obunani tekshiramiz
    is_subscribed, _ = await check_subscription(user_id)
    
    if not is_subscribed:
        # Agar obuna yo'q bo'lsa, /start funksiyasini chaqiramiz (yana tekshirish tugmasini ko'rsatish uchun)
        await handle_start(message)
        return

    # 2. Obuna bor, kodni bazadan tekshiramiz
    if code in MOVIE_DATABASE:
        movie_link = MOVIE_DATABASE[code]
        
        # Kinoni yuborish (MarkDown ishlatilgani uchun Link ni to'g'ri formatda berish muhim)
        await message.reply(
            f"🎥 **Mana siz so'ragan kino!**\n\n**Kod:** `{code}`\n\n[Kinoni Ko'rish]({movie_link})",
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        # Kod topilmagan bo'lsa
        await message.reply("⚠️ **Xatolik!** Kiritingiz kod bazadan topilmadi.\n\nIltimos, kodni tekshirib qayta kiriting.")


# 7. BOTNI ISHGA TUSHIRISH
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot o'chirildi")