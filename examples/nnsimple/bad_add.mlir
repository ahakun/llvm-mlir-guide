func.func @bad(%a: !nnsimple.tensor<f32, [4], NCHW>,
               %b: !nnsimple.tensor<f32, [8], NCHW>)
    -> !nnsimple.tensor<f32, [4], NCHW> {
  %0 = nnsimple.add %a, %b : (!nnsimple.tensor<f32, [4], NCHW>, !nnsimple.tensor<f32, [8], NCHW>) -> !nnsimple.tensor<f32, [4], NCHW>
  return %0 : !nnsimple.tensor<f32, [4], NCHW>
}
