func.func @sum_relu(%a: i32, %b: i32) -> i32 {
  %s = arith.addi %a, %b : i32
  %zero = arith.constant 0 : i32
  %r = arith.maxsi %s, %zero : i32
  return %r : i32
}
