#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/LLVMContext.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;

int main() {
  LLVMContext ctx;
  Module mod("demo", ctx);
  IRBuilder<> b(ctx);

  // define i32 @sum_relu(i32 %0, i32 %1)
  Type *i32 = b.getInt32Ty();
  auto *fnTy = FunctionType::get(i32, {i32, i32}, /*isVarArg=*/false);
  Function *fn =
      Function::Create(fnTy, Function::ExternalLinkage, "sum_relu", mod);

  // entry:
  BasicBlock *entry = BasicBlock::Create(ctx, "entry", fn);
  b.SetInsertPoint(entry);
  // %s = add i32 %0, %1
  Value *s = b.CreateAdd(fn->getArg(0), fn->getArg(1), "s");
  // %isneg = icmp slt i32 %s, 0
  Value *isNeg = b.CreateICmpSLT(s, b.getInt32(0), "isneg");
  // %r = select i1 %isneg, i32 0, i32 %s
  Value *r = b.CreateSelect(isNeg, b.getInt32(0), s, "r");
  // ret i32 %r
  b.CreateRet(r);

  verifyFunction(*fn, &errs());
  // Print the module as text.
  mod.print(outs(), nullptr);
}
