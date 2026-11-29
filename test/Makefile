ROOT := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))/..
PYTHON ?= $(ROOT)/.venv/bin/python

.PHONY: mypy
mypy:
	cd $(ROOT) && $(PYTHON) -m mypy
