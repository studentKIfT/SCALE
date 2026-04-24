FROM python:3.11-slim

WORKDIR /app


# 1. System packages

RUN apt-get update && apt-get install -y --no-install-recommends \
        ngspice \
        nodejs \
        npm \
    && ln -s /usr/bin/ngspice /usr/local/bin/ngspice_con \
    && rm -rf /var/lib/apt/lists/*




# 2. Python dependencies 
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 3. Node.js dependencies for ELK layout engine
COPY src/visualization/package.json src/visualization/package-lock.json* \
     ./src/visualization/
RUN cd src/visualization \
    && if [ -f package-lock.json ]; then npm ci --omit=dev; \
       else npm install --omit=dev; fi


# 4. Application source
COPY src/ ./src/

RUN mkdir -p /data/knowledgebase /data/artifacts /data/chroma


ENV PYTHONPATH=/app/src:/app

EXPOSE 5000

CMD ["gunicorn", "--workers=4", "--bind=0.0.0.0:5000", "--timeout=120", \
     "orchestrator.api:app"]
