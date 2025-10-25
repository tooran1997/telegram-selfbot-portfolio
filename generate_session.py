import asyncio, os
from pyrogram import Client
from dotenv import load_dotenv

load_dotenv()  # .env را می‌خواند
API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")

async def main():
    async with Client("gen", api_id=API_ID, api_hash=API_HASH) as app:
        s = await app.export_session_string()
        print("\n===== COPY THIS SESSION STRING =====\n")
        print(s)
        print("\n====================================\n")

if __name__ == "__main__":
    asyncio.run(main())
