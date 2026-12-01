TOPLEVEL_LANG ?= verilog
SIM ?= icarus
ROOT := $(abspath $(CURDIR)/..)
CRAFT ?= /home/natalia/craft-vv-student
DUT ?= $(CRAFT)/code/dut/fifo.sv
VERILOG_SOURCES = $(DUT)
TOPLEVEL = fifo
MODULE = test_fifo
FIFO_WIDTH ?= 8
FIFO_DEPTH ?= 8
export FIFO_WIDTH FIFO_DEPTH
ifeq ($(SIM),icarus)
COMPILE_ARGS += -Pfifo.WIDTH=$(FIFO_WIDTH) -Pfifo.DEPTH=$(FIFO_DEPTH)
endif
ifeq ($(SIM),verilator)
COMPILE_ARGS += -Wno-WIDTHEXPAND -GWIDTH=$(FIFO_WIDTH) -GDEPTH=$(FIFO_DEPTH)
endif
export PYTHONPATH := $(CURDIR):$(ROOT):$(CRAFT)/code/lib:$(PYTHONPATH)
include $(shell cocotb-config --makefiles)/Makefile.sim
