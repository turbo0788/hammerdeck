#!/usr/bin/env python3
"""Cut-out masks for the forge emblem (forge.py), from source/wallpaper-forge.jpg:

  source/forge-anvil-mask.png    the anvil with its HAMMERDECK lettering (the dark
                                 grey metal inside a rough outline; the background is red)
  source/forge-hammer-mask.png   the hammer and the bottom of its arm (GrabCut inside a
                                 rough outline; the smoke and girders behind it are grey
                                 too, so colour alone can't separate them)

Run once after changing the wallpaper artwork; forge.py only reads the masks.
    python3 branding/make_forge_masks.py     (needs numpy, opencv-python-headless)
"""
import os
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source")


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def largest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    return (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8) * 255


def anvil(im):
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
    s, v = hsv[..., 1] / 255, hsv[..., 2] / 255
    r, g = im[..., 2].astype(np.float32), im[..., 1].astype(np.float32)
    metal = (((s < 0.42) & (v > 0.10)) | ((s < 0.55) & (v > 0.45) & (g > 0.45 * r))).astype(np.uint8) * 255
    allow = np.zeros(metal.shape, np.uint8)
    cv2.fillPoly(allow, [np.array([(388, 512), (660, 494), (2075, 494), (2075, 580), (1700, 690),
                                   (1680, 830), (1772, 1000), (1772, 1152), (868, 1152), (868, 1000),
                                   (960, 830), (930, 700), (680, 660), (388, 534)], np.int32)], 255)
    cv2.rectangle(allow, (600, 630), (1960, 820), 255, -1)          # the lettering
    m = largest(cv2.morphologyEx(cv2.bitwise_and(metal, allow), cv2.MORPH_CLOSE, disk(12)))
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = np.zeros_like(m)
    cv2.drawContours(m, cnts, -1, 255, -1)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, disk(9))


def hammer(im):
    x0, y0, x1, y1 = 980, 0, 1640, 500
    c = im[y0:y1, x0:x1].copy()
    P = lambda pts: np.array([(x - x0, y - y0) for x, y in pts], np.int32)
    outer = P([(1035, 320), (1085, 100), (1150, 66), (1322, 56), (1325, 0), (1565, 0), (1560, 255),
               (1585, 300), (1590, 445), (1500, 492), (1100, 488), (1035, 425)])
    inner = P([(1105, 300), (1140, 135), (1290, 115), (1395, 110), (1400, 30), (1480, 30), (1500, 280),
               (1535, 330), (1530, 420), (1160, 430)])
    mask = np.full(c.shape[:2], cv2.GC_BGD, np.uint8)
    cv2.fillPoly(mask, [outer], cv2.GC_PR_BGD)
    pr = cv2.erode((mask == cv2.GC_PR_BGD).astype(np.uint8), np.ones((25, 25), np.uint8))
    mask[pr > 0] = cv2.GC_PR_FGD
    cv2.fillPoly(mask, [inner], cv2.GC_FGD)
    # smoke and girders right of the arm, above the hammer's right-hand block
    cv2.fillPoly(mask, [P([(1522, 0), (1640, 0), (1640, 262), (1522, 262)])], cv2.GC_BGD)
    # and the strip between the right-hand piston and that block
    cv2.fillPoly(mask, [P([(1503, 40), (1522, 40), (1522, 262), (1480, 262), (1478, 200), (1490, 120)])],
                 cv2.GC_BGD)
    cv2.setRNGSeed(1)
    cv2.grabCut(c, mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 8, cv2.GC_INIT_WITH_MASK)
    m = np.isin(mask, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8) * 255
    m = largest(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
    full = np.zeros(im.shape[:2], np.uint8)
    full[y0:y1, x0:x1] = m
    return full


def main():
    im = cv2.imread(os.path.join(SRC, "wallpaper-forge.jpg"))
    cv2.imwrite(os.path.join(SRC, "forge-anvil-mask.png"), anvil(im))
    cv2.imwrite(os.path.join(SRC, "forge-hammer-mask.png"), hammer(im))
    print("wrote source/forge-anvil-mask.png, source/forge-hammer-mask.png")


if __name__ == "__main__":
    main()
