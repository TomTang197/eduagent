.PHONY: test verify backend-test english-check frontend-validate

test: backend-test frontend-validate

backend-test:
	PYTHONPATH=backend python -m unittest discover backend/tests

frontend-validate:
	node frontend/scripts/validate-package.mjs
	node frontend/scripts/validate-frontend.mjs
	node frontend/scripts/validate-api-contracts.mjs

english-check:
	python scripts/check_english_assets.py

verify: test english-check
	python scripts/verify_project.py
