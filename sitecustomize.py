import sys
from dotenv import load_dotenv

from definitions import DOTENV_PATH, SOURCE_PATH
from logger_config import configure_logger

print('Loaded Env variables')
load_dotenv(DOTENV_PATH)
sys.path.append(SOURCE_PATH)

configure_logger()

