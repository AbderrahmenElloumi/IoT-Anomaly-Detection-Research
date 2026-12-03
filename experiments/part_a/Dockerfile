FROM python:3.11-slim
ENV PYTHONHASHSEED=0 \
    PYTHONDONTWRITEBYTECODE=1 \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /work
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY replicate.py .
ENTRYPOINT ["python", "replicate.py"]
