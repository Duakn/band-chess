from pathlib import Path
import struct
from lupa import LuaRuntime
P=Path(__file__).parent
b=(P/'Chess-MiBand10Pro-3.201.026.face').read_bytes()
u=lambda o:struct.unpack_from('<I',b,o)[0]
files={}
for i in range(0x110,u(0x108),16):
 o=u(i+8);h=u(o);l=h>>24;n=h&0xffffff
 files[b[o+20:o+20+l].decode()]=b[o+20+l:o+20+l+n]
script=files['lua/main.lua'].decode()
for fw,expected in [('3.201.026',True),('3.201.016',False),('3.101.043',False),('3.201.026 release-keys',True)]:
 lua=LuaRuntime(unpack_returned_tuples=True)
 lua.globals().firmware_value=fw
 lua.execute("""
 commands={};memory={};clicked=nil;timer=nil;SCRIPT_PATH="/watchface/lua/"
 os.execute=function(cmd)
   commands[#commands+1]=cmd
   if cmd:find("getprop",1,true) then memory["/tmp/dotchess_fw"]=firmware_value
   elseif cmd:find("lsmod",1,true) then memory["/tmp/dotchess_modules"]=""
   elseif cmd:find("insmod",1,true) then memory["/tmp/dotchess_load"]=""
   elseif cmd:find("dmesg",1,true) then memory["/tmp/dotchess_log"]="[com.dot.bandchess] registered 0; launcher 0" end
   return 0
 end
 io.open=function(path,mode)
   if mode=="r" or mode=="rb" then
     local content=memory[path] or (path:find("/watchface/lua/",1,true) and "assetbytes")
     if not content then return nil end
     return {read=function()return content end,close=function()end}
   end
   return {write=function(_,v)memory[path]=v;return true end,close=function()end}
 end
 function obj(settings)
   local o={}
   o.set=function(_,x) if x.text then last_text=x.text end end
   o.clear_flag=function()end;o.add_flag=function()end
   o.Image=function()return obj()end
   o.onClicked=function(_,f)clicked=f end
   return o
 end
 local lv={HOR_RES=function()return 336 end,VER_RES=function()return 480 end,
 OPA=function(p)return p end,FLAG={SCROLLABLE=16,CLICKABLE=2,EVENT_BUBBLE=4},
 ALIGN={TOP_MID=2,CENTER=9},TEXT_ALIGN={CENTER=2},Object=function()return obj()end,
 Label=function()return obj()end,Font=function()return 0 end,
 Timer=function(x)timer=x.cb;return {pause=function()end} end}
 require=function(n)assert(n=="lvgl");return lv end
 """)
 lua.execute(script)
 assert bool(lua.globals().clicked)==expected,(fw,expected)
 if expected:
  lua.eval("clicked")()
  commands=[x for x in lua.globals().commands.values()]
  assert any("insmod /data/com.dot.bandchess.elf dotchess" in x for x in commands)
  assert not any("rmmod" in x or "rm " in x for x in commands)
  for n in files:
   if n.endswith('.png') and n not in ('lua/chess_icon.png','lua/chess_logo.png'):
    assert lua.globals().memory["/data/com.dot.bandchess_art/"+n[4:]]=="assetbytes"
  lua.eval("timer")();assert lua.globals().last_text=="Installed!\nSettings > Manage apps"
 else:
  assert not any('insmod' in x for x in lua.globals().commands.values())
print('PASS Lua installer: exact firmware allowlist, asset copies, module loading, registration status, no unload')
