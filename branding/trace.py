import sys, re, numpy as np, vtracer
from PIL import Image, ImageFilter
src, box, out = sys.argv[1], tuple(map(int, sys.argv[2].split(','))), sys.argv[3]
SCALE = 6
im = Image.open(src).convert('RGB').crop(box)
im = im.resize((im.width*SCALE, im.height*SCALE), Image.LANCZOS).filter(ImageFilter.GaussianBlur(SCALE*float(sys.argv[4]) if len(sys.argv)>4 else SCALE*0.6))
a = np.asarray(im).astype(float)
pal = {'bg': (240,239,234), 'teal': (0x1B,0x4F,0x5F), 'brown': (0x8B,0x5E,0x3C), 'orange': (0xE8,0x86,0x38)}
names = list(pal); cols = np.array([pal[n] for n in names], float)
d = ((a[:,:,None,:]-cols[None,None])**2).sum(-1)
lab = d.argmin(-1)
fills = {'teal':'#1B4F5F','brown':'#8B5E3C','orange':'#E88638'}
paths = []
for i, n in enumerate(names):
    if n == 'bg': continue
    m = Image.fromarray(((lab == i)*255).astype('uint8')).filter(ImageFilter.MedianFilter(SCALE*3+1))
    inv = Image.eval(m, lambda v: 255 - v).convert('RGB')
    inv.save(f'mask-{n}.png')

    cfg = vtracer.Config.bw(); cfg.mode = 'spline'; cfg.filter_speckle = SCALE*6; cfg.corner_threshold = 90
    cfg.length_threshold = 8.0; cfg.splice_threshold = 45; cfg.path_precision = 2
    cfg.convert_file(f'mask-{n}.png', f'm-{n}.svg')
    body = open(f'm-{n}.svg').read()
    for p in re.findall(r'<path[^>]*/>', body):
        p = re.sub(r'fill="[^"]*"', f'fill="{fills[n]}"', p)
        paths.append(p)
W, H = im.size
open(out,'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">' + ''.join(paths) + '</svg>\n')
print(out, W, H, len(paths))
