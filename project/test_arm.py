from pathlib import Path
import struct,time
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import *
P=Path(__file__).parent
U=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
B=0x21000000; STACK=0x200f0000;STOP=0x23000000;NPC=0x22000000
for base,size in [(0x20000000,0x200000),(B,0x100000),(NPC,0x100000),(STOP,0x1000),(0x2c000000,0x900000)]:U.mem_map(base,size)
def w(a,v):U.mem_write(a,struct.pack('<I',v&0xffffffff))
def r(a):return struct.unpack('<I',U.mem_read(a,4))[0]
def s(a):
 b=bytearray()
 while len(b)<512:
  x=U.mem_read(a+len(b),1)[0]
  if not x:return b.decode()
  b.append(x)
 raise RuntimeError('bad str')
with (P/'build/chess.elf').open('rb') as f:
 e=ELFFile(f);symtab=e.get_section_by_name('.symtab')
 addrs={}
 for i,sec in enumerate(e.iter_sections()):
  if sec['sh_flags']&2:
   addrs[i]=B+sec['sh_addr']
   if sec['sh_type']!='SHT_NOBITS':U.mem_write(addrs[i],sec.data())
 def symaddr(sym):return addrs[sym['st_shndx']]+sym['st_value'] if isinstance(sym['st_shndx'],int) else sym['st_value']
 syms={x.name:symaddr(x) for x in symtab.iter_symbols() if x.name and isinstance(x['st_shndx'],int)}
 for sec in e.iter_sections():
  if sec['sh_type']!='SHT_REL':continue
  for rel in sec.iter_relocations():
   P0=addrs[sec['sh_info']]+rel['r_offset'];S=symaddr(symtab.get_symbol(rel['r_info_sym']));typ=rel['r_info_type']
   if typ in (2,38):w(P0,r(P0)+S)
   elif typ==10:
    h1,h2=struct.unpack('<HH',U.mem_read(P0,4));ss=(h1>>10)&1;j1=(h2>>13)&1;j2=(h2>>11)&1;i1=1^(j1^ss);i2=1^(j2^ss)
    A=(ss<<24)|(i1<<23)|(i2<<22)|((h1&0x3ff)<<12)|((h2&0x7ff)<<1)
    if ss:A-=1<<25
    off=((S&~1)+A-P0)&0x1ffffff
    ss=(off>>24)&1;i1=(off>>23)&1;i2=(off>>22)&1;j1=1^(i1^ss);j2=1^(i2^ss)
    U.mem_write(P0,struct.pack('<HH',(h1&0xf800)|(ss<<10)|((off>>12)&0x3ff),(h2&0xd000)|(j1<<13)|(j2<<11)|((off>>1)&0x7ff)))
   else:raise AssertionError(typ)
# simulated firmware LVGL and registration, not a replacement for real device.
objects={};timers={};handle=NPC+0x100;registered={};data={};logs=[]
def alloc(): 
 global handle
 h=handle;handle+=0x20;return h
defs={
 0x2C558560:'obj',0x2C5587A0:'image',0x2C558EE0:'size',0x2C5593B0:'align',
 0x2C557DD0:'src',0x2C557DF0:'event',0x2C559B38:'clear',0x2C557C98:'flag',
 0x2C5594B8:'style',0x2C5594A0:'style',0x2C558750:'style',0x2C5591C8:'style',0x2C557C40:'style',0x2C559470:'style',
 0x2C558070:'userdata',0x2C558208:'timer',0x2C558330:'delete',
 0x2C7AB19C:'lookup',0x2C48C3E4:'launcher',0x2C1BEAB8:'log',0x2C000100:'install'}
w(0x200B72E0,0x2C000101)
def hook(uc,addr,size,user):
 if addr==STOP:uc.emu_stop();return
 if addr not in defs:return
 name=defs[addr];regs=[uc.reg_read(x) for x in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
 a,b,c,d=regs;ret=0
 if name in ('obj','image'):
  ret=alloc();objects[ret]={'flags':0,'kind':name,'parent':a}
 elif name=='size':objects[a]['size']=(b,c)
 elif name=='align':objects[a]['xy']=(c,d)
 elif name=='src':
  path=s(b);assert path.startswith('/data/com.dot.bandchess_art/'),path
  assert (P/'art'/path.split('/')[-1]).exists(),path
  objects[a]['path']=path.split('/')[-1]
 elif name=='event':assert c==7;objects[a]['callback']=(b,d)
 elif name=='flag':objects[a]['flags']|=b
 elif name=='clear':objects[a]['flags']&=~b
 elif name=='userdata':ret=data[a]
 elif name=='timer':ret=alloc();timers[ret]=(a,b,c)
 elif name=='delete':assert a in timers;del timers[a]
 elif name=='lookup':ret=1 if registered else 0
 elif name=='install':
  assert c==1;registered['app']=a;registered['page']=r(b);assert s(r(a+8))=='com.dot.bandchess'
 elif name=='launcher':assert a==0xc8;registered['launcher']=True
 elif name=='log':logs.append(s(b))
 uc.reg_write(UC_ARM_REG_R0,ret);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
U.hook_add(UC_HOOK_CODE,hook)
def call(fn,*args):
 U.reg_write(UC_ARM_REG_SP,STACK);U.reg_write(UC_ARM_REG_LR,STOP|1)
 for i,reg in enumerate((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)):U.reg_write(reg,args[i] if i<len(args) else 0)
 U.emu_start(fn|1,STOP+2,count=30_000_000)
 assert U.reg_read(UC_ARM_REG_PC)==STOP,hex(U.reg_read(UC_ARM_REG_PC))
 return U.reg_read(UC_ARM_REG_R0)
def tick():
 (h,(fn,_,_)),=timers.items();call(fn,h)
def readgame():
 addr=syms['game'];raw=bytes(U.mem_read(addr,134));return raw[:128],struct.unpack('b',raw[128:129])[0]
def click(x,y):
 matches=[(h,o) for h,o in objects.items() if o.get('xy')==(x,y) and 'callback' in o and not(o['flags']&1)]
 assert len(matches)==1,(x,y,matches)
 _,o=matches[0];fn,v=o['callback'];ev=alloc();data[ev]=v;call(fn,ev)
def click_sq(f,r):click(8+f*40,72+(7-r)*40)
assert call(syms['module_initialize'])==0
tick();assert registered['launcher']
pg=registered['page'];parent=alloc();objects[parent]={'flags':0}
assert call(r(pg+0x4c),pg,parent,0)==0
assert len([o for o in objects.values() if o.get('size')==(40,40)])==64
a,side=readgame();assert side==1 and a[20]==1
click_sq(4,1);assert any(o.get('path')=='s07.png' for o in objects.values())
click_sq(4,3);a,side=readgame();assert side==-1 and a[52]==1 and a[20]==0
start=time.monotonic();tick();print('emulated CPU move wall seconds',round(time.monotonic()-start,2))
assert readgame()[1]==1
click(118,414);a,side=readgame();assert side==1 and a[20]==1 and a[52]==0
click(224,414);assert r(syms['two'])==1
# Fool's mate via real callbacks
for f,r0,t,r1 in [(5,1,5,2),(4,6,4,4),(6,1,6,3),(3,7,7,3)]:
 click_sq(f,r0);click_sq(t,r1)
assert r(syms['over'])==1 and any(o.get('path')=='st_winb.png' for o in objects.values())
assert call(r(pg+0x64),pg,parent,0)==0 and r(syms['root'])==0
print('PASS ARM: linked module registration, native 64-square UI, legal touch moves, CPU timer, undo, mode, mate, destruction; firmware routines mocked')
