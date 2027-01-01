from pathlib import Path
import struct,io,hashlib
from PIL import Image
P=Path(__file__).parent
base=(P.parent/'native_ttt.face').read_bytes()
u=lambda b,o:struct.unpack_from('<I',b,o)[0]
pack=lambda v:struct.pack('<I',v)
files={}
for p in (P/'art').glob('*.png'):files['lua/'+p.name]=p.read_bytes()
assets=sorted(x[4:] for x in files if x not in ('lua/chess_icon.png','lua/chess_logo.png'))
lua=(P/'main.lua').read_text().replace('__ASSETS__','{ '+', '.join('"'+x+'"' for x in assets)+' }')
files['lua/main.lua']=lua.encode()
files['lua/chess.elf']=(P/'build/chess.elf').read_bytes()
files['lua/license_m0tral.txt']=(P.parent/'MiWatchNativeApps/LICENSE').read_bytes()
# The EasyFace V4 file header, table, sentinel + 4-byte aligned resources.
# No existing app code or graphics are included from the template.
rows=sorted(files.items())
table_end=0x110+len(rows)*16
head=bytearray(base[:0x110])
head[0x28:0x68]=b'167299831'+b'\0'*(64-9)
title=b'Chess Installer'
head[0x68:0xa8]=title+b'\0'*(64-len(title))
for off,value in [(0xd8,len(rows)),(0xe4,table_end),(0xec,table_end),(0xf4,table_end),(0xfc,table_end),(0x108,table_end)]:
 struct.pack_into('<I',head,off,value)
table=bytearray();data=bytearray()
main_idx=[i for i,(n,_) in enumerate(rows) if n=='lua/main.lua'][0]
offset=table_end+16
for i,(name,blob) in enumerate(rows):
 n=name.encode('ascii');assert len(n)<256 and len(blob)<1<<24
 record=pack((len(n)<<24)|len(blob))+bytes(16)+n+blob
 table+=struct.pack('<4I',0x05000000+i,0,offset+len(data),len(record))
 data+=record;data+=bytes((-len(data))%4)
end=offset+len(data)
struct.pack_into('<I',head,0x20,end);struct.pack_into('<I',head,0xac,end)
sentinel=struct.pack('<4I',0x05000000+main_idx,0,0,0)
# stock tail descriptor holds a full-size BGRA image
preview=Image.open(P/'Chess-preview.png').convert('RGBA')
tail=struct.pack('<IHHI',0,336,480,336*480*4)+preview.tobytes('raw','BGRA')
result=bytes(head+table+sentinel+data)+tail
out=P/'Chess-MiBand10Pro-3.201.026.face';out.write_bytes(result)
# strict independent extraction & roundtrip
b=out.read_bytes()
assert b[:4]==b'\x5a\xa5\x34\x12' and u(b,0x20)==u(b,0xac)==len(b)-645132
assert u(b,0xd8)==len(rows) and u(b,0x108)==table_end
parsed={}
for j in range(0x110,table_end,16):
 off=u(b,j+8);size=u(b,j+12);h=u(b,off);l=h>>24;n=h&0xffffff
 assert size==20+l+n and b[off+4:off+20]==bytes(16) and off%4==0
 name=b[off+20:off+20+l].decode();parsed[name]=b[off+20+l:off+size]
assert parsed==files and parsed['lua/chess.elf'][:4]==b'\x7fELF'
for k,v in parsed.items():
 if k.endswith('.png'):
  im=Image.open(io.BytesIO(v));im.verify()
assert u(b,table_end)==0x05000000+main_idx
print(out.name,len(b),'bytes',len(parsed),'files',hashlib.sha256(b).hexdigest())
