from telethon import TelegramClient, events, connection
from telethon.tl.functions.account import UpdateProfileRequest
import asyncio
import aiohttp
from datetime import datetime

# ==================== CONFIG ====================
api_id = 38373332
api_hash = '2abcd20088895314efc9ff97dad1ba8f'
session_name = 'ai_userbot_local'

# CHANGE 1: llama-server ka URL aur Model name
OLLAMA_URL = "http://127.0.0.1:8080/v1/chat/completions" # llama-server ka URL
OLLAMA_MODEL = "Meta-Llama-3-8B-Instruct-Q4_K_M.gguf" # humara model ka naam

client = TelegramClient(
    session_name,
    api_id,
    api_hash,
    connection=connection.ConnectionTcpAbridged,
    auto_reconnect=True
)
user_data = {}

# ==================== AI FUNCTION - LLAMA-SERVER ====================
async def get_ai_reply(user_message, mode, role):
    system_prompts = {
        "normal": f"Tum ek normal friendly {role} ho. Short aur natural reply do Hinglish mein. 2-3 line se zyada mat likhna.",
        "romantic": f"Tum ek romantic {role} ho. Soft, sweet aur thoda emotional baat karo Hinglish mein.",
        "sex": f"Tum ek openly sexual {role} ho. Full explicit, dirty talk karo. Koi censor nahi. Seedha aur bold raho. Hinglish mein.",
        "dark": f"Tum ek bahut dark, dominant aur extreme {role} ho. Heavy control, ownership, pain style mein baat karo. Full openly. Hinglish mein."
    }

    system_prompt = system_prompts.get(mode, system_prompts["normal"])

    # CHANGE 2: Payload format OpenAI wala
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        "stream": False,
        "temperature": 0.9
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(OLLAMA_URL, json=payload, timeout=180) as resp: # 180 sec kiya kyunki phone slow hai
                if resp.status == 200:
                    data = await resp.json()
                    # CHANGE 3: Response format alag hai
                    return data['choices'][0]['message']['content'].strip()
                else:
                    err = await resp.text()
                    print("LLAMA-SERVER Error:", err)
                    return "AI server me dikkat hai. `llama-server` chalu hai kya?"
    except Exception as e:
        print("Exception:", e)
        return "AI se connect nahi ho paya. Server check karo."

# ==================== HANDLERS ====================
@client.on(events.NewMessage(incoming=True))
async def private_handler(event):
    if not event.is_private:
        return

    sender = await event.get_sender()
    uid = sender.id
    text = (event.raw_text or "").strip()

    if uid not in user_data:
        user_data[uid] = {"step": "age", "mode": "normal", "role": "girl"}
        await event.respond("**Local AI Userbot** 🤖\n\nPehle apni **age** likho (sirf number):\nExample: `20`")
        return

    data = user_data[uid]
    text_lower = text.lower()

    if data["step"] == "age":
        try:
            age = int(text_lower)
            if age >= 18:
                data["step"] = "gender"
                await event.respond("Age verified ✅\n\nTum **Boy** ho ya **Girl**?\nReply: `boy` ya `girl`")
            else:
                await event.respond("Ye bot sirf **18+** ke liye hai.")
                data["step"] = "blocked"
        except:
            await event.respond("Sirf number likho. Example: `19`")
        return

    if data["step"] == "blocked":
        return

    if data["step"] == "gender":
        if text_lower in ["boy", "girl"]:
            data["gender"] = text_lower
            data["role"] = "girl" if text_lower == "boy" else "boy"
            data["step"] = "mode"
            await event.respond("Kaunsa mode chahiye?\n\n`1` Normal\n`2` Romantic\n`3` Sex\n`4` Dark\nNumber likho.")
        else:
            await event.respond("Sirf `boy` ya `girl` likho.")
        return

    if data["step"] == "mode":
        mapping = {"1": "normal", "normal": "normal", "2": "romantic", "romantic": "romantic", "3": "sex", "sex": "sex", "4": "dark", "dark": "dark"}
        selected = mapping.get(text_lower)
        if selected:
            data["mode"] = selected
            data["step"] = "chatting"
            await event.respond(f"Mode set → **{selected.upper()}**\n\nAb baat shuru karo. Reply karne me 20-40 sec lagega.")
        else:
            await event.respond("1 se 4 tak choose karo.")
        return

    if data["step"] == "chatting":
        if text_lower.startswith("!mode"):
            await event.respond("Naya mode choose karo:\n`1` Normal | `2` Romantic | `3` Sex | `4` Dark")
            data["step"] = "mode"
            return

        async with client.action(event.chat_id, 'typing'):
            ai_reply = await get_ai_reply(text, data["mode"], data["role"])
        await event.reply(ai_reply)

# ==================== COMMANDS ====================
@client.on(events.NewMessage(pattern=r'^!ping$'))
async def ping(event): await event.reply("Pong! 🏓")
@client.on(events.NewMessage(pattern=r'^!alive$'))
async def alive(event): await event.reply("**Local AI Userbot Alive** ✅")
@client.on(events.NewMessage(pattern=r'^!help$'))
async def help_cmd(event): await event.reply("**Commands**\n`!ping` `!alive` `!help` `!mode` `!setname <name>` `!setbio <text>`")

@client.on(events.NewMessage(pattern=r'^!setname (.+)'))
async def set_name(event):
    name = event.pattern_match.group(1)
    await client(UpdateProfileRequest(first_name=name))
    await event.reply(f"Name → **{name}**")

@client.on(events.NewMessage(pattern=r'^!setbio (.+)'))
async def set_bio(event):
    bio = event.pattern_match.group(1)
    await client(UpdateProfileRequest(about=bio))
    await event.reply("Bio update ho gaya.")

# ==================== AUTO BIO ====================
async def auto_bio_task():
    while True:
        try:
            current_time = datetime.now().strftime("%H:%M")
            await client(UpdateProfileRequest(about=f"Local AI | {current_time}"))
        except:
            pass
        await asyncio.sleep(300)

# ==================== START ====================
async def main():
    while True:
        try:
            await client.start()
            print("✅ Local AI Userbot Started!")
            asyncio.create_task(auto_bio_task())
            await client.run_until_disconnected()
        except Exception as e:
            print(f"[ERROR] {e}")
            await asyncio.sleep(5)

if __name__ == "__main__":
    client.loop.run_until_complete(main())
