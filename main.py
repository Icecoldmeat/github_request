import io

from datetime import datetime
from random import randint
from fastapi import FastAPI, HTTPException, Path
from fastapi.responses import Response
from matplotlib import pyplot as plt

from repository.mongodb import GithubEventRepository

app = FastAPI()


@app.get("/repository/{repository_name}")
def avg_time_repository(repository_name: str = Path(..., max_length=150, min_length=1)):
    """Calculate the average time between pull requests in seconds, type 'random' to get a random repository!"""

    repository = GithubEventRepository()
    results = repository.find_by_repository_name(repository_name)
    if repository_name.lower() == 'random':
        grouped = repository.find_by_pull_request_count()
        if len(grouped) == 0:
            raise HTTPException(status_code=422, detail="There are currently no repositories with at least 2 pull requests.")

        random_int = randint(0, len(grouped) - 1)
        repository_name = grouped[random_int]['_id']

        results = repository.find_by_repository_name(repository_name)

    timestamps = [datetime.fromisoformat(doc["created_at"].replace("Z", "+00:00")) for doc in results]

    if len(timestamps) < 1:
        raise HTTPException(status_code=422, detail="Not enough pull requests for given repository to calculate average time difference.")

    time_diffs = []
    for i in range(1, len(timestamps)):
        diff = (timestamps[i] - timestamps[i - 1]).total_seconds() / 60
        time_diffs.append(diff)

    avg_diff = sum(time_diffs) / len(time_diffs)

    return {"repo_name": repository_name, "avg_time_between_pull_requests": avg_diff, "count": len(timestamps)}


@app.get("/event/{offset_in_minutes}")
def total_events_by_offset(offset_in_minutes: int):
    """The total number of events grouped by the event type for a given offset"""
    if offset_in_minutes < 0 or offset_in_minutes > 1440:
        raise HTTPException(status_code=422, detail="offset must be between 0 and 1440")

    result = GithubEventRepository().find_by_date_offset(offset_in_minutes)

    return result


@app.get("/plot/event")
def total_events_by_image(offset_in_minutes: int):
    """The total number of events grouped by the event type for a given offset"""
    if offset_in_minutes < 0 or offset_in_minutes > 1440:
        raise HTTPException(status_code=422, detail="offset must be between 0 and 1440")

    result = GithubEventRepository().find_by_date_offset(offset_in_minutes)
    fig, ax = plt.subplots()

    labels = list(result.keys())
    keys = list(result.values())

    if len(labels) == 0:
        raise HTTPException(status_code=422, detail="No data found for given offset")

    ax.bar(labels, keys)
    ax.set_title("Total number of events grouped by event type")
    ax.set_ylabel("Values")
    ax.set_xticklabels(list(result.keys()), rotation=45, ha="right")

    buff = io.BytesIO()
    plt.savefig(buff, format="png", bbox_inches="tight")
    plt.close(fig)
    buff.seek(0)

    return Response(content=buff.getvalue(), media_type="image/png")
