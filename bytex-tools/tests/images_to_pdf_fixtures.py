from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageCms
ROOT=Path(__file__).resolve().parent/'images-to-pdf/fixtures';ROOT.mkdir(parents=True,exist_ok=True)
font=ImageFont.load_default(size=18)
def labeled(w,h,label,mode='RGB'):
 im=Image.new(mode,(w,h),'white' if mode=='RGB' else (0,0,0,0));d=ImageDraw.Draw(im)
 for box,color in [((0,0,w//2,h//2),'red'),((w//2,0,w,h//2),'green'),((0,h//2,w//2,h),'blue'),((w//2,h//2,w,h),'yellow')]:d.rectangle(box,fill=color)
 d.rectangle((w//4,h//3,3*w//4,2*h//3),fill='white');d.text((w//4+3,h//3+3),label,fill='black',font=font)
 return im
labeled(320,180,'LANDSCAPE').save(ROOT/'landscape.jpg',quality=95,subsampling=0)
labeled(180,320,'PORTRAIT').save(ROOT/'portrait.png')
labeled(220,220,'SQUARE').save(ROOT/'square.webp',lossless=True)
base=labeled(240,160,'EXIF')
base.save(ROOT/'dpi-300.jpg',quality=95,subsampling=0,dpi=(300,300))
for orientation in range(1,9):
 exif=Image.Exif();exif[274]=orientation;exif[270]='KEEP ENCODED JPEG TEST'
 base.save(ROOT/f'exif-{orientation}.jpg',quality=95,subsampling=0,exif=exif)
rgba=Image.new('RGBA',(160,120),(0,0,0,0));d=ImageDraw.Draw(rgba);d.rectangle((20,20,65,100),fill=(255,0,0,255));d.rectangle((90,20,135,100),fill=(0,0,255,128))
rgba.save(ROOT/'transparent.png');rgba.save(ROOT/'transparent.webp',lossless=True)
Image.new('RGB',(1,1),(255,0,255)).save(ROOT/'tiny.png')
Image.new('RGB',(3000,2000),(10,160,220)).save(ROOT/'large.png')
Image.new('RGB',(12000,10),(140,20,210)).save(ROOT/'wide.png')
Image.new('RGB',(12001,1),'red').save(ROOT/'over-edge.png')
# A dimensional preflight fixture intentionally uses an undersized IDAT; it must reject before decoding.
import struct,zlib
small=(ROOT/'tiny.png').read_bytes();payload=struct.pack('>IIBBBBB',6000,4001,8,2,0,0,0);chunk=struct.pack('>I',13)+b'IHDR'+payload+struct.pack('>I',zlib.crc32(b'IHDR'+payload)&0xffffffff)
(ROOT/'over-pixels.png').write_bytes(small[:8]+chunk+small[33:])
a=labeled(80,60,'A');b=labeled(80,60,'B');a.save(ROOT/'animated.webp',save_all=True,append_images=[b],duration=100,loop=0,lossless=True);a.save(ROOT/'animated.png',save_all=True,append_images=[b],duration=100,loop=0)
a.save(ROOT/'unsupported.bmp');a.save(ROOT/'unsupported.gif',save_all=True,append_images=[b],duration=100,loop=0)
(ROOT/'invalid.jpg').write_bytes(b'not an image');(ROOT/'corrupt.png').write_bytes(b'\x89PNG\r\n\x1a\n'+bytes(20))
(ROOT/'misleading.dat').write_bytes((ROOT/'landscape.jpg').read_bytes())
base.convert('CMYK').save(ROOT/'cmyk.jpg',quality=95)
profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes();base.save(ROOT/'profiled.jpg',quality=95,icc_profile=profile);base.save(ROOT/'profiled.png',icc_profile=profile)
# PNG and WebP EXIF mirror/rotation, not only JPEG.
exif=Image.Exif();exif[274]=7;base.save(ROOT/'exif.png',exif=exif);base.save(ROOT/'exif.webp',lossless=True,exif=exif)
print(ROOT)
