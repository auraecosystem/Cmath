SHELL := /bin/sh
CC ?= cc
CFLAGS ?= -O2 -std=c99 -fPIC
UNAME_S := $(shell uname -s)

ifeq ($(UNAME_S),Darwin)
	SHARED_EXT := dylib
	LDFLAGS_SHARED := -dynamiclib -lm
else
	SHARED_EXT := so
	LDFLAGS_SHARED := -shared -lm
endif

WRAP_SRC := c/libm_complex_wrap.c
WRAP_LIB := build/libm_complex_wrap.$(SHARED_EXT)
TESTFILE ?= data/cmath_testcases.txt
REPORT_DIR := build/reports
JUNIT_REPORT := $(REPORT_DIR)/junit-cmath.xml

.PHONY: all build test run-cli run-cli-lib clean

all: build test

build: $(WRAP_LIB)

$(WRAP_LIB): $(WRAP_SRC)
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) $< $(LDFLAGS_SHARED) -o $@

test: build
	@mkdir -p $(REPORT_DIR)
	PYTHONPATH=src:tests pytest -v tests --junitxml=$(REPORT_DIR)/junit-pytest.xml

run-cli:
	@mkdir -p $(REPORT_DIR)
	python3 src/cmath_runner_cli.py $(TESTFILE) \
		--max-ulp 2 \
		--subnormal-max-ulp 4 \
		--format junit \
		--output $(JUNIT_REPORT)

run-cli-lib: build
	@mkdir -p $(REPORT_DIR)
	python3 src/cmath_runner_cli.py $(TESTFILE) \
		--lib $(WRAP_LIB) \
		--check-flags \
		--max-ulp 2 \
		--subnormal-max-ulp 4 \
		--format junit \
		--output $(JUNIT_REPORT)

clean:
	rm -rf build .pytest_cache __pycache__ src/__pycache__ tests/__pycache__
