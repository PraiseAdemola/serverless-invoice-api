ENV ?= dev

.PHONY: install lint test init plan apply url smoke destroy

install:
	pip install -r requirements-dev.txt

lint:
	ruff check .

test:
	pytest -q

init:
	cd infra && terraform init -reconfigure -backend-config=backend.hcl -backend-config="key=serverless-invoice-api/$(ENV).tfstate"

plan:
	cd infra && terraform plan -var="environment=$(ENV)"

apply:
	cd infra && terraform apply -var="environment=$(ENV)"

url:
	@cd infra && terraform output -raw api_url

smoke:
	python scripts/smoke_test.py "$$(cd infra && terraform output -raw api_url)"

destroy:
	cd infra && terraform destroy -var="environment=$(ENV)"
