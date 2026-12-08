func.func @f(%x: i32) -> i32 {
  %c2 = arith.constant 2 : i32
  %c3 = arith.constant 3 : i32
  %five = arith.addi %c2, %c3 : i32
  %zero = arith.constant 0 : i32
  %y = arith.addi %x, %zero : i32
  %r = arith.muli %y, %five : i32
  return %r : i32
}
