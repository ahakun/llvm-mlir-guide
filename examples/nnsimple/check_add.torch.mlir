module {
  func.func @check_add(%arg0: !torch.vtensor<[1,128],f64>, %arg1: !torch.vtensor<[1,128],f64>) -> !torch.vtensor<[1,128],f64> {
    %int1 = torch.constant.int 1
    %0 = torch.aten.add.Tensor %arg0, %arg1, %int1 : !torch.vtensor<[1,128],f64>, !torch.vtensor<[1,128],f64>, !torch.int -> !torch.vtensor<[1,128],f64>
    %1 = torch.aten.relu %0 : !torch.vtensor<[1,128],f64> -> !torch.vtensor<[1,128],f64>
    return %1 : !torch.vtensor<[1,128],f64>
  }
}
