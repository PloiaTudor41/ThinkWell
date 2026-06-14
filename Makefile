# Makefile for ThinkWell project

.PHONY: security-scan
security-scan:
	@echo "Installing security tools..."
	python -m pip install --quiet bandit safety semgrep
	@echo "Running Bandit..."
	bandit -r ai_assistant
	@echo "Running Safety..."
	safety check -r ai_assistant/requirements.txt --full-report
	@echo "Running Semgrep..."
	semgrep --config p/security-audit .
