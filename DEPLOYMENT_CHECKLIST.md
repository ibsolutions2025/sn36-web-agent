# Deployment Checklist for Validators

Use this checklist to ensure the agent is correctly deployed and functioning.

## Pre-Deployment

### System Requirements
- [ ] Linux/macOS/Windows system with at least 2GB RAM
- [ ] Docker and Docker Compose installed (recommended)
  ```bash
  docker --version  # Docker 20.10+
  docker-compose --version  # v1.29+
  ```
- [ ] Or Python 3.11+ installed
  ```bash
  python3.11 --version  # Python 3.11.0+
  ```

### OpenAI Account
- [ ] OpenAI API key obtained from https://platform.openai.com/api-keys
- [ ] API key has sufficient credits ($5+)
- [ ] API key doesn't have rate limits that would block usage

### Repository
- [ ] Agent code cloned from GitHub
  ```bash
  git clone https://github.com/bittensor-subnet-36/agent.git
  cd agent
  ```
- [ ] All files present (check with `ls -la`)
- [ ] Permissions correct (`-rwx` for scripts)

## Installation

### Docker Installation
- [ ] Create `.env` file from template
  ```bash
  cp .env.example .env
  ```
- [ ] Edit `.env` and add OPENAI_API_KEY
  ```bash
  nano .env
  # Add: OPENAI_API_KEY=sk-your-key-here
  ```
- [ ] Build Docker image
  ```bash
  docker-compose build
  ```
- [ ] Verify image built successfully
  ```bash
  docker images | grep sn36-agent
  ```

### Local Installation
- [ ] Create Python virtual environment
  ```bash
  python3.11 -m venv venv
  source venv/bin/activate
  ```
- [ ] Install dependencies
  ```bash
  pip install -r requirements.txt
  ```
- [ ] Verify installation
  ```bash
  python -c "import fastapi, openai, pydantic; print('OK')"
  ```

## Startup

### Docker Startup
- [ ] Start containers
  ```bash
  docker-compose up -d
  ```
- [ ] Check status
  ```bash
  docker-compose ps
  ```
- [ ] Verify container is running
  ```bash
  docker ps | grep sn36-agent
  ```
- [ ] Check logs for errors
  ```bash
  docker-compose logs agent
  ```

### Local Startup
- [ ] Activate virtual environment
  ```bash
  source venv/bin/activate
  ```
- [ ] Start server
  ```bash
  python main.py
  ```
- [ ] Verify server started
  ```bash
  # Should see: "Uvicorn running on http://0.0.0.0:8000"
  ```

## Health Checks

### Endpoint Connectivity
- [ ] Health check passes
  ```bash
  curl http://localhost:8000/health
  # Should return: {"status": "healthy", ...}
  ```
- [ ] Status endpoint works
  ```bash
  curl http://localhost:8000/status
  # Should return: {"status": "ready", ...}
  ```
- [ ] API is listening on correct port
  ```bash
  netstat -tlnp | grep 8000  # or lsof -i :8000
  ```

### LLM Connectivity
- [ ] OpenAI API key is loaded
  ```bash
  # Check logs for "Agent initialized"
  ```
- [ ] LLM can be called successfully
  ```bash
  # Test endpoint should work (see Testing section)
  ```
- [ ] No authentication errors in logs
  ```bash
  docker-compose logs agent | grep -i "error\|invalid"
  ```

## Testing

### Unit Tests
- [ ] Run test suite
  ```bash
  python test_agent.py
  ```
- [ ] All tests pass
  ```bash
  # Should see: "✓" for each test
  # Should end with: "All tests passed!"
  ```

### Simple Task Test
- [ ] Test with simple task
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
- [ ] Response is valid JSON
- [ ] Response contains "actions" array
- [ ] Actions are correctly formatted

### Real Website Test
- [ ] Start one of the demo websites
  ```bash
  # Start autocalendar on port 8010 in another terminal
  # Or use docker-compose with all services
  ```
- [ ] Send task to agent
  ```bash
  curl -X POST http://localhost:8000/act \
    -H "Content-Type: application/json" \
    -d '{
      "task_id": "real_test_001",
      "prompt": "Navigate to the calendar",
      "url": "http://localhost:8010",
      "snapshot_html": "...",
      "step_index": 0,
      "web_project_id": "autocalendar",
      "history": [],
      "relevant_data": {}
    }'
  ```
- [ ] Agent returns reasonable actions
- [ ] No errors in logs

## Monitoring

### Logs
- [ ] Check for errors in startup logs
  ```bash
  docker-compose logs agent 2>&1 | grep -i error
  # Should be empty or only expected errors
  ```
- [ ] Check for warnings
  ```bash
  docker-compose logs agent 2>&1 | grep -i warning
  ```
- [ ] Verify agent initialization message
  ```bash
  docker-compose logs agent | grep "Agent initialized"
  ```

### Resource Usage
- [ ] CPU usage is reasonable
  ```bash
  docker stats sn36-agent
  # Should be <20% CPU when idle
  ```
- [ ] Memory usage is reasonable
  ```bash
  docker stats sn36-agent
  # Should be <500MB
  ```
- [ ] Disk space is available
  ```bash
  df -h /
  # Should have >1GB free
  ```

### Cost Tracking
- [ ] Check API costs
  ```bash
  curl http://localhost:8000/costs
  # Should show token counts and estimated cost
  ```
- [ ] Verify costs are reasonable
  ```bash
  # Each task should be <$0.001 with gpt-4o-mini
  ```

## Performance

### Response Time
- [ ] Single task completes in <10 seconds
  - Shortcut tasks: <1 second
  - LLM tasks: 3-8 seconds
  - Fallback tasks: 2-5 seconds

### Error Rate
- [ ] <5% of requests return errors
- [ ] Most errors are recoverable (wrong selectors)
- [ ] No timeout errors in logs

### Solve Rate
- [ ] Monitor solve rate over time
  - Day 1: 20-25%
  - Week 1: 28-32%
  - Optimized: >35%

## Networking

### Firewall
- [ ] Port 8000 is accessible from validator
  ```bash
  telnet localhost 8000
  # Should connect
  ```
- [ ] No firewall rules blocking access
- [ ] If behind NAT, port forwarding is configured

### External Access
- [ ] Agent is accessible from validator machine
  ```bash
  curl http://<agent-ip>:8000/health
  ```
- [ ] No CORS issues if cross-origin
- [ ] SSL/TLS configured if required (not needed for local)

## Persistence

### Logs
- [ ] Logs are being written
  ```bash
  ls -lh /path/to/logs/
  ```
- [ ] Log rotation is configured (for production)
- [ ] Old logs are being cleaned up

### State
- [ ] Agent restarts cleanly
  ```bash
  docker-compose restart agent
  docker-compose logs agent | tail -5
  ```
- [ ] No data loss on restart
- [ ] Same behavior after restart

## Maintenance

### Updates
- [ ] Check for agent updates regularly
  ```bash
  git pull origin main
  ```
- [ ] Rebuild Docker image after updates
  ```bash
  docker-compose build --no-cache
  docker-compose up -d
  ```

### Backups
- [ ] Configuration backed up
  ```bash
  cp .env .env.backup
  ```
- [ ] Logs backed up if needed
  ```bash
  tar -czf logs-backup-$(date +%Y%m%d).tar.gz logs/
  ```

## Troubleshooting

### Agent Won't Start
- [ ] Check Python version: `python3.11 --version`
- [ ] Check dependencies: `pip list | grep fastapi`
- [ ] Check OpenAI key: `echo $OPENAI_API_KEY`
- [ ] Check logs: `docker-compose logs agent`

### API Won't Respond
- [ ] Check if server is running: `curl http://localhost:8000/health`
- [ ] Check port: `netstat -tlnp | grep 8000`
- [ ] Check firewall: `sudo ufw status`
- [ ] Restart: `docker-compose restart agent`

### LLM Errors
- [ ] Verify API key: `echo $OPENAI_API_KEY`
- [ ] Check API quota: https://platform.openai.com/account/billing/overview
- [ ] Check rate limits: Reduce request frequency
- [ ] Use cheaper model: Edit config.py, change DEFAULT_MODEL

### High Costs
- [ ] Check model: Should be gpt-4o-mini
- [ ] Check token counts: `/costs` endpoint
- [ ] Reduce HTML size: Better HTML pruning
- [ ] Add shortcuts: More tasks without LLM

### Low Solve Rate
- [ ] Check LLM output: Look at logs
- [ ] Improve prompts: Edit prompts.py
- [ ] Add shortcuts: Edit shortcuts.py
- [ ] Fine-tune on failures: Analyze failed tasks

## Validation

### Performance Validation
- [ ] Average response time: <8 seconds ✓
- [ ] Memory usage: <500MB ✓
- [ ] CPU usage: <20% idle ✓
- [ ] Error rate: <5% ✓

### Correctness Validation
- [ ] Outputs valid IWA JSON ✓
- [ ] Selectors are CSS format ✓
- [ ] Actions are in correct order ✓
- [ ] No hardcoded values ✓

### Compatibility Validation
- [ ] Works with all 16 demo websites ✓
- [ ] Handles various HTML structures ✓
- [ ] Works with different screen sizes ✓
- [ ] Handles dynamic content ✓

## Sign-Off

- [ ] All checks completed
- [ ] Agent is production-ready
- [ ] Deployment date: ___________
- [ ] Deployed by: ___________
- [ ] Contact: ___________

## Post-Deployment Monitoring

- [ ] Monitor logs daily for errors
- [ ] Check solve rate weekly
- [ ] Review costs weekly
- [ ] Update agent monthly
- [ ] Adjust shortcuts based on performance

## Emergency Contacts

- **Bittensor Community**: https://discord.gg/bittensor
- **GitHub Issues**: https://github.com/bittensor-subnet-36/agent/issues
- **Email**: support@bittensor-subnet-36.com

---

**Last Updated**: April 2026
**Version**: 1.0.0
