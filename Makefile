.PHONY: demo test smoke

demo:
	python3 -m support_ai.demo

test:
	python3 -m unittest discover -s tests -v

smoke: test demo

