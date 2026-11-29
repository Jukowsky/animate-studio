.PHONY: kurulum test ornek ornek-kural katalog

kurulum:
	pip install -e ".[hepsi]"

test:
	python -m pytest -q

# Elle hazırlanmış örnek planla (LLM çıktısı biçiminde)
ornek:
	yazivideo olustur ornekler/ornek_yazi.txt --plan ornekler/ornek_plan.json --kalite dusuk

# Planı araç kendisi çıkarsın (ANTHROPIC_API_KEY varsa Claude, yoksa kural tabanlı)
ornek-kural:
	yazivideo olustur ornekler/ornek_yazi.txt --kalite dusuk

katalog:
	yazivideo katalog
