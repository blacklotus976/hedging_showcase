import discord
import asyncio
import requests

""" THIS HERE SHOULD BE USED TO INTERACT WITH THE PROGRAMM REMOTELY. IT IS NOT FUNCTIONAL YET, BUT ITS' STRUCTURE SUPPORTS:"""
""" ->/total -> SHOWS TOTAL PROFIT (NET TILL NOW)"""
""" ->/trades -> SHOWS TOTAL TRADES TILL NOW"""
""" ->/exit -> ENDS THE TASK AFTER CURRENT POSITION"""
""" ->/forceexit -> FORCE STOPS THE PROGRAMM """
""" ->/coins -> SHOWS COINS THAT ARE CURRENTLY UNDER CONSIDERATION """
""" ->/coinAdd -> ADD A COIN TO CONSIDERATE"""
""" ->/coinRemove -> REMOVES A COIN FROM CONSIDERATION LIST """



class MeiMeiReportsLive(discord.Client):
    def __init__(self, token, guild_id, channel_id):
        intents = discord.Intents.default()
        super().__init__(intents=intents)

        self.token = token
        self.guild_id = guild_id
        self.channel_id = channel_id
        self.guild = None
        self.channel = None

    async def on_ready(self):
        print(f'Logged in as {self.user}')
        self.guild = self.get_guild(self.guild_id)
        if not self.guild:
            print(f'Guild with ID {self.guild_id} not found.')
            return

        self.channel = self.guild.get_channel(self.channel_id)
        if not self.channel:
            print(f'Channel with ID {self.channel_id} not found in guild {self.guild_id}.')
        else:
            print(f'Channel found: {self.channel.name}')

    async def send_message(self, message):
        if not self.is_ready():
            await self.start(self.token)

        if not self.channel:
            await self.wait_until_ready()
            self.guild = self.get_guild(self.guild_id)
            self.channel = self.guild.get_channel(self.channel_id)

        if self.channel:
            await self.channel.send(message)
            print(f'Message sent to channel {self.channel.name}: {message}')
        else:
            print('Channel not found, message not sent.')

    def run_bot(self):
        loop = asyncio.get_event_loop()
        loop.run_until_complete(self.start(self.token))
    # def __init__(self, token, guild_id, channel_id):
    #     intents = discord.Intents.default()
    #     super().__init__(intents=intents)
    #     self.guild = None
    #     self.channel = None
    #     self.token = token
    #     self.guild_id = guild_id
    #     self.channel_id = channel_id
    #     self.guild = self.get_guild(self.guild_id)
    #     if self.guild:
    #         self.channel = self.guild.get_channel(self.channel_id)
    #         if not self.channel: print("channel doesn't exist")
    #     else: print("server not found")
    #
    # def send_message(self, message):
    #     # Ensure the bot is ready before sending the message
    #     if not self.is_ready():
    #         self.run(self.token)
    #
    #     # Fetch the channel
    #     if not self.channel:
    #         self.channel = self.get_channel(self.channel_id)
    #         if not self.channel:
    #             print(f'Channel with ID {self.channel_id} not found.')
    #             return
    #
    #     # Send the message
    #     self.channel.send(message)
    #     print(f'Message sent to channel {self.channel.name}: {message}')
    #
    # def run(self, token):
    #     super().run(token)



"""BASIC LOGGER TO SHOW THE RUNS LOGS ON DISCORD"""
class MeiMei_Informs:
    def __init__(self, webhook_url):
        self.webhook_url = webhook_url

    def send_message(self, message):
        data = {
            "content": message
        }
        response = requests.post(self.webhook_url, json=data)

        if response.status_code != 204:
            print(f"Failed to send message. Status code: {response.status_code}, Response: {response.text}")

