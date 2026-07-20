from __future__ import annotations

import numpy as np
from typing import Any

try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except Exception:
    TORCH_AVAILABLE = False


class HippocampusSegmenter:
    """Minimal hippocampus segmentation wrapper used as Phase 3 starter.

    If PyTorch is available, this builds a tiny 3D conv model; otherwise
    falls back to a simple threshold-based mask.
    """

    def __init__(self, device: str | None = None) -> None:
        self.device = device or ("cuda" if TORCH_AVAILABLE and torch.cuda.is_available() else "cpu")
        if TORCH_AVAILABLE:
            self.model = nn.Sequential(
                nn.Conv3d(1, 8, kernel_size=3, padding=1),
                nn.ReLU(),
                nn.Conv3d(8, 1, kernel_size=3, padding=1),
                nn.Sigmoid(),
            )
            self.model.to(self.device)
        else:
            self.model = None

    def train(self, images: list[np.ndarray], masks: list[np.ndarray], epochs: int = 1) -> None:
        if not TORCH_AVAILABLE or self.model is None:
            # No-op for the numpy fallback
            return
        import torch.optim as optim

        optimizer = optim.Adam(self.model.parameters(), lr=1e-3)
        loss_fn = nn.BCELoss()
        self.model.train()
        for _ in range(epochs):
            for img, m in zip(images, masks):
                x = torch.from_numpy(img.astype(np.float32)).unsqueeze(0).unsqueeze(0).to(self.device)
                y = torch.from_numpy(m.astype(np.float32)).unsqueeze(0).unsqueeze(0).to(self.device)
                pred = self.model(x)
                loss = loss_fn(pred, y)
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()

    def predict(self, image: np.ndarray) -> np.ndarray:
        if TORCH_AVAILABLE and self.model is not None:
            self.model.eval()
            import torch

            with torch.no_grad():
                x = torch.from_numpy(image.astype(np.float32)).unsqueeze(0).unsqueeze(0).to(self.device)
                pred = self.model(x).squeeze().cpu().numpy()
            return (pred > 0.5).astype(np.uint8)
        # Fallback simple thresholding using Otsu-like heuristic
        thresh = np.percentile(image, 99) * 0.2
        return (image > thresh).astype(np.uint8)
