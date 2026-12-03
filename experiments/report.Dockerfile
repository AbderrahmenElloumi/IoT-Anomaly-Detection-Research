# Image for make_report_assets.py: collects the final tables and draws the figures.
FROM python:3.11-slim
ENV PYTHONHASHSEED=0 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    SOURCE_DATE_EPOCH=0
WORKDIR /work
COPY requirements-report.txt .
RUN pip install -r requirements-report.txt
ENTRYPOINT ["python"]
