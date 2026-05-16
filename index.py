import telebot
from telebot import types
import datetime
import csv
import io

BOT_TOKEN = "7735887865:AAEEyigEZqnPOv-j1_hkJh82CT74YAzorkA"
bot = telebot.TeleBot(BOT_TOKEN)

# Savollar bazasi
QUESTIONS = [
    {
        "question": "Python qaysi yilda yaratilgan?",
        "options": ["1989", "1991", "1995", "2000"],
        "correct_index": 1,
        "explanation": "Python tili ilk bor 1991-yilda Gvido van Rossum tomonidan taqdim etilgan."
    },
    {
        "question": "Qaysi ma'lumot turi o'zgarmas (immutable) hisoblanadi?",
        "options": ["List (ro'yxat)", "Dictionary (lug'at)", "Tuple (kortej)", "Set (to'plam)"],
        "correct_index": 2,
        "explanation": "Tuple elementlarini yaratilgandan keyin o'zgartirib bo'lmaydi."
    },
    {
        "question": "HTML nima?",
        "options": ["Dasturlash tili", "Ma'lumotlar bazasi", "Matn muharriri", "Gipermatnli belgilash tili"],
        "correct_index": 3,
        "explanation": "HTML - HyperText Markup Language bo'lib, veb-sahifalarni belgilash uchun ishlatiladi."
    }
]

# Foydalanuvchilarning joriy seanslari va umumiy natijalar bazasi
user_sessions = {}
all_results = []  # Barcha foydalanuvchilar natijalari saqlanadigan ro'yxat

@bot.message_handler(commands=['start', 'test'])
def start_test(message):
    chat_id = message.chat.id
    user = message.from_user
    
    # Yangi test seansini boshlangan vaqti bilan yozamiz
    user_sessions[chat_id] = {
        "user_id": user.id,
        "first_name": user.first_name,
        "username": f"@{user.username}" if user.username else "Mavjud emas",
        "current_question": 0,
        "score": 0,
        "start_time": datetime.datetime.now() # Test boshlangan vaqt
    }
    
    bot.send_message(chat_id, "👋 Testga xush kelibsiz! Hozir sizga savollar ketma-ket yuboriladi. Omad!")
    send_next_question(chat_id)

def send_next_question(chat_id):
    session = user_sessions.get(chat_id)
    if not session:
        return

    question_idx = session["current_question"]
    
    # Agar savollar tugagan bo'lsa, natijani ko'rsatamiz va jadvalga qo'shamiz
    if question_idx >= len(QUESTIONS):
        end_time = datetime.datetime.now()
        duration = end_time - session["start_time"]
        
        # Sarflangan vaqtni minut va sekundda formatlash
        minutes, seconds = divmod(duration.total_seconds(), 60)
        duration_str = f"{int(minutes)} m {int(seconds)} s"
        
        score = session["score"]
        total = len(QUESTIONS)
        percent = int(score / total * 100)
        
        # Natijani umumiy ro'yxatga saqlaymiz
        result_data = {
            "ID": session["user_id"],
            "Ism": session["first_name"],
            "Username": session["username"],
            "Boshlangan vaqt": session["start_time"].strftime("%Y-%m-%d %H:%M:%S"),
            "Tugagan vaqt": end_time.strftime("%Y-%m-%d %H:%M:%S"),
            "Sarflangan vaqt": duration_str,
            "To'g'ri javoblar": f"{score}|{total}",
            "Foiz": f"{percent}%"
        }
        all_results.append(result_data)
        
        # Foydalanuvchiga xabar yuborish
        msg_text = (
            f"🎉 **Test yakunlandi!**\n\n"
            f"📊 Sizning natijangiz: {score} / {total}\n"
            f"⏱ Sarflangan vaqt: {duration_str}\n"
            f"📈 Foizda: {percent}%\n\n"
            f"ℹ️ Barcha qatnashchilar natijalarini ko'rish uchun /results komandasini yuboring."
        )
        bot.send_message(chat_id, msg_text, parse_mode="Markdown")
        
        # Seansni o'chiramiz
        del user_sessions[chat_id]
        return

    q_data = QUESTIONS[question_idx]
    
    bot.send_poll(
        chat_id=chat_id,
        question=q_data["question"],
        options=q_data["options"],
        type="quiz",
        correct_option_id=q_data["correct_index"],
        explanation=q_data["explanation"],
        is_anonymous=False
    )
# Barcha natijalarni Excel/CSV fayl ko'rinishida yuklab olish komandasi
@bot.message_handler(commands=['clearresults'])
def clear_results_table(message):
    chat_id = message.chat.id

    if user_sessions[chat_id]['user_id']!='638218947':
        bot.send_message(chat_id, "❌ Sizda natijalarni ko'rish uchun ruxsatingiz yo'q.")
        return
    all_results = ''
    bot.send_message(chat_id, 'natijalar jadvali tozalandi.')


# Barcha natijalarni Excel/CSV fayl ko'rinishida yuklab olish komandasi
@bot.message_handler(commands=['results'])
def send_results_table(message):
    chat_id = message.chat.id

    if chat_id != 638218947:
        bot.send_message(chat_id, "❌ Sizda natijalarni ko'rish uchun ruxsatingiz yo'q.")
        return
    
    if not all_results:
        bot.send_message(chat_id, "❌ Hozircha hech kim testni yakunlamadi.")
        return
        
    bot.send_message(chat_id, "⏳ Natijalar saralanmoqda va Excel jadval tayyorlanmoqda...")
    
    try:
        # XAVFSIZ SARALASH MANTIQI:
        # Avval vaqt bo'yicha o'sish tartibida (kam vaqt sarflaganlar tepaga) saralaymiz
        sorted_by_time = sorted(all_results, key=lambda x: x.get("To'g'ri javoblar", 0), reverse=True)
        # Keyin esa ball bo'yicha kamayish tartibida (eng yuqori ballilar tepaga) qayta saralaymiz.
        # Python barqaror saralashga (stable sort) ega, shuning uchun ballar teng bo'lsa, vaqt tartibi saqlanib qoladi.
        sorted_results = sorted(sorted_by_time, key=lambda x: x.get("Sarflangan vaqt", 0), reverse=True)
        
        output = io.StringIO()
        output.write('\ufeff') # Excel uchun UTF-8-sig format
        
        fields = ["O'rin", "ID", "Ism", "Username", "Boshlangan vaqt", "Tugagan vaqt", "Sarflangan vaqt", "To'g'ri javoblar", "Foiz"]
        writer = csv.DictWriter(output, fieldnames=fields, delimiter=';')
        
        writer.writeheader()
        
        for index, row in enumerate(sorted_results, start=1):
            clean_row = {
                "O'rin": index,
                "ID": row["ID"],
                "Ism": row["Ism"],
                "Username": row["Username"],
                "Boshlangan vaqt": row["Boshlangan vaqt"],
                "Tugagan vaqt": row["Tugagan vaqt"],
                "Sarflangan vaqt": row["Sarflangan vaqt"],
                "To'g'ri javoblar": row["To'g'ri javoblar"],
                "Foiz": row["Foiz"]
            }
            writer.writerow(clean_row)
            
        output.seek(0)
        file_bytes = io.BytesIO(output.read().encode('utf-8'))
        file_bytes.name = f"Saralangan_Natijalar_{datetime.datetime.now().strftime('%d_%m_%Y')}.csv"
        
        bot.send_document(
            chat_id=chat_id, 
            document=file_bytes, 
            caption="🏆 Test natijalari Leaderboard (Ball bo'yicha kamayish, vaqt bo'yicha o'sish tartibida saralandi)."
        )
    except Exception as e:
        bot.send_message(chat_id, f"❌ Jadvalni shakllantirishda xatolik yuz berdi: {e}")

@bot.poll_answer_handler()
def handle_poll_answer(pollAnswer):
    chat_id = pollAnswer.user.id
    session = user_sessions.get(chat_id)
    
    if session:
        question_idx = session["current_question"]
        q_data = QUESTIONS[question_idx]
        
        user_answer_id = pollAnswer.option_ids[0]
        if user_answer_id == q_data["correct_index"]:
            session["score"] += 1
            
        session["current_question"] += 1
        
        import time
        time.sleep(1.5)
        send_next_question(chat_id)

if __name__ == "__main__":
    print("Test bot ishga tushdi...")
    bot.infinity_polling(timeout=60, long_polling_timeout=60)