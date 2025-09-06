

## Getting Started

1. **Set up environment variables**  
   Copy `.env.dist` to `.env` and update any variables if needed:
   cp .env.dist .env
2. **Build and start Docker containers**  
   In the project root, run: `docker-compose build` and then  `docker-compose up -d`
3. **Access FastAPI**  
   Once Docker is running, FastAPI is available at: http://localhost:8000/docs  
   If you changed the port in `.env`, use that port instead.
4. **Start fetching GitHub events**  
   Run the data-fetching script inside the running container:
   `docker exec -it github_streamer-github_streamer-1 python /opt/project/commands/github_request.py`  
   You can check the container name with: `docker ps`

The c4 models are located inside the c4model directory

## Assumptions
* Not every event will be stored. there is a maximum of 300 events, and with a polling interval of 60 seconds, some events may be missed
* Polling is considered adequate to capture the relevant events.
* The implementation must adhere to the API rate limits.
* Only `WatchEvent`, `PullRequestEvent`, and `IssuesEvent` will be persisted to the database
* The API for calculating the average time per repository provides meaningful results only when a repository has more than one pull request.


## API's

**Currently available API's:**

| Path                          | Description            |
|-------------------------------|------------------------|
| /repository/{repository_name} | Avg Time Repository    |
| /event/{offset_in_minutes}    | Total Events By Offset |
| /plot/event                   | Total Events By Image  |

