CXX ?= c++
CXXFLAGS ?= -O3 -std=c++17 -Wall -Wextra -pedantic
PYTHON ?= python3
SAMPLES ?= 9

.PHONY: all test bench
all: build/clot

build/clot: native/clot.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

test: build/clot
	$(PYTHON) clot test

bench: build/clot
	$(PYTHON) clot bench --native --samples $(SAMPLES)
