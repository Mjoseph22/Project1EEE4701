TOPLEVEL_LANG ?= verilog
SIM ?= icarus
DUT ?= $(CURDIR)/../../dut/fifo.sv
VERILOG_SOURCES = $(DUT)
TOPLEVEL = fifo
MODULE = test_integration
WIDTH ?= 8
DEPTH ?= 8
export WIDTH DEPTH
ifeq ($(SIM),icarus)
COMPILE_ARGS += -Pfifo.WIDTH=$(WIDTH) -Pfifo.DEPTH=$(DEPTH)
else ifeq ($(SIM),verilator)
# Course RTL compares narrow cnt with int DEPTH. Retain the diagnostic while
# allowing Verilator 5.032 to simulate; no RTL or test assertion is changed.
COMPILE_ARGS += -GWIDTH=$(WIDTH) -GDEPTH=$(DEPTH) -Wno-fatal
endif
export PYTHONPATH := $(CURDIR):$(CURDIR)/../../lib:$(PYTHONPATH)
include $(shell cocotb-config --makefiles)/Makefile.sim
