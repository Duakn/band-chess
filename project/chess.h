#ifndef DOT_CHESS_H
#define DOT_CHESS_H
#include <stdint.h>
enum { EMPTY=0, PAWN=1, KNIGHT=2, BISHOP=3, ROOK=4, QUEEN=5, KING=6 };
typedef struct { int8_t b[128]; int8_t side, ep; uint8_t castle, half; uint16_t full; } Pos;
typedef struct { uint8_t from,to,promo; } Move;
#define MAXMOVES 256
void position_init(Pos *p);
void pos_copy(Pos *d,const Pos *s);
int in_check(const Pos *p,int side);
int moves(const Pos *p,Move *out);
void apply(Pos *p, Move m);
int insufficient(const Pos *p);
uint32_t position_hash(const Pos *p);
Move choose_move(const Pos *p);
#endif
