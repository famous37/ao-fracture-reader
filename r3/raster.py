from multiprocessing import Pool
import fitz
def render(i):
 global d
 if 'd' not in globals():d=fitz.open('source.pdf')
 p=d[i-1]
 if i==1:
  p.get_pixmap(matrix=fitz.Matrix(5,5),annots=False).pil_save("site/pages/00001.webp",format="WEBP",lossless=True,method=4)
  return
 im=p.get_pixmap(matrix=fitz.Matrix(2.35,2.35),annots=False)
 im.pil_save(f'site/pages/{i:05}.webp',format='WEBP',quality=90 if i in (441,442,552) else 83,method=4 if i in (441,442,552) else 2)
with Pool(4) as pool:pool.map(render,range(1,1077),chunksize=4)
