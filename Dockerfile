FROM python:3.12-slim

RUN apt update && apt install -y chromium chromium-driver \
    libnss3 libatk-bridge2.0-0 libgtk-3-0 libxss1 libasound2 libgbm1

WORKDIR /app
COPY orange_bot.py .
RUN pip install selenium requests

VOLUME ["/data"]
CMD ["python", "orange_bot.py"]
