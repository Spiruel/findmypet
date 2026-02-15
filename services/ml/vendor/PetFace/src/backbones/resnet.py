import torch
from torch import nn
from torchvision.models import resnet50, resnet101


def r50(n_classes=512):
    model = resnet50(weights=None)
    model.fc = nn.Sequential(nn.Linear(model.fc.in_features, n_classes), nn.BatchNorm1d(n_classes))
    return model


def r101(n_classes=512):
    model = resnet101(weights=None)
    model.fc = nn.Sequential(nn.Linear(model.fc.in_features, n_classes), nn.BatchNorm1d(n_classes))
    return model