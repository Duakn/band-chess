from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import hashlib
P=Path(__file__).parent; A=P/'art';A.mkdir(exist_ok=True)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
S=4
BG='#10191a'; CREAM='#e8dcbf'; DARK='#71938a'; ACC='#adce80'; WHITE='#fdf4df'; BLACK='#18262b'
def img(w,h,bg=None): return Image.new('RGBA',(w*S,h*S),bg or (0,0,0,0))
def fontat(size,b=False): return ImageFont.truetype(bold if b else font,size*S)
def centered(im,text,size,fill,b=False,y=None):
 d=ImageDraw.Draw(im);f=fontat(size,b)
 d.text((im.width/2,im.height/2 if y is None else y*S),text,font=f,fill=fill,anchor='mm')
def save(im,n): im.resize((im.width//S,im.height//S),Image.Resampling.LANCZOS).save(A/(n+'.png'),optimize=True)
def piece(im,p,cx,cy,size=34):
 if not p:return
 # silhouette of standard king, queen, rook, bishop, knight, pawn
 glyph='♟♞♝♜♛♚'[abs(p)-1]
 d=ImageDraw.Draw(im);f=fontat(size)
 # white silhouettes dark outlined; black pieces light edged
 fill=WHITE if p>0 else BLACK; edge='#263737' if p>0 else '#c9d7bc'
 d.text((cx*S,cy*S),glyph,font=f,fill=fill,stroke_width=S,stroke_fill=edge,anchor='mm')
for group,col in [('l',CREAM),('d',DARK),('s','#e5bf62'),('h','#a5cd7f')]:
 for p in range(-6,7):
  im=img(40,40,col);d=ImageDraw.Draw(im)
  if group=='s':d.rectangle((1*S,1*S,39*S-1,39*S-1),outline='#fff4ba',width=2*S)
  if group=='h':
   if p:d.rectangle((1*S,1*S,39*S-1,39*S-1),outline='#427451',width=2*S)
   else:d.ellipse((15*S,15*S,25*S,25*S),fill='#467154')
  piece(im,p,20,18.5)
  save(im,group+str(p+6).zfill(2))
for name,text in {'cpu':'CHESS  /  VS CPU','two':'CHESS  /  2 PLAYERS'}.items():
 im=img(320,32);centered(im,text,20,'#f8eccc',True);save(im,'head_'+name)
status={'white':('White to move',WHITE),'black':('Black to move',WHITE),'you':('Your move',ACC),'think':('Computer thinking…',ACC),'wcheck':('White in check!','#f1b36f'),'bcheck':('Black in check!','#f1b36f'),'winn':('White wins · checkmate',ACC),'winb':('Black wins · checkmate',ACC),'draw':('Draw',ACC),'stalemate':('Draw · stalemate',ACC),'promo':('Choose promotion',ACC),'new':('Tap NEW again to restart','#f1b36f'),'mode':('Tap MODE again to switch','#f1b36f')}
for k,(t,c) in status.items():
 im=img(320,27);centered(im,t,17,c,True);save(im,'st_'+k)
for k,t in [('new','NEW'),('undo','UNDO'),('mode','MODE')]:
 im=img(100,46);d=ImageDraw.Draw(im);d.rounded_rectangle((0,0,100*S-1,46*S-1),radius=11*S,fill='#263838',outline='#51685e',width=S);centered(im,t,18,WHITE,True);save(im,'btn_'+k)
for k,p in [('q',5),('r',4),('b',3),('n',2)]:
 im=img(76,46);d=ImageDraw.Draw(im);d.rounded_rectangle((0,0,76*S-1,46*S-1),radius=10*S,fill='#49665c');piece(im,p,38,21);save(im,'pr_'+k)
im=img(320,18);d=ImageDraw.Draw(im)
for i,t in enumerate('abcdefgh'):d.text(((i*40+20)*S,9*S),t,font=fontat(12,True),fill='#9db3aa',anchor='mm')
save(im,'files')
for name,sz in [('chess_icon',112),('chess_logo',136)]:
 im=img(sz,sz);d=ImageDraw.Draw(im);d.rounded_rectangle((0,0,sz*S-1,sz*S-1),radius=sz*S//4,fill='#263f35');d.rounded_rectangle((sz*S//9,sz*S//9,sz*S*8//9,sz*S*8//9),radius=sz*S//7,fill='#94ae79');piece(im,2,sz/2,sz*0.47,sz*0.8);save(im,name)
# preview of real native game for documentation & installer thumbnail
def draw_preview():
 im=Image.new('RGBA',(336,480),BG)
 def paste(n,x,y): 
  a=Image.open(A/(n+'.png'));im.alpha_composite(a,(x,y))
 paste('head_cpu',8,10);paste('st_you',8,43)
 line=[4,2,3,5,6,3,2,4]
 for r in range(8):
  for f in range(8):
   p=-line[f] if r==0 else -1 if r==1 else 1 if r==6 else line[f] if r==7 else 0
   paste(('l' if (r+f)%2==0 else 'd')+str(p+6).zfill(2),8+f*40,72+r*40)
 paste('files',8,392)
 for i,n in enumerate(['new','undo','mode']):paste('btn_'+n,12+i*106,414)
 return im
draw_preview().save(P/'Chess-preview.png')
# all immutable native asset paths
names=[x.stem for x in sorted(A.glob('*.png')) if x.stem not in ('chess_icon','chess_logo')]
with (P/'assets.h').open('w') as f:
 f.write('#define ART "/data/com.dot.bandchess_art/"\n')
 f.write('static const char cells[4][13][50] = {\n')
 for k in 'ldsh':
  f.write('{'+','.join('ART "'+k+str(p).zfill(2)+'.png"' for p in range(13))+'},\n')
 f.write('};\n')
 for n in names:
  if not (len(n)==3 and n[0] in 'ldsh' and n[1:].isdigit()):f.write('#define A_'+n.upper()+' ART "'+n+'.png"\n')
