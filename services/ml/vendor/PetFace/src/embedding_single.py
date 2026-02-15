import torch
from torch import nn
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms
from .backbones import get_model
from .backbones.resnet import r50
import numpy as np
import os

def load_image(image_path):
    # Define the image transformations
    transform = transforms.Compose([
        transforms.Resize((224, 224)),  # Resize to the input size expected by the model
        transforms.ToTensor(),
        transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225))  # Normalize to [-1, 1]
    ])
    
    #if str, load image from path
    if isinstance(image_path, str):
        image = Image.open(image_path).convert('RGB')
    elif isinstance(image_path, np.ndarray):
        image = Image.fromarray(image_path)
    else:  
        raise ValueError("image_path must be a string or numpy array")

    # Apply transformations
    image = transform(image)
    # Add a batch dimension
    image = image.unsqueeze(0)
    return image

def compute_embedding(weights, image_path, output_path=None, network=None):
    device = 'cuda' if torch.cuda.is_available() else 'cpu'

    # Load the model
    if network is not None:
        arcface = get_model(network, dropout=0.0, fp16=False, num_features=512)
    else:
        arcface = r50()
    arcface.load_state_dict(torch.load(weights, map_location='cpu')['state_dict_backbone'])
    arcface = arcface.to(device)
    arcface.eval()

    # Load and preprocess the image
    image = load_image(image_path).to(device)

    # Get the embedding
    with torch.no_grad():
        embedding = F.normalize(arcface(image)).cpu().numpy()

    if output_path is not None: 
        # Save the embedding to a .npy file
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        np.save(output_path, embedding)

    return embedding

def main(args):
    embedding_file_path = compute_embedding(args.weight, args.image_path, args.output, args.network)
    print(f"Embedding saved to: {embedding_file_path}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('-w', dest="weight", type=str, required=True)
    parser.add_argument('-i', dest="image_path", type=str, required=True)
    parser.add_argument('-o', dest="output", type=str, required=True)
    parser.add_argument("--network", type=str, default=None)
    main(parser.parse_args())
