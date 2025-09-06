import logging
from service.github_service import GitHubService

logger = logging.getLogger(__name__)

cycle = 0
logger.info(f'starting calls...')

while True:

    GitHubService().start()
    cycle = cycle + 1

    logger.info(f'finished cycle: {cycle}')
