#!/usr/bin/env python3
"""Runs every command the guide shows and saves the commands and their output under out/."""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "out"
LLVM_BIN = "/usr/lib/llvm-22/bin"

L = "examples/llvm"
M = "examples/mlir"
X = "examples/nnsimple"
R = "../nnsimple-exercises"
T = f"{R}/test/NNSimple"
B = "out/nnsimple-build"
N = f"{B}/bin/nnsimple-opt"
MAIN = "nnsimple-opt/nnsimple-opt.cpp"
PASSES = "lib/NNSimple/NNSimplePasses.cpp"
LLVM_FLAGS = "$(llvm-config --cxxflags --ldflags --libs core --system-libs)"
TO_LLVM = ("--finalize-memref-to-llvm --convert-func-to-llvm --convert-arith-to-llvm "
           "--convert-cf-to-llvm --reconcile-unrealized-casts")
BUFFERIZE = "--one-shot-bufferize=\"bufferize-function-boundaries\""

# (id, commands)
STEPS = [
    ("setup-check", [
        "clang --version | head -1",
        "opt --version | grep version",
        "mlir-opt --version | grep version",
        "which clang opt mlir-opt FileCheck",
    ]),
    ("c-to-ir", [
        f"clang -O0 -S -emit-llvm {L}/sum_relu.c -o out/sum_relu.O0.ll",
        f"clang -O2 -S -emit-llvm {L}/sum_relu.c -o out/sum_relu.O2.ll",
    ]),
    ("mem2reg", [
        f"clang -O0 -Xclang -disable-O0-optnone -S -emit-llvm {L}/sum_relu.c -o out/sum_relu.raw.ll",
        "opt -passes=mem2reg -S out/sum_relu.raw.ll -o out/sum_relu.mem2reg.ll",
    ]),
    ("three-passes", [
        "opt -passes='mem2reg,simplifycfg,instcombine' -S out/sum_relu.raw.ll -o out/sum_relu.three.ll",
    ]),
    ("o2-pipeline", [
        "opt -passes='default<O2>' -print-pipeline-passes -disable-output out/sum_relu.raw.ll "
        "| tr ',' '\\n' | wc -l",
    ]),
    ("loop", [
        f"clang -O0 -Xclang -disable-O0-optnone -S -emit-llvm {L}/sum_to.c -o out/sum_to.raw.ll",
        "opt -passes=mem2reg -S out/sum_to.raw.ll -o out/sum_to.mem2reg.ll",
        f"clang -O2 -S -emit-llvm {L}/sum_to.c -o out/sum_to.O2.ll",
    ]),
    ("backend", [
        "llc out/sum_relu.O2.ll -o out/sum_relu.x86.s",
        "grep -E '^target' out/sum_relu.O2.ll",
    ]),
    ("target-flag", [
        f"clang --target=aarch64-linux-gnu -O2 -S -emit-llvm {L}/sum_relu.c -o out/sum_relu.arm64.ll",
        "grep -E '^target triple' out/sum_relu.arm64.ll",
    ]),
    ("target-long", [
        f"clang -S -emit-llvm {L}/twice.c -o - | grep define",
        f"clang --target=i386-linux-gnu -S -emit-llvm {L}/twice.c -o - | grep define",
    ]),
    ("bitcode", [
        "llvm-as out/sum_relu.O2.ll -o out/sum_relu.bc",
        "wc -c out/sum_relu.O2.ll out/sum_relu.bc",
        "llvm-dis out/sum_relu.bc -o - | grep -A4 '^define'",
    ]),
    ("jit", [
        f"clang -O2 -S -emit-llvm {L}/main.c -o out/main.ll",
        "llvm-link -S out/main.ll out/sum_relu.O2.ll -o out/linked.ll",
        "lli out/linked.ll; echo \"exit code: $?\"",
    ]),
    ("native", [
        "clang out/linked.ll -o out/prog",
        "./out/prog; echo \"exit code: $?\"",
    ]),
    ("irbuilder", [
        f"clang++ {L}/build_ir.cpp {LLVM_FLAGS} -o out/build_ir",
        "./out/build_ir",
    ]),
    ("irbuilder-ldd", [
        "ldd out/build_ir | awk '/libLLVM/ {print $1}'",
        "ldd $(which clang) | awk '/libLLVM/ {print $1}'",
        "ldd $(which opt) | awk '/libLLVM/ {print $1}'",
    ]),
    ("irbuilder-llc", [
        "./out/build_ir | llc -o - | grep -v '^\\s*\\.'",
    ]),
    ("irbuilder-arm64", [
        "./out/build_ir | llc -mtriple=aarch64-linux-gnu -o - | grep -v '^\\s*\\.'",
    ]),
    ("irbuilder-riscv", [
        "./out/build_ir | llc -mtriple=riscv64-linux-gnu -o - | grep -v '^\\s*\\.'",
    ]),
    ("plugin", [
        f"clang++ -shared -fPIC $(llvm-config --cxxflags) {L}/count_pass.cpp -o out/count_pass.so",
        "opt -load-pass-plugin=out/count_pass.so -passes='count-instrs,mem2reg,count-instrs' "
        "-disable-output out/sum_relu.raw.ll",
    ]),
    ("mlir-roundtrip", [
        f"mlir-opt {M}/scalars.mlir",
    ]),
    ("mlir-generic", [
        f"mlir-opt --mlir-print-op-generic {M}/scalars.mlir",
    ]),
    ("mlir-dialects", [
        "mlir-opt --show-dialects < /dev/null | head -1 | sed 's/,/, /g' | fold -s -w 76",
    ]),
    ("mlir-canon", [
        f"mlir-opt --canonicalize {M}/fold.mlir",
    ]),
    ("filecheck", [
        f"mlir-opt --canonicalize {M}/fold_test.mlir | FileCheck {M}/fold_test.mlir; "
        "echo \"exit code: $?\"",
    ]),
    ("filecheck-fail", [
        f"mlir-opt --canonicalize {M}/fold_test.mlir | FileCheck --check-prefix=BAD {M}/fold_test.mlir; "
        "echo \"exit code: $?\"",
    ]),
    ("lit", [
        f"lit -v {M}; echo \"exit code: $?\"",
    ]),
    ("mlir-scalars-to-llvm", [
        "mlir-opt --convert-arith-to-llvm --convert-func-to-llvm --reconcile-unrealized-casts "
        f"{M}/scalars.mlir -o out/scalars.llvm.mlir",
        "mlir-translate --mlir-to-llvmir out/scalars.llvm.mlir -o out/scalars.ll",
    ]),
    ("translate-fail", [
        f"mlir-translate --mlir-to-llvmir {M}/scalars.mlir; echo \"exit code: $?\"",
    ]),
    ("mlir-loop", [
        f"mlir-opt --convert-scf-to-cf {M}/loop.mlir -o out/loop.cf.mlir",
        "mlir-opt --convert-cf-to-llvm --convert-arith-to-llvm --convert-func-to-llvm "
        "--reconcile-unrealized-casts out/loop.cf.mlir -o out/loop.llvm.mlir",
        "mlir-translate --mlir-to-llvmir out/loop.llvm.mlir -o out/loop.ll",
    ]),
    ("repo-size", [
        f"cat {R}/lib/NNSimple/*.cpp | wc -l",
        f"cat {R}/include/NNSimple/*.td | wc -l",
    ]),
    ("nn-main-edit", [
        f"sed -i 's|^  // registerAllDialects(registry);|  registerAllDialects(registry);|' {R}/{MAIN}",
        f"git -C {R} diff -U0 {MAIN} | grep '^[-+] '",
    ]),
    ("nn-fuse-edit", [
        f"sed -i 's|if (!reluOp.getResult().hasOneUse())|if (!reluOp.getOperand().hasOneUse())|' {R}/{PASSES}",
        f"git -C {R} diff -U0 {PASSES} | grep '^[-+] '",
    ]),
    ("nn-build", [
        f"cmake -G Ninja -S {R} -B {B} -DMLIR_DIR=/usr/lib/llvm-22/lib/cmake/mlir "
        "-DLLVM_DIR=/usr/lib/llvm-22/lib/cmake/llvm -DCMAKE_BUILD_TYPE=Release "
        "-DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++",
        f"ninja -C {B} nnsimple-opt",
    ]),
    ("nn-build-result", [
        f"ls {B}/lib/libMLIRNNSimple.a {B}/bin/nnsimple-opt",
        f"ls {B}/include/NNSimple/ | grep 'inc$'",
        f"cat {B}/include/NNSimple/*.inc | wc -l",
    ]),
    ("nn-tblgen-list", [
        f"ninja -C {B} -t commands nnsimple-opt "
        "| grep -o -E 'mlir-tblgen -+gen-[a-z-]+|[A-Za-z]+\\.td|-o [A-Za-z.]+\\.inc' | paste - - -",
    ]),
    ("tblgen-by-hand", [
        f"mlir-tblgen -gen-op-decls -I /usr/lib/llvm-22/include -I {R}/include "
        f"{R}/include/NNSimple/NNSimpleOps.td -o out/NNSimpleOps.h.inc",
        f"cmp out/NNSimpleOps.h.inc {B}/include/NNSimple/NNSimpleOps.h.inc && echo \"same as the file that the build made\"",
    ]),
    ("nn-passes", [
        f"{N} --help | grep -E '^ +--nnsimple'",
    ]),
    ("nn-without-dialect", [
        f"mlir-opt {T}/nnsimple-fuse-test.mlir; echo \"exit code: $?\"",
    ]),
    ("nn-roundtrip", [
        f"{N} {T}/nnsimple-fuse-test.mlir",
    ]),
    ("nn-roundtrip-twice", [
        f"{N} {T}/nnsimple-fuse-test.mlir | {N} > /dev/null && echo \"the tool reads its own output\"",
    ]),
    ("nn-verify", [
        f"{N} ../llvm-mlir-guide/{X}/bad_add.mlir; echo \"exit code: $?\"",
    ]),
    ("nn-canon", [
        f"{N} -canonicalize {T}/add-canonicalize.mlir",
    ]),
    ("nn-relu-relu", [
        f"{N} -canonicalize ../llvm-mlir-guide/{X}/relu_relu.mlir",
    ]),
    ("nn-fuse", [
        f"{N} -nnsimple-fuse-add-relu {T}/nnsimple-fuse-test.mlir",
    ]),
    ("nn-lower", [
        f"{N} -nnsimple-lower-to-linalg {T}/nnsimple-linalg-lowering.mlir",
    ]),
    ("nn-test", [
        f"{N} --nnsimple-lower-to-linalg {T}/nnsimple-linalg-lowering.mlir "
        f"| FileCheck {T}/nnsimple-linalg-lowering.mlir; echo \"exit code: $?\"",
    ]),
    ("ladder-input", [
        f"git -C {R} show origin/starter/D-02:test/Integration/add-relu-e2e.mlir > out/kernel.1_nnsimple.mlir",
    ]),
    ("ladder-fuse", [
        f"{N} -nnsimple-fuse-add-relu out/kernel.1_nnsimple.mlir -o out/kernel.1b_fused.mlir",
    ]),
    ("ladder-lower", [
        f"{N} -nnsimple-lower-to-linalg out/kernel.1b_fused.mlir -o out/kernel.2_linalg.mlir",
    ]),
    ("ladder-bufferize", [
        f"{N} {BUFFERIZE} out/kernel.2_linalg.mlir -o out/kernel.3_buffers.mlir",
    ]),
    ("ladder-loops", [
        f"{N} --convert-linalg-to-loops out/kernel.3_buffers.mlir -o out/kernel.4_loops.mlir",
    ]),
    ("ladder-cf", [
        f"{N} --convert-scf-to-cf out/kernel.4_loops.mlir -o out/kernel.5_branches.mlir",
    ]),
    ("ladder-llvm-dialect", [
        f"{N} {TO_LLVM} out/kernel.5_branches.mlir -o out/kernel.6_llvm_dialect.mlir",
    ]),
    ("ladder-translate", [
        "mlir-translate --mlir-to-llvmir out/kernel.6_llvm_dialect.mlir -o out/kernel.7.ll",
    ]),
    ("ladder-opt", [
        "opt -O2 -S out/kernel.7.ll -o out/kernel.8_O2.ll",
    ]),
    ("ladder-llc", [
        "llc out/kernel.8_O2.ll -o out/kernel.9_x86.s",
    ]),
    ("ladder-run", [
        "llc -filetype=obj out/kernel.8_O2.ll -o out/kernel.o",
        f"clang ../llvm-mlir-guide/{M}/run_kernel.c out/kernel.o -o out/run_kernel",
        "./out/run_kernel",
    ]),
    ("ladder-one-run", [
        f"{N} -nnsimple-fuse-add-relu -nnsimple-lower-to-linalg {BUFFERIZE} --convert-linalg-to-loops "
        f"--convert-scf-to-cf {TO_LLVM} out/kernel.1_nnsimple.mlir -o out/kernel.one_run.mlir",
        "cmp out/kernel.one_run.mlir out/kernel.6_llvm_dialect.mlir && echo \"same file as level 6 of the step-by-step run\"",
    ]),
    ("ladder-one-line", [
        f"{N} -nnsimple-pipeline {BUFFERIZE} --convert-linalg-to-loops --convert-scf-to-cf {TO_LLVM} "
        "out/kernel.1_nnsimple.mlir "
        "| mlir-translate --mlir-to-llvmir | opt -O2 | llc -o out/kernel.pipe.s",
        "cmp out/kernel.pipe.s out/kernel.9_x86.s && echo \"same assembly as the step-by-step run\"",
    ]),
]


def main():
    OUT.mkdir(exist_ok=True)
    # Same effect as the PATH line of the Setup section.
    env = dict(os.environ, PATH=LLVM_BIN + os.pathsep + os.environ["PATH"])
    failed = False
    for step_id, cmds in STEPS:
        (OUT / f"{step_id}.cmd.txt").write_text("\n".join(cmds) + "\n")
        text, code = "", 0
        for cmd in cmds:
            proc = subprocess.run(["bash", "-c", cmd], cwd=ROOT, env=env, text=True, timeout=3600,
                                  stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            text += proc.stdout
            code = proc.returncode
            if code != 0:
                break
        (OUT / f"{step_id}.out.txt").write_text(text)
        failed |= code != 0
        print(f"{'ok  ' if code == 0 else 'FAIL'} {step_id} (exit {code}, {len(text.splitlines())} output lines)")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
