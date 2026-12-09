import torch


class CheckAdd(torch.nn.Module):
    def forward(self, a, b):
        return torch.relu(a + b)


model = CheckAdd()
a = torch.zeros(1, 128, dtype=torch.float64)
b = torch.zeros(1, 128, dtype=torch.float64)
print(model(a, b).shape)
