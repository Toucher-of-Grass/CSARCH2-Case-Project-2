FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HOST=0.0.0.0
ENV PORT=8080
ENV RELOAD=false
ENV SHOW_BROWSER=false

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY fp32 ./fp32
COPY views ./views

EXPOSE 8080

CMD ["python", "main.py"]
