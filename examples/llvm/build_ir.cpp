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

  Type *i32 = b.getInt32Ty();
  auto *fnTy = FunctionType::get(i32, {i32, i32}, /*isVarArg=*/false);
  Function *fn =
      Function::Create(fnTy, Function::ExternalLinkage, "sum_relu", mod);

  BasicBlock *entry = BasicBlock::Create(ctx, "entry", fn);
  b.SetInsertPoint(entry);
  Value *s = b.CreateAdd(fn->getArg(0), fn->getArg(1), "s");
  Value *isNeg = b.CreateICmpSLT(s, b.getInt32(0), "isneg");
  Value *r = b.CreateSelect(isNeg, b.getInt32(0), s, "r");
  b.CreateRet(r);

  verifyFunction(*fn, &errs());
  mod.print(outs(), nullptr);
}
