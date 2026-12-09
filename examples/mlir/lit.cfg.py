import os
import lit.formats

config.name = "guide-examples"
# A test is a file with RUN lines; lit runs them as shell commands.
config.test_format = lit.formats.ShTest()
config.suffixes = [".mlir"]
# These files are examples, not tests: they have no RUN line.
config.excludes = ["scalars.mlir", "fold.mlir", "loop.mlir"]
# Where lit keeps its own files.
config.test_exec_root = os.path.join(os.path.dirname(__file__), "..", "..", "out", "lit")
