.PHONY: install test sample sample-rules catalog

install:
	pip install -e ".[all]"

test:
	python -m pytest -q

# With the hand-written sample plan (in the format the planner produces)
sample:
	animate-studio create examples/sample_article.txt --plan examples/sample_plan.json --quality low

# Let the tool make the plan (Claude if ANTHROPIC_API_KEY is set, rule-based otherwise)
sample-rules:
	animate-studio create examples/sample_article.txt --quality low

catalog:
	animate-studio catalog
