FROM python:3.12-slim
WORKDIR /opt/camera-moderator
COPY requirements.txt models.txt ./
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libgomp1 && \
    pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu torchaudio==2.8.0+cpu && \
    pip install --no-cache-dir -r requirements.txt -r models.txt
COPY camaudiomod camaudiomod/
ENV TORCH_HOME=/opt/camera-moderator/models/torch HF_HOME=/opt/camera-moderator/models/hf HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
CMD ["python","-m","camaudiomod.app","/etc/camera-moderator/config.yaml"]
