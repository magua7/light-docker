FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
    PIP_TRUSTED_HOST=pypi.tuna.tsinghua.edu.cn

WORKDIR /app

RUN sed -i \
    -e 's|http://deb.debian.org/debian|http://mirrors.aliyun.com/debian|g' \
    -e 's|http://deb.debian.org/debian-security|http://mirrors.aliyun.com/debian-security|g' \
    /etc/apt/sources.list.d/debian.sources && \
    apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libgl1 \
    libgomp1 \
    libsm6 \
    libxext6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./requirements.txt
RUN python -m pip install --upgrade pip && \
    python -m pip install \
    filelock==3.16.1 \
    fsspec==2025.3.2 \
    jinja2==3.1.6 \
    MarkupSafe==3.0.3 \
    mpmath==1.3.0 \
    networkx==3.4.2 \
    numpy==1.26.4 \
    Pillow==10.4.0 \
    sympy==1.13.1 \
    typing-extensions==4.15.0 && \
    python -m pip install \
    --index-url https://download.pytorch.org/whl/cpu \
    --trusted-host download.pytorch.org \
    --no-deps \
    torch==2.5.1+cpu torchvision==0.20.1+cpu && \
    python -m pip install -r requirements.txt

COPY app ./app
COPY scripts ./scripts

RUN mkdir -p /app/data

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
