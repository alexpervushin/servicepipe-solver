import torch

# Use last CUDA, since `cuda:0` is always filled with tasks
if torch.cuda.is_available():
    device = torch.device("cuda", torch.cuda.device_count() - 1)
    torch.backends.cudnn.benchmark = True
else:
    device = torch.device("cpu")
