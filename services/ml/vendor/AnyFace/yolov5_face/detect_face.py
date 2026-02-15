# -*- coding: UTF-8 -*-
import argparse
from pathlib import Path
import sys
import os
import numpy as np
import cv2
import torch
import copy

FILE = Path(__file__).resolve()
ROOT = FILE.parents[0]  # YOLOv5 root directory
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))  # add ROOT to PATH
ROOT = Path(os.path.relpath(ROOT, Path.cwd()))  # relative

from models.experimental import attempt_load
from utils.datasets import letterbox, img_formats, vid_formats, LoadImages, LoadStreams
from utils.general import check_img_size, non_max_suppression_face, scale_coords
from utils.torch_utils import select_device

def load_model(weights, device):
    model = attempt_load(weights, map_location=device)  # load FP32 model
    return model

def scale_coords_landmarks(img1_shape, coords, img0_shape, ratio_pad=None):
    # Rescale coords (xyxy) from img1_shape to img0_shape
    if ratio_pad is None:  # calculate from img0_shape
        gain = min(img1_shape[0] / img0_shape[0], img1_shape[1] / img0_shape[1])  # gain  = old / new
        pad = (img1_shape[1] - img0_shape[1] * gain) / 2, (img1_shape[0] - img0_shape[0] * gain) / 2  # wh padding
    else:
        gain = ratio_pad[0][0]
        pad = ratio_pad[1]

    coords[:, [0, 2, 4, 6, 8]] -= pad[0]  # x padding
    coords[:, [1, 3, 5, 7, 9]] -= pad[1]  # y padding
    coords[:, :10] /= gain
    coords[:, 0].clamp_(0, img0_shape[1])  # x1
    coords[:, 1].clamp_(0, img0_shape[0])  # y1
    coords[:, 2].clamp_(0, img0_shape[1])  # x2
    coords[:, 3].clamp_(0, img0_shape[0])  # y2
    coords[:, 4].clamp_(0, img0_shape[1])  # x3
    coords[:, 5].clamp_(0, img0_shape[0])  # y3
    coords[:, 6].clamp_(0, img0_shape[1])  # x4
    coords[:, 7].clamp_(0, img0_shape[0])  # y4
    coords[:, 8].clamp_(0, img0_shape[1])  # x5
    coords[:, 9].clamp_(0, img0_shape[0])  # y5
    return coords

def show_results(img, xyxy, conf, landmarks, class_num):
    h,w,c = img.shape
    tl = 1 or round(0.02 * (h + w) / 2) + 1  # line/font thickness
    x1 = int(xyxy[0])
    y1 = int(xyxy[1])
    x2 = int(xyxy[2])
    y2 = int(xyxy[3])
    img = img.copy()
    
    cv2.rectangle(img, (x1,y1), (x2, y2), (0,255,0), thickness=tl, lineType=cv2.LINE_AA)

    clors = [(255,0,0),(0,255,0),(0,0,255),(255,255,0),(0,255,255)]

    for i in range(5):
        point_x = int(landmarks[2 * i])
        point_y = int(landmarks[2 * i + 1])
        cv2.circle(img, (point_x, point_y), tl+1, clors[i], -1)

    tf = max(tl - 1, 1)  # font thickness
    label = str(conf)[:5]
    cv2.putText(img, label, (x1, y1 - 2), 0, tl / 3, [225, 255, 255], thickness=tf, lineType=cv2.LINE_AA)
    return img

def detect_faces_and_landmarks(weights, source, img_size=640, conf_thres=0.2, iou_thres=0.5, input_image=None):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = load_model(weights, device)
    imgsz = (img_size, img_size)

    # Process either input_image or source file
    if input_image is not None:
        # If input is already an image array
        im0s = input_image
        if len(im0s.shape) == 4:
            orgimg = np.squeeze(im0s.transpose(0, 2, 3, 1), axis=0)
        else:
            orgimg = im0s.copy()
        
        # Convert BGR to RGB if needed
        if len(orgimg.shape) == 3 and orgimg.shape[2] == 3:
            orgimg = cv2.cvtColor(orgimg, cv2.COLOR_BGR2RGB)
            
        img0 = copy.deepcopy(orgimg)
        h0, w0 = orgimg.shape[:2]  # orig hw
        r = img_size / max(h0, w0)  # resize image to img_size
        
        if r != 1:  # always resize down, only resize up if training with augmentation
            interp = cv2.INTER_AREA if r < 1 else cv2.INTER_LINEAR
            img0 = cv2.resize(img0, (int(w0 * r), int(h0 * r)), interpolation=interp)

        imgsz = check_img_size(img_size, s=model.stride.max())  # check img_size
        img = letterbox(img0, new_shape=imgsz)[0]
        img = img.transpose(2, 0, 1).copy()

        # Convert to tensor
        img = torch.from_numpy(img).to(device)
        img = img.float()  # uint8 to fp16/32
        img /= 255.0  # 0 - 255 to 0.0 - 1.0
        if img.ndimension() == 3:
            img = img.unsqueeze(0)

        # Inference
        pred = model(img)[0]
        
        # Apply NMS
        pred = non_max_suppression_face(pred, conf_thres, iou_thres)
        print(len(pred[0]), 'face' if len(pred[0]) == 1 else 'faces')

        all_detections = []
        # Process detections
        for det in pred:  # detections per image
            if len(det):
                # Rescale boxes from img_size to im0 size
                det[:, :4] = scale_coords(img.shape[2:], det[:, :4], im0s.shape).round()
                det[:, 5:15] = scale_coords_landmarks(img.shape[2:], det[:, 5:15], im0s.shape).round()

                image_detections = []
                for j in range(det.size()[0]):
                    xyxy = det[j, :4].view(-1).tolist()
                    conf = det[j, 4].cpu().numpy()
                    landmarks = det[j, 5:15].view(-1).tolist()
                    class_num = det[j, 15].cpu().numpy()
                    
                    im0s = show_results(im0s, xyxy, conf, landmarks, class_num)

                    image_detections.append({
                        'bbox': xyxy,
                        'confidence': conf,
                        'landmarks': landmarks,
                        'class_num': class_num
                    })

                all_detections.append({
                    'images': im0s,
                    'detections': image_detections
                })

        return all_detections

    else:
        # Original file-based processing
        dataset = LoadImages(source, img_size=imgsz)
        all_detections = []
        
        for path, im, im0s, _ in dataset:
            if len(im.shape) == 4:
                orgimg = np.squeeze(im.transpose(0, 2, 3, 1), axis=0)
            else:
                orgimg = im.transpose(1, 2, 0)
            
            orgimg = cv2.cvtColor(orgimg, cv2.COLOR_BGR2RGB)
            img0 = copy.deepcopy(orgimg)
            h0, w0 = orgimg.shape[:2]  # orig hw
            r = img_size / max(h0, w0)  # resize image to img_size
            if r != 1:  # always resize down, only resize up if training with augmentation
                interp = cv2.INTER_AREA if r < 1 else cv2.INTER_LINEAR
                img0 = cv2.resize(img0, (int(w0 * r), int(h0 * r)), interpolation=interp)

            imgsz = check_img_size(img_size, s=model.stride.max())  # check img_size

            img = letterbox(img0, new_shape=imgsz)[0]
            img = img.transpose(2, 0, 1).copy()

            img = torch.from_numpy(img).to(device)
            img = img.float()  # uint8 to fp16/32
            img /= 255.0  # 0 - 255 to 0.0 - 1.0
            if img.ndimension() == 3:
                img = img.unsqueeze(0)

            # Inference
            pred = model(img)[0]
            
            # Apply NMS
            pred = non_max_suppression_face(pred, conf_thres, iou_thres)
            print(len(pred[0]), 'face' if len(pred[0]) == 1 else 'faces')

            # Process detections
            for det in pred:  # detections per image
                p, im0, frame = path, im0s.copy(), getattr(dataset, 'frame', 0)

                if len(det):
                    # Rescale boxes from img_size to im0 size
                    det[:, :4] = scale_coords(img.shape[2:], det[:, :4], im0.shape).round()
                    det[:, 5:15] = scale_coords_landmarks(img.shape[2:], det[:, 5:15], im0.shape).round()

                    image_detections = []
                    for j in range(det.size()[0]):
                        xyxy = det[j, :4].view(-1).tolist()
                        conf = det[j, 4].cpu().numpy()
                        landmarks = det[j, 5:15].view(-1).tolist()
                        class_num = det[j, 15].cpu().numpy()
                        
                        im0 = show_results(im0, xyxy, conf, landmarks, class_num)
                        # import matplotlib.pyplot as plt
                        # plt.imshow(im0)
                        # plt.show()

                        image_detections.append({
                            'bbox': xyxy,
                            'confidence': conf,
                            'landmarks': landmarks,
                            'class_num': class_num
                        })

                    all_detections.append({
                        'images': im0,
                        'detections': image_detections
                    })

        return all_detections

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--weights', type=str, default='runs/train/exp5/weights/last.pt', help='model.pt path(s)')
    parser.add_argument('--source', type=str, default='0', help='source')  # file/folder, 0 for webcam
    parser.add_argument('--img-size', type=int, default=640, help='inference size (pixels)')
    args = parser.parse_args()

    landmarks = detect_faces_and_landmarks(args.weights, args.source, args.img_size)
    print("Detected landmarks:", landmarks)

if __name__ == '__main__':
    main()
