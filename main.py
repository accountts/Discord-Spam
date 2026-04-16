import asyncio
import discord
from discord.ext import tasks
import json
import datetime
import os
from colorama import Fore, init, Style
from flask import Flask
from threading import Thread

init(autoreset=True)

# ========== KEEP ALIVE FOR REPLIT 24/7 ==========
app = Flask('')

@app.route('/')
def home():
    return "🤖 Discord Bot is running 24/7"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()
# =================================================

# قراءة الإعدادات
with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)

with open("message.txt", "r", encoding="utf-8") as f:
    MESSAGE = f.read()

class EvilClient(discord.Client):
    def __init__(self, token, account_name):
        super().__init__()
        self.token = token
        self.account_name = account_name
        self.message_count = 0
        self.fail_count = 0

    async def on_ready(self):
        print(Fore.GREEN + Style.BRIGHT + f"\n[+] {self.user} (ID: {self.user.id}) is ONLINE")
        print(Fore.CYAN + f"    Account Name: {self.account_name}")
        print(Fore.CYAN + f"    Total Servers: {len(self.guilds)}")
        
        if self.guilds:
            print(Fore.YELLOW + "\n    📡 Servers this account is in:")
            for guild in self.guilds:
                print(Fore.YELLOW + f"       - {guild.name} (ID: {guild.id})")
        
        print(Fore.MAGENTA + f"\n    ⚙️ Spam Config:")
        print(Fore.MAGENTA + f"       Interval: {config['send_interval_minutes']} minutes")
        print(Fore.MAGENTA + f"       Target Guilds: {config['target_guild_ids']}")
        print(Fore.MAGENTA + f"       Target Channels: {config['channel_ids']}")
        
        self.spam_task.start()
        print(Fore.GREEN + f"\n🚀 Spam task started! Waiting {config['send_interval_minutes']} minutes for first send...\n")

    @tasks.loop(minutes=config.get("send_interval_minutes", 60))
    async def spam_task(self):
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(Fore.CYAN + f"\n{'='*60}")
        print(Fore.CYAN + f"[{now}] Spam cycle started for {self.user}")
        print(Fore.CYAN + f"{'='*60}")
        
        sent_any = False
        
        for guild_id in config["target_guild_ids"]:
            try:
                guild_id_int = int(guild_id)
            except ValueError:
                print(Fore.RED + f"❌ Invalid guild ID: {guild_id}")
                continue
                
            guild = self.get_guild(guild_id_int)
            if not guild:
                print(Fore.RED + f"❌ Guild {guild_id} NOT FOUND in {self.user}'s servers!")
                print(Fore.YELLOW + f"   الحساب {self.user} مش موجود في السيرفر ID: {guild_id}")
                continue
            
            print(Fore.GREEN + f"✅ Found guild: {guild.name} (ID: {guild_id})")
            
            for channel_id in config["channel_ids"]:
                try:
                    channel_id_int = int(channel_id)
                except ValueError:
                    print(Fore.RED + f"   ❌ Invalid channel ID: {channel_id}")
                    continue
                    
                channel = guild.get_channel(channel_id_int)
                if not channel:
                    print(Fore.RED + f"   ❌ Channel {channel_id} NOT FOUND in {guild.name}")
                    continue
                
                print(Fore.YELLOW + f"   📢 Attempting to send to: #{channel.name} (Type: {channel.type})")
                
                permissions = channel.permissions_for(guild.me)
                if not permissions.send_messages:
                    print(Fore.RED + f"   ⛔ NO PERMISSION to send in #{channel.name}")
                    self.fail_count += 1
                    continue
                
                try:
                    await channel.send(MESSAGE)
                    self.message_count += 1
                    sent_any = True
                    print(Fore.GREEN + f"   ✅ MESSAGE SENT to #{channel.name} (Total sent: {self.message_count})")
                    print(Fore.WHITE + f"      Message: {MESSAGE[:50]}...")
                except discord.Forbidden:
                    print(Fore.RED + f"   ❌ Forbidden - Cannot send to #{channel.name}")
                    self.fail_count += 1
                except discord.HTTPException as e:
                    print(Fore.RED + f"   ❌ HTTP Error: {e.status}")
                    self.fail_count += 1
                except Exception as e:
                    print(Fore.RED + f"   ❌ Unknown error: {type(e).__name__}: {e}")
                    self.fail_count += 1
        
        if not sent_any:
            print(Fore.RED + f"\n⚠️ WARNING: {self.user} couldn't send to any target!")
            print(Fore.YELLOW + "   تأكد من:")
            print(Fore.YELLOW + "   1. الحساب موجود في السيرفرات اللي حاطط guild_ids بتاعها")
            print(Fore.YELLOW + "   2. الـ channel_ids صحيحة")
            print(Fore.YELLOW + "   3. الحساب عنده صلاحية send_messages في الرومات")
        
        print(Fore.CYAN + f"\n📊 Stats for {self.user}: {self.message_count} sent, {self.fail_count} failed\n")

    async def login_account(self):
        try:
            await self.start(self.token)
        except Exception as e:
            print(Fore.RED + f"[FATAL] {self.account_name}: {e}")

async def main():
    if not os.path.exists("tokens.txt"):
        print(Fore.RED + "[!] tokens.txt not found!")
        print(Fore.YELLOW + "    قم بإنشاء ملف tokens.txt وضع فيه التوكنات")
        return
        
    with open("tokens.txt", "r", encoding="utf-8") as f:
        tokens = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    
    if not tokens:
        print(Fore.RED + "[!] No tokens found in tokens.txt")
        print(Fore.YELLOW + "    ضع التوكنات في ملف tokens.txt (كل توكن في سطر)")
        return
    
    print(Fore.CYAN + Style.BRIGHT + f"\n{'*'*60}")
    print(Fore.CYAN + f"    Loading {len(tokens)} token(s)...")
    print(Fore.CYAN + f"{'*'*60}\n")
    
    clients = []
    for i, token in enumerate(tokens, 1):
        client = EvilClient(token, f"Account_{i}")
        clients.append(client)
        asyncio.create_task(client.login_account())
        await asyncio.sleep(3)
    
    print(Fore.GREEN + Style.BRIGHT + f"\n✅ All {len(tokens)} account(s) are connecting...\n")
    
    try:
        await asyncio.Event().wait()
    except KeyboardInterrupt:
        print(Fore.YELLOW + Style.BRIGHT + f"\n\n{'!'*60}")
        print(Fore.YELLOW + "    Stopping all clients...")
        print(Fore.YELLOW + f"{'!'*60}\n")
        for client in clients:
            if client.user:
                print(Fore.CYAN + f"📊 Final stats for {client.user}: {client.message_count} messages sent")
            await client.close()

if __name__ == "__main__":
    # بدأ الـ keep alive عشان Replit ما ينام
    keep_alive()
    # بدأ البوت
    asyncio.run(main())