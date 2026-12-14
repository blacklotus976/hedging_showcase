from Futures_Statistics.secrets_config import SECRETS
import discord
from discord.ext import commands
import pandas as pd
import numpy as np
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
from discord import app_commands
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc

"""ΝΟΤES FOR NEXT DEV:
1) Add option to add data in db
2) Add option to run from online data
--> INTERACTION HAS TIME LIMIT AND ONLINE DATA IS TOO SLOW. IT TIMES OUT
--> ALL MESSAGES EXCEPT FROM FIRST SHOULD BE INTERACTION FOLLOWUPS
3) Add option to select more algorithms -- KEINE PRIORITAET
JUST MAKE THE BOT SAY WAIT IM COLLECTING DATA, ACTUALLY DO IT AND THEN GO ON. 
FINAL NOTE: # await interaction.response.defer() SHOULD DO THE WORK BUT IT DIDN'T. IT JUST SAID (IN DISCORD): AILOUROS IS THINKING FOREVER..."""

class BacktestBot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.tree = bot.tree  # Use the existing command tree
        self.ANH = ANH_backTest(fees=0.01)
        self.util = utilities(ccxt.binance())

    @commands.Cog.listener()
    async def on_ready(self):
        print(f'Logged in as {self.bot.user}')
        await self.tree.sync()

    @app_commands.command(name="info", description="Display bot information and usage")
    async def info(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            "Hello! I am a bot that can run a backtesting algorithm. "
            "[NOTE] Currently I support only 'enh_static_5' simulations, nothing more nothing less."
            "To use me, type `/test` followed by the parameters in the format: "
            "`/test source=\"db\" coin=\"BTC/USDT\" start=\"YYYY-MM-DD\" end=\"YYYY-MM-DD\" targets=[...] takeouts=[...] termination_dividor=x leverage=x`. "
            "Please note the following:\n"
            "- If you wish that I find the data in the DB storage, set the source to 'db' and use '2024-01-01 00:00:00' format for dates.\n"
            "- If you wish that I find it online (for not recorded data), set the source to 'online' and use '2024-10-31T00:00:00Z' format for dates.\n"
            "[NOTE] An interaction with me can last only up to 15min. If you select online as source then don't test giant periods. I will never respond cause of the traffic to collect the data and my timeout..."
            "[NOTE] Currently only db is supported as source. Online is not supported due to the delay in data collection."
            "[NOTE] Future updates: 1) add option to add data in db, 2) add option to run from online data, 3) add option to select more algorithms, 4) make the ui more flexible, 5) hope i wont fall of a cliff... "
            "Happy Testing! <3"
        )

    @app_commands.command(name="double", description="Double a number")
    async def double(self, interaction: discord.Interaction, number: int):
        result = number * 2
        await interaction.response.send_message(f"The double of {number} is {result}")

    async def mediator(self, interaction, source, coin, start, end, targets, takeouts, leverage=1, termination_dividor=2):

        if source == "db":
            await interaction.followup.send("Trying to access database...")
            try:
                df = mdfc.get_ohlcv_data(coin, start, end)
            except Exception as e:
                return {"error": f"Database error: Unable to retrieve data for [{coin}, {start}, {end}]: {str(e)}"}
        elif source == "online":
            # await interaction.followup.send(f"Currently not supported, delay is too mych, please  limit yourself to db records...")
            # return
            await interaction.followup.send(f"Data gathering please wait... come back later... when I hit you with another message...Gonna use {start} and {end}")
            df, listed_df = self.util.fetch_ohlcv(symbol=coin, start_date=start, end_date=end, timeframe='1m')
            await interaction.followup.send(f"Data gathered. {len(df)} rows fetched.")
        else:
            await interaction.followup.send("Invalid source. Please use 'db' or 'online'.")
            return

        df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        print("Starting simulation")
        # Check for threads Kris!!!!
        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = self.ANH.ENH_static_5(
            df=df.copy(),
            targets=targets,
            takeouts=takeouts,
            leverage=leverage,
            termination_dividor=termination_dividor,
            print_statements=False
        )
        print(f"Results: {gross}, {net}, {cases_counter}, {avg_profit_per_trade}, {avg_trade_duration}, {win_rate}, {statistics}")
        return {
            'targets': targets,
            'takeouts': takeouts,
            'gross': gross,
            'net': net,
            'cases_counter': cases_counter,
            'avg_profit_per_trade': avg_profit_per_trade,
            'avg_trade_duration': avg_trade_duration,
            'win_rate': win_rate,
            'statistics': statistics
        }

    @app_commands.command(name="test", description="Run a backtest")
    async def test(self, interaction: discord.Interaction, source: str, coin: str, start: str, end: str, targets: str='[0.5,1,1.5,2,2.5]', takeouts: str='[20,20,20,20,20]', termination_dividor: int=4, leverage: int = 1):
        # await interaction.response.defer()
        print(f"Received command: {source}, {coin}, {start}, {end}, {targets}, {takeouts}, {termination_dividor}, {leverage}")
        await interaction.response.send_message("Processing command...")
        await interaction.followup.send(f"Received command: {source}, {coin}, {start}, {end}, {targets}, {takeouts}, {termination_dividor}, {leverage}")
        # try:
        targets = eval(targets)
        takeouts = eval(takeouts)

        if source == "db":
            if 'Z' in start or 'T' in start or 'Z' in end or 'T' in end:
                await interaction.followup.send("Please review /info. For source=db use 'YYYY-MM-DD' format for dates.")
                return
            start = start + " 00:00:00"
            end = end + " 00:00:00"
        elif source == "online":
            # await interaction.followup.send(
            #     "Online currently not supported... delay is too mych, please  limit yourself to db records...")
            # return
            if 'Z' not in start or 'T' not in start or 'Z' not in end or 'T' not in end:
                await interaction.followup.send("Please review /info. For source=online use 'YYYY-MM-DDTHH:MM:SSZ' format for dates.")
                return

        result = await self.mediator(
            interaction,
            source=source,
            coin=coin,
            start=str(start),
            end=str(end),
            targets=targets,
            takeouts=takeouts,
            leverage=leverage,
            termination_dividor=termination_dividor
        )

        if "error" in result:
            await interaction.followup.send(result)
            return

        output = (
            f"**Algorithm Results:**\n"
            f"Coin: {coin}\n"
            f"Period: {start} to {end}\n"
            f"Targets: {result['targets']}\n"
            f"Takeouts: {result['takeouts']}\n"
            f"Gross: {result['gross']:.2f}\n"
            f"Net: {result['net']:.2f}\n"
            f"Trades: {result['cases_counter']}\n"
            f"Average Profit Per Trade: {result['avg_profit_per_trade']:.2f}\n"
            f"Average Trade Duration: {result['avg_trade_duration']:.2f} hours\n"
            f"Win Rate: {result['win_rate']}%\n"
        )
        print(output)

        await interaction.followup.send(f"{output}\n\nThanks for calling me... bye!")
        # except Exception as e:
        #     await interaction.followup.send(f"Error processing command: {e}")

    @app_commands.command(name="ping", description="Ping the bot")
    async def ping(self, interaction: discord.Interaction):
        await interaction.response.send_message("Pong!")

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix="/", intents=intents)

async def main():
    await bot.add_cog(BacktestBot(bot))
    await bot.start(SECRETS["DISCORD_BOT_TOKEN"])  # Replace with your bot's token

import asyncio
asyncio.run(main())

