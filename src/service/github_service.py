import time
import logging
from api.github import GithubQueryEvent, GithubException, GithubEventModel
from repository.mongodb import GithubEventRepository

logger = logging.getLogger(__name__)


class GitHubService:
    INTERESTED_EVENT_TYPES = ['WatchEvent', 'PullRequestEvent', 'IssuesEvent']

    def __init__(self):
        self.query_event = GithubQueryEvent()
        self.repository = GithubEventRepository()

    def start(self) -> None:

        query_models = self._request()

        if len(query_models) == 0:
            raise GithubException('No request data returned')

        self._filter_events(query_models)
        self._save_to_database(query_models)

        first_page = query_models[0]

        time.sleep(first_page.poll_interval)
        while self.query_event.has_unchanged_content(1, 1, first_page.e_tag):
            logger.info(f'Found no new content, waiting for {first_page.poll_interval} seconds')
            time.sleep(first_page.poll_interval)

    def _request(self) -> list[GithubEventModel]:
        query_models = self.query_event.request(1, 100)

        return query_models

    def _save_to_database(self, query_models: list[GithubEventModel]) -> None:
        for query_model in query_models:
            self.repository.add_multiple(query_model.filtered_events)

    def _filter_events(self, query_models: list[GithubEventModel]) -> None:

        for query_model in query_models:
            query_model.filtered_events = []
            for event in query_model.events:
                if event['type'] in self.INTERESTED_EVENT_TYPES:
                    query_model.filtered_events.append(event)
