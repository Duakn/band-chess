import ctypes as C, random, chess, time
from pathlib import Path
lib=C.CDLL(str(Path(__file__).parent/'build/chess.so'))
class Pos(C.Structure):_fields_=[('b',C.c_int8*128),('side',C.c_int8),('ep',C.c_int8),('castle',C.c_uint8),('half',C.c_uint8),('full',C.c_uint16)]
class Move(C.Structure):_fields_=[('f',C.c_uint8),('t',C.c_uint8),('p',C.c_uint8)]
lib.moves.argtypes=[C.POINTER(Pos),C.POINTER(Move)];lib.moves.restype=C.c_int
lib.apply.argtypes=[C.POINTER(Pos),Move];lib.choose_move.argtypes=[C.POINTER(Pos)];lib.choose_move.restype=Move
lib.position_hash.argtypes=[C.POINTER(Pos)];lib.position_hash.restype=C.c_uint32
lib.in_check.argtypes=[C.POINTER(Pos),C.c_int];lib.insufficient.argtypes=[C.POINTER(Pos)]
def sq(n):return (n//8)*16+n%8
def sq64(n):return (n//16)*8+n%16
def from_board(b):
 p=Pos()
 for n,v in b.piece_map().items():p.b[sq(n)]=v.piece_type*(1 if v.color else -1)
 p.side=1 if b.turn else -1;p.ep=sq(b.ep_square) if b.ep_square is not None else -1
 p.castle=sum(mask for color,qs,mask in [(1,0,1),(1,1,2),(0,0,4),(0,1,8)] if (b.has_queenside_castling_rights(color) if qs else b.has_kingside_castling_rights(color)))
 p.half=min(255,b.halfmove_clock);p.full=b.fullmove_number;return p
def py(m):return chess.Move(sq64(m.f),sq64(m.t),promotion=m.p or None)
def native(b,p):
 mm=(Move*256)();n=lib.moves(C.byref(p),mm);out={py(m).uci():m for m in mm[:n]}
 expect={m.uci() for m in b.legal_moves};assert set(out)==expect,(b.fen(),set(out)-expect,expect-set(out))
 assert bool(lib.in_check(C.byref(p),p.side))==b.is_check()
 assert bool(lib.insufficient(C.byref(p)))==b.is_insufficient_material()
 return out
def compare(p,b):
 q=from_board(b);assert list(p.b)==list(q.b) and (p.side,p.ep,p.castle,p.half,p.full)==(q.side,q.ep,q.castle,q.half,q.full),(b.fen(),p.ep,q.ep)
rng=random.Random(622)
count=0
for _ in range(100):
 b=chess.Board();p=Pos();lib.position_init(C.byref(p));compare(p,b)
 for n in range(150):
  m=native(b,p);count+=1
  if not m:break
  u=rng.choice(list(m));lib.apply(C.byref(p),m[u]);b.push_uci(u);compare(p,b)
for fen in ['r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1','8/P7/8/3pP3/8/8/7p/4K2k w - d6 0 1','4r2k/8/8/3pP3/8/8/8/4K3 w - d6 0 1','7k/5Q2/6K1/8/8/8/8/8 b - - 0 1','7k/6Q1/6K1/8/8/8/8/8 b - - 0 1']:
 b=chess.Board(fen);p=from_board(b);m=native(b,p)
 for u,z in m.items():
  q=from_board(b);bb=b.copy();lib.apply(C.byref(q),z);bb.push_uci(u);compare(q,bb)
b=chess.Board();p=from_board(b);t=time.monotonic()
for i in range(60):
 m=native(b,p)
 if not m:break
 n=lib.choose_move(C.byref(p));u=py(n).uci();assert u in m
 lib.apply(C.byref(p),n);b.push_uci(u);compare(p,b)
print('PASS:',count,'random positions + explicit castles, en passant, promotions, mate, stalemate;',i+1,'AI plies',round(time.monotonic()-t,2),'sec host')
