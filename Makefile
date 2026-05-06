.PHONY: test verify backend-test english-check frontend-validate pr-scope-check migrate migration-status seed

test: backend-test frontend-validate

backend-test:
	PYTHONPATH=backend python -m unittest discover backend/tests

frontend-validate:
	node frontend/scripts/validate-package.mjs
	node frontend/scripts/validate-frontend.mjs
	node frontend/scripts/validate-api-contracts.mjs

english-check:
	python scripts/check_english_assets.py

pr-scope-check:
	python scripts/verify_pr_scope.py $$(git diff --name-only origin/cursor/persistence-repositories...HEAD)

verify: test english-check
	python scripts/verify_project.py

migrate:
	PYTHONPATH=backend python -m app.cli migrate

migration-status:
	PYTHONPATH=backend python -m app.cli migration-status

seed:
	PYTHONPATH=backend python -m app.cli seed
