FROM python:3.12-slim

WORKDIR /opt/project

RUN apt-get update
RUN apt-get install curl -y

COPY ./requirements.txt ./

RUN pip install --upgrade pip
RUN pip install -r requirements.txt --no-cache

EXPOSE 8000

# Run the API
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]