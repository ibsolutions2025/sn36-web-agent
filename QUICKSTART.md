# Quick Start Guide

Get the Bittensor Subnet 36 Agent running in 5 minutes.

## Prerequisites

- Docker and Docker Compose (recommended)
- OR Python 3.11+ with pip
- OpenAI API key

## Option 1: Docker (Recommended)

```bash
# 1. Clone or download the agent
git clone https://github.com/bittensor-subnet-36/agent.git
cd agent

# 2. Set up environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 3. Start the agent
docker-compose up --build

# 4. Verify it's running
curl http://localhost:8000/health
```

Output:
```json
{"status": "healthy", "service": "bittensor-sn36-agent", "agent_ready": true}
```

## Option 2: Local Python Installation

```bash
# 1. Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # macOS/Linux
# or: venv\Scripts\activate  # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set environment variables
export OPENAI_API_KEY=sk-your-key-here
export OPENAI_BASE_URL=https://api.openai.com/v1  # Optional

# 4. Run tests
python test_agent.py

# 5. Start the server
python main.py

# 6. In another terminal, test it
curl http://localhost:8000/health
```

## Testing the Agent

### Test Simple Task

```bash
curl -X POST http://localhost:8000/act \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test_001",
    "prompt": "Click the login button",
    "url": "http://localhost:8010",
    "snapshot_html": "<html><body><button id=\"login\">Login</button></body></html>",
    "step_index": 0,
    "web_project_id": "autocalendar",
    "history": [],
    "relevant_data": {}
  }'
```

### Run Local Test Suite

```bash
python test_agent.py
```

This validates:
- Constraint extraction
- Credential parsing
- Shortcut detection
- HTML parsing
- Action building

## Configuration

Edit `config.py` to customize:

```python
# Default model (change to save costs)
DEFAULT_MODEL = "gpt-4o-mini"

# Website ports
WEBSITE_CONFIG = {
    "autocalendar": 8010,
    ...
}

# Task timeout
TASK_TIMEOUT = 180  # seconds
```

## Monitoring

### View Logs

```bash
# Docker
docker-compose logs -f agent

# Local
# Logs printed to console
```

### Check Costs

```bash
curl http://localhost:8000/costs
```

Output:
```json
{
  "total_input_tokens": 5000,
  "total_output_tokens": 2000,
  "total_cost": "$0.0015"
}
```

### Get Agent Status

```bash
curl http://localhost:8000/status
```

## Troubleshooting

### Agent not responding

```bash
# Check health
curl http://localhost:8000/health

# Check logs
docker-compose logs agent
```

### API key error

```
OpenAI API Error: Invalid API key
```

Fix: Set correct `OPENAI_API_KEY` in `.env`

### Model error

```
Error: gpt-4o-mini not available
```

Fix: Change `DEFAULT_MODEL` in `config.py` to `gpt-4` or `gpt-3.5-turbo`

## Production Deployment

### Using systemd (Linux)

```bash
# Create service file
sudo tee /etc/systemd/system/sn36-agent.service > /dev/null <<EOF
[Unit]
Description=Bittensor Subnet 36 Agent
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/sn36-agent
EnvironmentFile=/opt/sn36-agent/.env
ExecStart=/opt/sn36-agent/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable sn36-agent
sudo systemctl start sn36-agent
```

### Using PM2 (Node.js style)

```bash
# Install PM2
npm install -g pm2

# Create ecosystem config
cat > ecosystem.config.js << EOF
module.exports = {
  apps: [{
    name: 'sn36-agent',
    script: 'python',
    args: 'main.py',
    env: {
      OPENAI_API_KEY: process.env.OPENAI_API_KEY,
      PORT: 8000
    }
  }]
};
EOF

# Start
pm2 start ecosystem.config.js
```

### Using Kubernetes

```bash
# Create deployment
kubectl apply -f - << EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: sn36-agent
spec:
  replicas: 3
  selector:
    matchLabels:
      app: sn36-agent
  template:
    metadata:
      labels:
        app: sn36-agent
    spec:
      containers:
      - name: agent
        image: sn36-agent:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: openai
              key: api-key
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
EOF
```

## Next Steps

1. **Read the documentation**: See [README.md](README.md) for detailed API documentation
2. **Explore the code**: Check out `agent.py` to understand the reasoning loop
3. **Fine-tune prompts**: Edit `prompts.py` to improve accuracy
4. **Add shortcuts**: Add new patterns to `shortcuts.py` for common tasks
5. **Monitor performance**: Track costs and solve rates

## Support

For questions or issues:
1. Check logs: `docker-compose logs agent`
2. Run tests: `python test_agent.py`
3. Open an issue on GitHub
4. Contact the Bittensor community

## Performance Tips

1. **Use gpt-4o-mini** - It's cheap (~$0.15/$0.60 per M tokens) and fast
2. **Batch requests** - Send multiple tasks together
3. **Monitor costs** - Check `/costs` endpoint regularly
4. **Optimize prompts** - Shorter prompts = lower costs
5. **Cache results** - Avoid reprocessing identical pages
