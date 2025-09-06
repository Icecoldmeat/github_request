import logging
import os
import time

from typing import Union, List
from urllib.parse import urlparse, parse_qs

import requests
from requests import Response, Session

logger = logging.getLogger(__name__)


class GithubException(Exception):
    """Exception thrown when critical failure."""


class GithubRateLimitExceededException(Exception):
    """Exception thrown when rate limit is (almost) exceeded."""


class GithubEventModel:
    events: list[dict]
    filtered_events: list[dict]
    links: dict
    e_tag: str
    poll_interval: int
    rate_limit: int
    rate_limit_remaining: int
    rate_limit_reset: int


class GitHubClient:
    BASE_URL = 'https://api.github.com'

    def __init__(self):
        self.request = requests
        self._path = None
        self._params = None
        self._headers = {"Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28"}

    def create_client(self) -> Session:
        token = os.environ.get("AUTHORIZATION_TOKEN_GITHUB")

        if token is not None and token != '':
            self._headers.update({"Authorization": f"Bearer {token}"})

        client = requests.Session()
        client.headers.update(self._headers)

        return client


class GithubQueryEvent:
    PATH = 'events'

    def __init__(self) -> None:
        self._client = GitHubClient()
        self.client = self._client.create_client()

    def has_unchanged_content(self, page: int, per_page: int, etag: str) -> bool:
        response = self.client.head(self._get_url(), params={'page': str(page), 'per_page': str(per_page)},
                                    headers={'If-None-Match': etag})

        if response.status_code == 304:
            return True

        return False

    def request(self, page: int, per_page: int, failures: int = 0) -> List[GithubEventModel]:
        try:
            github_event_models = self._call(page, per_page, [])
        except GithubException as e:
            if failures == 3:
                raise GithubException('retried for three times, shutting down.') from e

            failures += 1
            retry_in_seconds = failures * 3 * 60
            logger.warning(f'{repr(e)}, retrying in {retry_in_seconds} seconds')
            time.sleep(retry_in_seconds)
            return self.request(page, per_page, failures)
        except GithubRateLimitExceededException:
            return self.request(page, per_page, failures)
        except Exception as e:
            raise GithubException('Unexpected error') from e

        return github_event_models

    def _call(self, page: int, per_page: int, github_event_models: List[GithubEventModel]):
        response = self.client.get(self._get_url(), params={'page': str(page), 'per_page': str(per_page)})
        event_model = self._map(response)
        self._validate(response, event_model)
        github_event_models.append(event_model)

        if 'next' in event_model.links:
            next_page = int(event_model.links['next']['page'])
            next_per_page = int(event_model.links['next']['per_page'])
            return self._call(next_page, next_per_page, github_event_models)

        return github_event_models

    def _validate(self, response: Response, event_model: GithubEventModel) -> None:
        if response.status_code == 200:
            return

        if response.status_code == 304:
            raise GithubRateLimitExceededException('Github rate limit exceeded')

        if event_model.rate_limit_remaining <= 3:
            logger.info(
                f'rate limit almost exceeded: {event_model.rate_limit_remaining}, sleeping for {event_model.poll_interval} seconds until next reset')
            time.sleep(event_model.rate_limit_reset)
            raise GithubRateLimitExceededException('Github rate limit exceeded')

        raise GithubException({f'Invalid response from Github API: {response.status_code}: {response.text}'})

    def _map(self, response: Response) -> GithubEventModel:
        event_model = GithubEventModel()

        event_model.events = response.json()
        event_model.links = self._parse_link(response.headers.get('link'))
        event_model.e_tag = response.headers.get('etag')

        poll_interval = response.headers.get('x-poll-interval')
        event_model.poll_interval = 0 if poll_interval is None else int(poll_interval)

        ratelimit_limit = response.headers.get('x-ratelimit-limit')
        event_model.rate_limit = 0 if ratelimit_limit is None else int(ratelimit_limit)

        ratelimit_remaining = response.headers.get('x-ratelimit-remaining')
        event_model.rate_limit_remaining = 0 if ratelimit_remaining is None else int(ratelimit_remaining)

        ratelimit_reset = response.headers.get('x-ratelimit-reset')
        event_model.rate_limit_reset = 0 if ratelimit_reset is None else self._time_to_reset(int(ratelimit_reset))

        return event_model

    def _time_to_reset(self, reset_timestamp: int) -> int:
        now = int(time.time())
        wait_time = reset_timestamp - now

        return wait_time

    def _parse_link(self, link_header: Union[None, str]) -> dict:
        links = {}
        if not link_header:
            return links

        parts = link_header.split(",")
        for part in parts:
            section = part.split(";")
            url = section[0].strip()[1:-1]
            rel = section[1].strip().split("=")[1].strip('"')

            parsed_url = urlparse(url)
            query_params = {parameter: value[0] for parameter, value in parse_qs(parsed_url.query).items()}

            links[rel] = query_params
        return links

    def _get_url(self) -> str:

        return f"{self._client.BASE_URL}/{self.PATH}"
