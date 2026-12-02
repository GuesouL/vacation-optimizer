from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
def load(fontfile, wght=None):
    f=TTFont(fontfile)
    if 'fvar' in f and wght:
        from fontTools.varLib.instancer import instantiateVariableFont
        f=instantiateVariableFont(f,{"wght":wght})
    return f
def text_path(f, text, size, x0=0, y0=0):
    gs=f.getGlyphSet(); cmap=f.getBestCmap(); upm=f['head'].unitsPerEm; s=size/upm
    out=[]; x=x0
    for ch in text:
        g=cmap[ord(ch)]; pen=SVGPathPen(gs)
        gs[g].draw(TransformPen(pen,(s,0,0,-s,x,y0)))
        out.append(pen.getCommands()); x+=gs[g].width*s
    return out, x-x0
