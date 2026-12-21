from multiprocessing import Pool
import fitz
def render(i):
 global d
 if 'd' not in globals():d=fitz.open('source.pdf')
 if i in [441,442,552]:return
 p=d[i-1]
 im=p.get_pixmap(matrix=fitz.Matrix(2.35,2.35),annots=False)
 im.pil_save(f'site/pages/{i:05}.webp',format='WEBP',quality=83,method=2)
with Pool(4) as pool:pool.map(render,range(1,1077),chunksize=4)
