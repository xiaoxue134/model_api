#!/usr/bin/env python
# Simple script to test if torch is working
try:
    import torch
    print(f'PyTorch version: {torch.__version__}')
    print(f'CUDA available: {torch.cuda.is_available()}')
    print('Torch is working correctly!')
    
    # Test basic tensor operations
    x = torch.rand(5, 3)
    print(f'Random tensor:\n{x}')
    print('Basic tensor operations work fine!')
    
except ImportError as e:
    print(f'Torch import failed: {e}')
except Exception as e:
    print(f'Error occurred: {e}')