"""Builds the carousel / project-overview thumbnails in one unified style.

Style: monochrome, one light-grey backdrop (#e6e6e5), subject centred in a fixed box.
  * "plate" subjects (renders/screens/photos) are cropped to the box and given a soft shadow
  * "object" subjects (cut-outs on grey) are trimmed to their bounding box and scaled into the box

Outputs
  images/carousel/N.jpg       portrait tiles (1120x2000) for the start page carousel
  images/carousel/wide/N.jpg  landscape tiles (2560x1440) for projects.html

Run from the repo root:  python3 tools/make_carousel.py
Sources are the project images plus tools/carousel-src/ (the hand-edited object shots).
"""
from PIL import Image, ImageFilter, ImageOps
import os

BG = (230, 230, 229)
Q = 88

# name: (kind, source, focal x, focal y) -- focal = point of the source kept centred when cropping
ITEMS = {
    1: ('plate',  'images/projects/project-1/gallery-2.jpg', 0.50, 0.55),
    2: ('object', 'tools/carousel-src/2.jpg'),
    3: ('plate',  'images/projects/project-3/160009.png', 0.45, 0.55),
    4: ('screen', 'tools/carousel-src/4.jpg'),
    5: ('plate',  'images/projects/project-5/1.png', 0.50, 0.55),
    6: ('object', 'tools/carousel-src/6.jpg'),
    7: ('object', 'images/projects/project-7/hero.jpg'),
    8: ('object', 'tools/carousel-src/8.jpg'),
}

VARIANTS = {
    # out dir, canvas, plate box, object box
    'portrait': ('images/carousel',      (1120, 2000), (880, 1320), (860, 1200)),
    'wide':     ('images/carousel/wide', (2560, 1440), (1900, 1069), (1650, 950)),
}


def mono(im):
    return ImageOps.grayscale(im.convert('RGB')).convert('RGB')


def tone(im):
    # one shared, gentle contrast curve so every subject has the same punch
    return ImageOps.autocontrast(im, cutoff=0.5).point(lambda v: int(255 * (v / 255) ** 0.95))


def cover(im, size, fx, fy):
    w, h = size
    s = max(w / im.width, h / im.height)
    r = im.resize((round(im.width * s) + 1, round(im.height * s) + 1), Image.LANCZOS)
    x = min(max(round(fx * r.width - w / 2), 0), r.width - w)
    y = min(max(round(fy * r.height - h / 2), 0), r.height - h)
    return r.crop((x, y, x + w, y + h))


def bbox_of_subject(im):
    g = ImageOps.grayscale(im)
    px = g.load()
    w, h = g.size
    samples = [px[x, y] for x in (4, w - 5) for y in (4, h - 5)]
    bg = sorted(samples)[len(samples) // 2]
    mask = g.point(lambda v: 255 if abs(v - bg) > 14 else 0).filter(ImageFilter.MedianFilter(5))
    box = mask.getbbox() or (0, 0, w, h)
    pad = round(0.03 * max(box[2] - box[0], box[3] - box[1]))
    box = (max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, w), min(box[3] + pad, h))
    return box, bg


def paste_center(canvas, im, shadow=False):
    x = (canvas.width - im.width) // 2
    y = (canvas.height - im.height) // 2
    if shadow:
        sh = Image.new('L', canvas.size, 0)
        sh.paste(Image.new('L', im.size, 255), (x, y + 18))
        sh = sh.filter(ImageFilter.GaussianBlur(28)).point(lambda v: int(v * 0.22))
        canvas.paste(Image.new('RGB', canvas.size, (60, 60, 60)), (0, 0), sh)
    canvas.paste(im, (x, y))


def build(n, item, canvas_size, plate_box, obj_box):
    kind, src = item[0], item[1]
    im = Image.open(src).convert('RGB')
    canvas = Image.new('RGB', canvas_size, BG)
    if kind == 'plate':
        fx, fy = item[2], item[3]
        plate = tone(mono(cover(im, plate_box, fx, fy)))
        paste_center(canvas, plate, shadow=True)
    elif kind == 'screen':
        # website screenshot: drop the dev-tools panel, keep the page, show it as a plate
        page = im.crop((0, 0, round(im.width * 0.655), im.height))
        s = min(plate_box[0] / page.width, plate_box[1] / page.height)
        page = page.resize((round(page.width * s), round(page.height * s)), Image.LANCZOS)
        paste_center(canvas, tone(mono(page)), shadow=True)
    else:
        box, bg = bbox_of_subject(im)
        crop = mono(im.crop(box))
        gain = BG[0] / max(bg, 1)
        crop = crop.point(lambda v: min(255, int(v * gain)))
        s = min(obj_box[0] / crop.width, obj_box[1] / crop.height)
        crop = crop.resize((round(crop.width * s), round(crop.height * s)), Image.LANCZOS)
        paste_center(canvas, crop)
    return canvas


def main():
    for name, (out, canvas_size, plate_box, obj_box) in VARIANTS.items():
        os.makedirs(out, exist_ok=True)
        for n, item in ITEMS.items():
            build(n, item, canvas_size, plate_box, obj_box).save(f'{out}/{n}.jpg', quality=Q, optimize=True)
            print(name, n)


if __name__ == '__main__':
    main()
