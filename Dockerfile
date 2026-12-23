# One image for training, evaluation and serving, so all three use the same library versions.
FROM python:3.13-slim
WORKDIR /opt/program
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
COPY src/model/*.py ./
EXPOSE 8080
# SageMaker starts training containers with "train" and serving containers with "serve".
ENTRYPOINT ["python", "/opt/program/main.py"]
