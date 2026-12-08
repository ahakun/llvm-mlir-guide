// RUN: mlir-opt --canonicalize %s | FileCheck %s

// CHECK-LABEL: func.func @f
// CHECK-NEXT:    %[[C5:.*]] = arith.constant 5 : i32
// CHECK-NEXT:    %[[R:.*]] = arith.muli %{{.*}}, %[[C5]] : i32
// CHECK-NEXT:    return %[[R]]
// BAD: arith.addi
func.func @f(%x: i32) -> i32 {
  %c2 = arith.constant 2 : i32
  %c3 = arith.constant 3 : i32
  %five = arith.addi %c2, %c3 : i32
  %zero = arith.constant 0 : i32
  %y = arith.addi %x, %zero : i32
  %r = arith.muli %y, %five : i32
  return %r : i32
}
