import re
import requests
import telebot
from telebot import types

from config import (
    BOT_TOKEN,
    CHANNEL_URL,
    CHANNEL_USERNAME,
    EDGEONE_API_URL,
    EDGEONE_BASE_DOMAIN,
    EDGEONE_PROJECT_PREFIX,
    EDGEONE_SECRET_ID,
    EDGEONE_SECRET_KEY,
)

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# ইউজার স্টেট: {"step": "WAITING_HTML" | "WAITING_LINK", "html_content": str, "filename": str}
user_states = {}


def is_user_joined(user_id: int) -> bool:
    """ইউজার @TC_COMMIUNITY চ্যানেলে জয়েন করেছে কি না তা যাচাই করে"""
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ["creator", "administrator", "member"]
    except Exception as e:
        print(f"[Channel Check Error] {e}")
        return False


def send_join_prompt(chat_id: int):
    """চ্যানেল জয়েন করার প্রম্পট ও ভেরিফাই বাটন পাঠায়"""
    markup = types.InlineKeyboardMarkup(row_width=1)
    join_btn = types.InlineKeyboardButton("📢 Join @TC_COMMIUNITY", url=CHANNEL_URL)
    verify_btn = types.InlineKeyboardButton("✅ Joined / Verify", callback_data="verify_join")
    markup.add(join_btn, verify_btn)

    bot.send_message(
        chat_id,
        "🔒 <b>বটটি চালু করতে আগে আমাদের টেলিগ্রাম চ্যানেলে জয়েন করুন।</b>\n\n"
        f"১. চ্যানেল: {CHANNEL_USERNAME}\n"
        "২. জয়েন করার পর নিচের <b>Joined / Verify</b> বাটনে চাপ দিন।",
        reply_markup=markup,
    )


def sanitize_slug(raw_input: str) -> str:
    """ইউজার যে নাম বা লিংক দেবে তা থেকে বৈধ স্লাগ তৈরি করে"""
    text = raw_input.strip().lower()
    text = re.sub(r"^https?://", "", text)
    text = re.sub(r"[^a-z0-9-]", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return text[:45]


def host_html_on_edgeone(html_content: str, slug: str, filename: str) -> str:
    """
    HTML কনটেন্ট ও লিংক/স্লাগ EdgeOne-এ পাঠিয়ে লাইভ লিংক ফেরত আনে।
    আপনার EdgeOne API/ওয়েবহুক এন্ডপয়েন্ট অনুযায়ী payload প্রয়োজনে বদলাতে পারবেন।
    """
    headers = {
        "Authorization": f"Bearer {EDGEONE_SECRET_KEY}",
        "X-Secret-Id": EDGEONE_SECRET_ID,
        "Content-Type": "application/json",
    }
    payload = {
        "project": f"{EDGEONE_PROJECT_PREFIX}-{slug}" if EDGEONE_PROJECT_PREFIX else slug,
        "slug": slug,
        "filename": filename,
        "html": html_content,
    }

    response = requests.post(EDGEONE_API_URL, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()

    live_url = (
        data.get("url")
        or data.get("deployUrl")
        or data.get("link")
        or data.get("data", {}).get("url")
    )
    if not live_url:
        live_url = f"https://{slug}.{EDGEONE_BASE_DOMAIN}"
    return live_url


@bot.message_handler(commands=["start"])
def handle_start(message: types.Message):
    user_id = message.from_user.id
    if not is_user_joined(user_id):
        send_join_prompt(message.chat.id)
        return

    user_states[user_id] = {"step": "WAITING_HTML"}
    bot.send_message(
        message.chat.id,
        "✅ <b>ভেরিফিকেশন সফল! বট চালু হয়েছে।</b>\n\n"
        "এখন আপনার <b>.html</b> ফাইলটি পাঠান। ফাইল পাওয়ার পর আমি আপনার কাছ থেকে লিংকের নাম চাইবো এবং <b>EdgeOne</b>-এ হোস্ট করে লিংক দিয়ে দেবো।",
    )


@bot.callback_query_handler(func=lambda call: call.data == "verify_join")
def handle_verify(call: types.CallbackQuery):
    user_id = call.from_user.id
    if is_user_joined(user_id):
        user_states[user_id] = {"step": "WAITING_HTML"}
        bot.answer_callback_query(call.id, "ভেরিফিকেশন সম্পন্ন হয়েছে!")
        bot.edit_message_text(
            "✅ <b>চ্যানেল ভেরিফিকেশন সফল! বট চালু হয়েছে।</b>\n\n"
            "এখন আপনার <b>.html</b> ফাইলটি সেন্ড করুন।",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
        )
    else:
        bot.answer_callback_query(
            call.id,
            "❌ এখনো জয়েন দেখাচ্ছে না! আগে চ্যানেলে জয়েন করুন।",
            show_alert=True,
        )


@bot.message_handler(content_types=["document"])
def handle_document(message: types.Message):
    user_id = message.from_user.id
    if not is_user_joined(user_id):
        send_join_prompt(message.chat.id)
        return

    doc = message.document
    filename = doc.file_name or "index.html"

    if not filename.lower().endswith((".html", ".htm")):
        bot.reply_to(message, "⚠️ অনুগ্রহ করে একটি <b>.html</b> ফাইল পাঠান।")
        return

    try:
        file_info = bot.get_file(doc.file_id)
        raw_bytes = bot.download_file(file_info.file_path)
        html_content = raw_bytes.decode("utf-8", errors="replace")

        user_states[user_id] = {
            "step": "WAITING_LINK",
            "html_content": html_content,
            "filename": filename,
        }

        bot.reply_to(
            message,
            f"📄 <b>{filename}</b> রিসিভ হয়েছে!\n\n"
            "🔗 এখন আপনার কাঙ্ক্ষিত <b>লিংকের নাম / স্লাগ</b> লিখুন (যেমন: <code>my-page</code>)।",
        )
    except Exception as e:
        bot.reply_to(message, f"❌ ফাইল পড়তে সমস্যা হয়েছে: <code>{e}</code>")


@bot.message_handler(func=lambda message: True, content_types=["text"])
def handle_text(message: types.Message):
    user_id = message.from_user.id
    if not is_user_joined(user_id):
        send_join_prompt(message.chat.id)
        return

    state = user_states.get(user_id)
    if not state or state.get("step") != "WAITING_LINK":
        bot.send_message(
            message.chat.id,
            "ℹ️ শুরু করতে <b>.html</b> ফাইল পাঠান অথবা <code>/start</code> চাপুন।",
        )
        return

    slug = sanitize_slug(message.text)
    if len(slug) < 2:
        bot.reply_to(
            message,
            "⚠️ লিংকের নাম অন্তত ২ অক্ষরের হতে হবে (শুধু ইংরেজি ছোট হাতের অক্ষর, সংখ্যা ও `-` ব্যবহার করুন)। আবার লিখুন:",
        )
        return

    waiting_msg = bot.reply_to(
        message,
        f"⏳ <b>EdgeOne</b>-এ <code>{slug}</code> নামে হোস্ট করা হচ্ছে...",
    )

    try:
        live_link = host_html_on_edgeone(
            html_content=state["html_content"],
            slug=slug,
            filename=state["filename"],
        )
        user_states[user_id] = {"step": "WAITING_HTML"}

        bot.edit_message_text(
            "🚀 <b>HTML সফলভাবে হোস্ট করা হয়েছে!</b>\n\n"
            f"📄 ফাইল: <code>{state['filename']}</code>\n"
            f"🌐 লিংক: {live_link}\n\n"
            "নতুন আরেকটি HTML হোস্ট করতে চাইলে ফাইলটি পাঠান।",
            chat_id=waiting_msg.chat.id,
            message_id=waiting_msg.message_id,
        )
    except requests.exceptions.RequestException as e:
        bot.edit_message_text(
            f"❌ <b>EdgeOne হোস্টিংয়ে সমস্যা হয়েছে:</b>\n<code>{e}</code>\n\n"
            "লিংকের নাম ঠিক করে আবার লিখুন অথবা নতুন HTML ফাইল পাঠান।",
            chat_id=waiting_msg.chat.id,
            message_id=waiting_msg.message_id,
        )


if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling(skip_pending=True)
