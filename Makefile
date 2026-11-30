.PHONY: install test sample sample-rules catalog check

install:
	pip install -e ".[all]"

test:
	python -m pytest -q

# Hand-written sample plan, offline voice (espeak-ng must be installed)
sample:
	animate-studio create examples/sample_article.txt --plan examples/sample_plan.json --quality low --tts espeak

# Let the tool make the plan (Claude if ANTHROPIC_API_KEY is set, rule-based otherwise)
sample-rules:
	animate-studio create examples/sample_article.txt --quality low --tts espeak

catalog:
	animate-studio catalog

check:
	animate-studio check
