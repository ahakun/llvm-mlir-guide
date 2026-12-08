func.func @twice(%x: !nnsimple.tensor<f32, [4], NCHW>) -> !nnsimple.tensor<f32, [4], NCHW> {
  %0 = nnsimple.relu %x : !nnsimple.tensor<f32, [4], NCHW> -> !nnsimple.tensor<f32, [4], NCHW>
  %1 = nnsimple.relu %0 : !nnsimple.tensor<f32, [4], NCHW> -> !nnsimple.tensor<f32, [4], NCHW>
  return %1 : !nnsimple.tensor<f32, [4], NCHW>
}
