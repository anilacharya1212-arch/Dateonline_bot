import os
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

bot = telebot.TeleBot(os.environ["BOT_TOKEN"])

users = {}      # id: {"gender":..., "looking":..., "partner":..., "banned":False}
waiting = []

def menu(chat_id, text="Ke garne?"):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔍 Manche khoja", callback_data="search"))
    kb.add(InlineKeyboardButton("⭐ Premium", callback_data="premium"))
    bot.send_message(chat_id, text, reply_markup=kb)

@bot.message_handler(commands=["start"])
def start(m):
    users.setdefault(m.chat.id, {"gender": None, "looking": None, "partner": None, "banned": False})
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Ma 18+ ho", callback_data="age_ok"))
    bot.send_message(m.chat.id, "Welcome to DateOnline!\nYo bot 18+ ko lagi matra ho.", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: True)
def buttons(c):
    uid = c.message.chat.id
    users.setdefault(uid, {"gender": None, "looking": None, "partner": None, "banned": False})
    bot.answer_callback_query(c.id)

    if c.data == "age_ok":
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("Kta", callback_data="gender_male"),
               InlineKeyboardButton("Kti", callback_data="gender_female"))
        bot.send_message(uid, "Timi kta ho ki kti ho?", reply_markup=kb)

    elif c.data.startswith("gender_"):
        users[uid]["gender"] = c.data.split("_")[1]
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("Kta sanga", callback_data="looking_male"),
               InlineKeyboardButton("Kti sanga", callback_data="looking_female"),
               InlineKeyboardButton("Jo bhaye pani", callback_data="looking_any"))
        bot.send_message(uid, "Kasanga kura garne?", reply_markup=kb)

    elif c.data.startswith("looking_"):
        users[uid]["looking"] = c.data.split("_")[1]
        menu(uid, "Profile ready bhayo!")

    elif c.data == "premium":
        bot.send_message(uid, "Premium chadai aaudai cha. Filter ra unlimited Next premium ma huncha.")

    elif c.data == "search":
        search(uid)

def match_ok(a, b):
    ua, ub = users[a], users[b]
    return (ua["looking"] in ("any", ub["gender"])) and (ub["looking"] in ("any", ua["gender"]))

def search(uid):
    if users[uid]["banned"]:
        bot.send_message(uid, "Timlai ban gareko cha.")
        return
    if not users[uid]["gender"]:
        bot.send_message(uid, "Pahila /start gara.")
        return
    for other in list(waiting):
        if other != uid and match_ok(uid, other):
            waiting.remove(other)
            users[uid]["partner"] = other
            users[other]["partner"] = uid
            text = "Manche bhettiyo! Kura gara.\n/next = arko manche\n/stop = banda gara\n/report = report gara"
            bot.send_message(uid, text)
            bot.send_message(other, text)
            return
    if uid not in waiting:
        waiting.append(uid)
    bot.send_message(uid, "Manche khojdai chu... parkha hai.")

def disconnect(uid, notify=True):
    partner = users.get(uid, {}).get("partner")
    if uid in waiting:
        waiting.remove(uid)
    if partner:
        users[uid]["partner"] = None
        users[partner]["partner"] = None
        if notify:
            bot.send_message(partner, "Arko manche le chat chhodyo.")
    return partner

@bot.message_handler(commands=["stop"])
def stop(m):
    disconnect(m.chat.id)
    menu(m.chat.id, "Chat banda bhayo.")

@bot.message_handler(commands=["next"])
def next_chat(m):
    disconnect(m.chat.id)
    search(m.chat.id)

@bot.message_handler(commands=["report"])
def report(m):
    partner = disconnect(m.chat.id)
    if partner:
        users[partner]["banned"] = True
        bot.send_message(partner, "Report ko karan timlai ban gareko cha.")
    menu(m.chat.id, "Report bhayo. Dhanyabad.")

@bot.message_handler(func=lambda m: True, content_types=["text"])
def relay(m):
    partner = users.get(m.chat.id, {}).get("partner")
    if partner:
        bot.send_message(partner, m.text)
    else:
        menu(m.chat.id, "Pahila manche khoja.")

@bot.message_handler(content_types=["photo", "video", "voice", "document", "sticker"])
def no_media(m):
    bot.send_message(m.chat.id, "Ahile text matra pathauna milcha.")

print("Bot chalyo...")
bot.infinity_polling()
