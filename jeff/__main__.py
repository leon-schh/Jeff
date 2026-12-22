import logging
import os

from dotenv import load_dotenv

from .bot import Jeff

load_dotenv()
Jeff().run(os.environ["DISCORD_TOKEN"], root_logger=True, log_level=logging.INFO)
