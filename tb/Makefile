# Project 1 -- cocotb flow for the RV32I core testbench (capstone Track 1).
#   make                              # whole suite, Icarus (default)
#   make SEED=7                       # pick the constrained-random seed (default 1)
#   make DUT=/path/to/rv32i_core.sv   # override the core (used by the mutation harness)
#   make CRAFT=/path/to/craft-vv-student
#   make TESTCASE=test_branches       # one test
#
# Score against the released pool (from craft-vv-student/code, venv active):
#   python -m craft_mutate.mutate --tb <this dir> --dut-dir ../capstone/riscv \
#          --pool capstone/riscv/mutants_released.yaml --sim icarus
# (the grader uses its own trusted Makefile and RTL; this file is for local runs)
TOPLEVEL_LANG ?= verilog
SIM           ?= icarus

ROOT  := $(abspath $(CURDIR)/..)
CRAFT ?= $(firstword $(wildcard $(ROOT)/../craft-vv-student) $(wildcard $(ROOT)/craft-vv-student) \
                     $(wildcard $(ROOT)/../../craft-vv-student) $(wildcard $(ROOT)/../../../craft-vv-student))
ifeq ($(strip $(CRAFT)),)
$(error cannot find craft-vv-student: pass CRAFT=/path/to/craft-vv-student)
endif

RV  := $(CRAFT)/code/capstone/riscv
DUT ?= $(RV)/rv32i_core.sv
# Only rv32i_core.sv is the mutated DUT; the harness (top + memories) is always compiled.
VERILOG_SOURCES = $(DUT) $(RV)/rv32i_top.sv $(RV)/rv32i_imem.sv $(RV)/rv32i_dmem.sv
TOPLEVEL = rv32i_top
MODULE   = test_rv32i

export PYTHONPATH := $(CURDIR):$(CRAFT)/code/lib:$(PYTHONPATH)

include $(shell cocotb-config --makefiles)/Makefile.sim

# rv32i_imem.sv $readmemh's program.hex from the simulator's working directory.
# The testbench installs its own programs, but keep the load quiet when run from here.
sim: program.hex
program.hex:
	cp $(RV)/program.hex $@
