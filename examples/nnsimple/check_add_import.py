import torch
from torch_mlir import fx


class CheckAdd(torch.nn.Module):
    def forward(self, a, b):
        return torch.relu(a + b)


a = torch.zeros(1, 128, dtype=torch.float64)
b = torch.zeros(1, 128, dtype=torch.float64)

# PyTorch records the operations of forward as an FX graph.
print(torch.export.export(CheckAdd(), (a, b)).graph)

# torch-mlir imports the FX graph into the torch dialect of MLIR.
print(fx.export_and_import(CheckAdd(), a, b, output_type="torch", func_name="check_add"))
