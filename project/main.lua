-- Chess installer for Xiaomi Smart Band 10 Pro, Global 3.201.026 ONLY.
-- Loads a RAM-resident native module. No firmware replacement or unload.
local lv = require("lvgl")
local W,H=lv.HOR_RES(),lv.VER_RES()
local ROOT=SCRIPT_PATH or ""
local TAG="com.dot.bandchess"
local MOD="dotchess"
local dst="/data/"..TAG..".elf"
local art="/data/"..TAG.."_art/"
local function run(cmd)
 local rc=os.execute(cmd);return rc==0 or rc==true
end
local function firmware()
 run("getprop ro.build.version > /tmp/dotchess_fw")
 local f=io.open("/tmp/dotchess_fw","r")
 if not f then return "" end
 local s=f:read("*l") or "";f:close()
 return (s:match("^%s*([%d._]+)") or ""):gsub("_",".")
end
local fw=firmware()
local supported=(W==336 and H==480 and fw=="3.201.026")
local root=lv.Object(nil,{w=W,h=H,bg_color=0x10191A,bg_opa=lv.OPA(100),border_width=0,pad_all=0})
root:clear_flag(lv.FLAG.SCROLLABLE);root:clear_flag(lv.FLAG.CLICKABLE);root:add_flag(lv.FLAG.EVENT_BUBBLE)
local function font(size)
 local ok,f=pcall(lv.Font,"MiSans-Demibold",size,"normal");return ok and f or nil
end
local function top(y)
 return {type=lv.ALIGN.TOP_MID,x_ofs=0,y_ofs=y}
end
root:Image{src=ROOT.."chess_logo.png",align=top(46)}
lv.Label(root,{text="CHESS",text_color=0xF8ECCC,text_font=font(36),align=top(198)})
lv.Label(root,{text="Native app",text_color=0xADCE80,text_font=font(20),align=top(244)})
local status=lv.Label(root,{text=supported and "Play offline\nCPU or two players" or ("Unsupported firmware\n"..tostring(fw)),text_color=0xD1D9C9,text_font=font(19),w=296,text_align=lv.TEXT_ALIGN and lv.TEXT_ALIGN.CENTER or 2,align=top(285)})
local function say(s,c)status:set{text=s,text_color=c or 0xD1D9C9}end
local function copy(src,target)
 local a=io.open(src,"rb");if not a then return false end
 local b=io.open(target,"wb");if not b then a:close();return false end
 local data=a:read("*a");a:close()
 local ok=b:write(data);b:close();return ok~=nil
end
local function read(path)
 local f=io.open(path,"r");if not f then return "" end
 local s=f:read("*a") or "";f:close();return s
end
local loading=false
local btn
local assets = __ASSETS__
local function install()
 if loading or not supported then return end
 if not ROOT:match("^/[%w%._%-%/]+/$") then say("Invalid resource path",0xFF9D92);return end
 loading=true
 say("Installing...",0xADCE80)
 run("lsmod > /tmp/dotchess_modules")
 if read("/tmp/dotchess_modules"):find(MOD,1,true) then
    say("Already loaded.\nOpen app list.",0xADCE80);return
 end
 run("mkdir "..art)
 for _,n in ipairs(assets) do
    if not copy(ROOT..n,art..n) then loading=false;say("Asset copy failed",0xFF9D92);return end
 end
 if not copy(ROOT.."chess_icon.png","/data/"..TAG..".png") or not copy(ROOT.."chess.elf",dst) then
    loading=false;say("Module copy failed",0xFF9D92);return
 end
 if not run("insmod "..dst.." "..MOD.." > /tmp/dotchess_load") then
    loading=false;say("Load failed. Reboot\nand retry.",0xFF9D92);return
 end
 local t
 t=lv.Timer{period=1500,cb=function()
    t:pause()
    run("dmesg > /tmp/dotchess_log")
    local log=read("/tmp/dotchess_log")
    if log:find("["..TAG.."] registered 0",1,true) then
       say("Installed!\nSettings > Manage apps",0xADCE80)
    elseif log:find("["..TAG.."] ID occupied",1,true) or log:find("["..TAG.."] install failed",1,true) then
       say("Registration failed.\nRestart band.",0xFF9D92)
    else
       say("Module loaded.\nCheck Manage apps.",0xADCE80)
    end
 end}
end
if supported then
 btn=lv.Object(root,{w=240,h=65,radius=29,bg_color=0x8FAC75,bg_opa=lv.OPA(100),border_width=0,pad_all=0,align=top(374)})
 btn:clear_flag(lv.FLAG.SCROLLABLE);btn:add_flag(lv.FLAG.CLICKABLE);btn:add_flag(lv.FLAG.EVENT_BUBBLE)
 lv.Label(btn,{text="INSTALL",text_color=0x10191A,text_font=font(25),align=lv.ALIGN.CENTER})
 btn:onClicked(function()local ok=pcall(install);if not ok then loading=false;say("Installation error",0xFF9D92)end end)
end
