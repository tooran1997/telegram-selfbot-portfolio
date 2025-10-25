# selfbot.py — Persian smart assistant (Pyrogram v2)
# Features: persistent ON/OFF + auto-reply text, .setreply, .pfp, .bio, .name, .whoami
import os, json
from pyrogram import Client, filters
from dotenv import load_dotenv

# ---------- Load env ----------
load_dotenv()
API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
DEFAULT_REPLY = os.getenv(
    "AUTO_REPLY_TEXT",
    "سلام من دستیار هوشمند پریسا هستم؛ در حال حاضر پاسخگو نیست، به زودی بهتون پیام میده."
)

# ---------- Persistent state (enabled + auto_reply) ----------
STATE_FILE = "state.json"

def load_state():
    state = {"enabled": True, "auto_reply": DEFAULT_REPLY}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                # merge cautiously
                for k in state:
                    if k in data:
                        state[k] = data[k]
        except Exception:
            pass
    return state

def save_state(state: dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

state = load_state()

# ---------- Client (must be defined BEFORE any @app.on_message) ----------
app = Client("selfbot", api_id=API_ID, api_hash=API_HASH)

# ==================== Commands (from YOUR account) ====================

@app.on_message(filters.me & filters.command("on", prefixes="."))
async def cmd_on(_, m):
    state["enabled"] = True
    save_state(state)
    await m.reply_text("✅ پاسخ‌ خودکار *روشن* شد و ذخیره شد.")

@app.on_message(filters.me & filters.command("off", prefixes="."))
async def cmd_off(_, m):
    state["enabled"] = False
    save_state(state)
    await m.reply_text("🛑 پاسخ‌ خودکار *خاموش* شد و ذخیره شد (برنامه باز می‌ماند).")

@app.on_message(filters.me & filters.command("status", prefixes="."))
async def cmd_status(_, m):
    await m.reply_text(
        f"ℹ️ وضعیت: {'ON ✅' if state['enabled'] else 'OFF ⛔'}\n"
        f"📝 متن پاسخ:\n{state['auto_reply']}"
    )

@app.on_message(filters.me & filters.command("setreply", prefixes="."))
async def cmd_setreply(_, m):
    """Reply to a text and send .setreply"""
    msg = m.reply_to_message
    text = (msg.text or msg.caption) if msg else None
    if not text:
        return await m.reply_text("روی یک پیام *متنی* ریپلای کن و بعد `.setreply` بزن.")
    state["auto_reply"] = text.strip()
    save_state(state)
    await m.reply_text("✍️ متن پاسخ‌ خودکار ذخیره شد:\n\n" + state["auto_reply"])

@app.on_message(filters.me & filters.command("getreply", prefixes="."))
async def cmd_getreply(_, m):
    await m.reply_text("📝 متن پاسخ فعلی:\n" + state["auto_reply"])

# ---- .pfp : reply to a photo to set profile picture ----
@app.on_message(filters.me & filters.command("pfp", prefixes="."))
async def cmd_pfp(c, m):
    target = m.reply_to_message
    if not target or not (target.photo or (target.document and str(target.document.mime_type or "").startswith("image/"))):
        return await m.reply_text("روی یک **عکس** ریپلای کن و بعد `.pfp` بزن.")
    file_path = await target.download()
    try:
        await c.set_profile_photo(photo=file_path)
        await m.reply_text("✅ عکس پروفایل تغییر کرد.")
    except Exception as e:
        await m.reply_text(f"⚠️ خطا در تغییر پروفایل: {e}")
    finally:
        try:
            os.remove(file_path)
        except Exception:
            pass

# ---- .bio : change bio with text or by replying to a text ----
@app.on_message(filters.me & filters.command("bio", prefixes="."))
async def cmd_bio(c, m):
    parts = m.text.split(maxsplit=1)
    new_bio = parts[1].strip() if len(parts) > 1 else None
    if not new_bio and m.reply_to_message:
        new_bio = (m.reply_to_message.text or m.reply_to_message.caption or "").strip()
    if not new_bio:
        return await m.reply_text("متن بیو را بده: `.bio متن شما` یا روی پیام متنی ریپلای کن و `.bio` بزن.")
    try:
        await c.update_profile(bio=new_bio)
        await m.reply_text("✅ بیو بروز شد:\n" + new_bio)
    except Exception as e:
        await m.reply_text(f"⚠️ خطا در تغییر بیو: {e}")

# ---- .name : "نام | نام‌خانوادگی"  یا فقط نام ----
@app.on_message(filters.me & filters.command("name", prefixes="."))
async def cmd_name(c, m):
    arg = m.text.split(maxsplit=1)
    text = arg[1].strip() if len(arg) > 1 else None
    if not text and m.reply_to_message:
        text = (m.reply_to_message.text or m.reply_to_message.caption or "").strip()
    if not text:
        return await m.reply_text(
            "قالب درست:\n"
            "`.name نام | نام‌خانوادگی`\n"
            "اگر `|` نگذاری فقط نام عوض می‌شود."
        )
    if "|" in text:
        first, last = [t.strip() for t in text.split("|", 1)]
    else:
        first, last = text.strip(), None
    try:
        await c.update_profile(first_name=first or None, last_name=last or None)
        shown = first if last is None else f"{first} {last}"
        await m.reply_text(f"✅ نام نمایشی به «{shown}» تغییر کرد.")
    except Exception as e:
        await m.reply_text(f"⚠️ خطا در تغییر نام: {e}")

# ---- .whoami : show profile summary ----
@app.on_message(filters.me & filters.command("whoami", prefixes="."))
async def cmd_whoami(c, m):
    me = await c.get_me()
    try:
        mychat = await c.get_chat("me")
        bio = mychat.bio or "—"
    except Exception:
        bio = "—"
    full = f"{me.first_name or ''} {me.last_name or ''}".strip() or "—"
    username = ("@" + me.username) if me.username else "—"
    await m.reply_text(
        "👤 پروفایل فعلی:\n"
        f"• نام: {full}\n"
        f"• یوزرنیم: {username}\n"
        f"• Bio: {bio}"
    )

# ==================== Auto-reply to others ====================
@app.on_message(filters.private & ~filters.me)
async def auto_reply(_, m):
    if not state["enabled"]:
        return
    await m.reply_text(state["auto_reply"])

if __name__ == "__main__":
    print(f"Starting self-bot… (status: {'ON' if state['enabled'] else 'OFF'})")
    app.run()
