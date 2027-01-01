#include "chess.h"
static int inside(int s){return s>=0 && s<128 && !(s&0x88);}
static int ab(int x){return x<0?-x:x;}
static const int8_t knight[8]={33,31,18,14,-14,-18,-31,-33};
static const int8_t step[8]={1,-1,16,-16,15,-15,17,-17};
void pos_copy(Pos *d,const Pos *s){
    for(int i=0;i<128;i++) d->b[i]=s->b[i];
    d->side=s->side;d->ep=s->ep;d->castle=s->castle;d->half=s->half;d->full=s->full;
}
void position_init(Pos *p){
    const int8_t row[8]={4,2,3,5,6,3,2,4};
    for(int i=0;i<128;i++)p->b[i]=0;
    for(int i=0;i<8;i++){p->b[i]=row[i];p->b[16+i]=PAWN;p->b[96+i]=-PAWN;p->b[112+i]=-row[i];}
    p->side=1;p->ep=-1;p->castle=15;p->half=0;p->full=1;
}
static int attacked(const Pos *p,int square,int side){
    int s=square-16*side-1;if(inside(s)&&p->b[s]==side*PAWN)return 1;
    s=square-16*side+1;if(inside(s)&&p->b[s]==side*PAWN)return 1;
    for(int i=0;i<8;i++){s=square+knight[i];if(inside(s)&&p->b[s]==side*KNIGHT)return 1;}
    for(int i=0;i<8;i++){
        int d=step[i], n=1;
        for(s=square+d;inside(s);s+=d,n++){
            int v=p->b[s];if(!v)continue;
            if(v==side*QUEEN || v==side*(i<4?ROOK:BISHOP) || (n==1&&v==side*KING))return 1;
            break;
        }
    }return 0;
}
int in_check(const Pos *p,int side){
    for(int r=0;r<8;r++)for(int f=0;f<8;f++){int s=r*16+f;if(p->b[s]==side*KING)return attacked(p,s,-side);}
    return 1;
}
static void rights(Pos*p,int s){
    if(s==0)p->castle&=~2u;
    if(s==7)p->castle&=~1u;
    if(s==112)p->castle&=~8u;
    if(s==119)p->castle&=~4u;
}
void apply(Pos *p,Move m){
    int a=m.from,b=m.to,side=p->side,v=p->b[a],cap=p->b[b],old_ep=p->ep;
    p->ep=-1;
    if(ab(v)==PAWN&&b==old_ep&&!cap&&(a&7)!=(b&7)){p->b[b-16*side]=0;cap=-side*PAWN;}
    p->b[a]=0;p->b[b]=m.promo?side*m.promo:v;
    if(ab(v)==PAWN&&ab(b-a)==32)p->ep=a+side*16;
    if(ab(v)==KING){
        p->castle &= side==1?~3u:~12u;
        if(b-a==2){p->b[a+1]=p->b[a+3];p->b[a+3]=0;}
        if(b-a==-2){p->b[a-1]=p->b[a-4];p->b[a-4]=0;}
    }
    rights(p,a);rights(p,b);
    p->half=(ab(v)==PAWN||cap)?0:(p->half<255?p->half+1:255);
    if(side<0)p->full++;
    p->side=-side;
}
static void add(const Pos*p,Move*out,int*n,int a,int b,int pr){
    if(*n>=MAXMOVES || !inside(b)||p->b[b]*p->side>0||ab(p->b[b])==KING)return;
    Pos q;Move m={(uint8_t)a,(uint8_t)b,(uint8_t)pr};
    pos_copy(&q,p);apply(&q,m);
    if(!in_check(&q,p->side))out[(*n)++]=m;
}
static void pawnadd(const Pos*p,Move*out,int*n,int a,int b){
    if((b>>4)==0||(b>>4)==7){for(int k=QUEEN;k>=KNIGHT;k--)add(p,out,n,a,b,k);}
    else add(p,out,n,a,b,0);
}
int moves(const Pos *p,Move*out){
    int n=0,side=p->side;
    for(int r=0;r<8;r++)for(int f=0;f<8;f++){
        int a=r*16+f,v=p->b[a]*side;
        if(v<=0)continue;
        if(v==PAWN){
            int b=a+16*side;
            if(inside(b)&&!p->b[b]){
                pawnadd(p,out,&n,a,b);
                int c=b+16*side;
                if(r==(side==1?1:6)&&!p->b[c])add(p,out,&n,a,c,0);
            }
            for(int df=-1;df<=1;df+=2){
                b=a+16*side+df;
                if(inside(b)&&(p->b[b]*side<0 || (b==p->ep&&!p->b[b]&&p->b[b-16*side]==-side*PAWN)))pawnadd(p,out,&n,a,b);
            }
        }else if(v==KNIGHT){for(int i=0;i<8;i++)add(p,out,&n,a,a+knight[i],0);}
        else{
            int first=v==BISHOP?4:0,last=v==ROOK?4:8;
            for(int i=first;i<last;i++){
                for(int b=a+step[i];inside(b);b+=step[i]){
                    add(p,out,&n,a,b,0);
                    if(v==KING||p->b[b])break;
                }
            }
            if(v==KING&&a==(side==1?4:116)&&!attacked(p,a,-side)){
                int mask=side==1?1:4;
                if((p->castle&mask)&&p->b[a+3]==side*ROOK&&!p->b[a+1]&&!p->b[a+2]&&!attacked(p,a+1,-side))add(p,out,&n,a,a+2,0);
                if((p->castle&(mask*2))&&p->b[a-4]==side*ROOK&&!p->b[a-1]&&!p->b[a-2]&&!p->b[a-3]&&!attacked(p,a-1,-side))add(p,out,&n,a,a-2,0);
            }
        }
    }
    return n;
}
int insufficient(const Pos*p){
    int minors=0,knights=0,bishop_color=-1,mixed=0;
    for(int r=0;r<8;r++)for(int f=0;f<8;f++){
        int v=ab(p->b[r*16+f]);
        if(v==PAWN||v==ROOK||v==QUEEN)return 0;
        if(v==KNIGHT){minors++;knights++;}
        if(v==BISHOP){int c=(r+f)&1;minors++;if(bishop_color>=0&&bishop_color!=c)mixed=1;bishop_color=c;}
    }
    return minors<=1||(!knights&&!mixed);
}
uint32_t position_hash(const Pos*p){
    uint32_t h=2166136261u;
    for(int r=0;r<8;r++)for(int f=0;f<8;f++)h=(h^(uint8_t)(p->b[r*16+f]+6))*16777619u;
    h=(h^(uint8_t)p->side)*16777619u;h=(h^p->castle)*16777619u;
    int ep=-1;
    if(p->ep>=0){int a=p->ep-p->side*16-1,b=a+2;Pos q;
        if(inside(a)&&p->b[a]==p->side*PAWN){pos_copy(&q,p);apply(&q,(Move){a,p->ep,0});if(!in_check(&q,p->side))ep=p->ep;}
        if(inside(b)&&p->b[b]==p->side*PAWN){pos_copy(&q,p);apply(&q,(Move){b,p->ep,0});if(!in_check(&q,p->side))ep=p->ep;}
    }
    return (h^(uint8_t)(ep+1))*16777619u;
}
static const int16_t val[]={0,100,310,330,510,930,0};
static int eval(const Pos*p){
    int sum=0;
    for(int r=0;r<8;r++)for(int f=0;f<8;f++){
        int v=p->b[r*16+f];if(!v)continue;int s=v>0?1:-1,k=ab(v),rel=s==1?r:7-r;
        int cent=7-ab(f*2-7)+7-ab(r*2-7),x=val[k];
        if(k==PAWN)x+=rel*7+cent*2;
        if(k==KNIGHT||k==BISHOP)x+=cent*4+(rel>0?8:0);
        if(k==ROOK)x+=rel*2;
        if(k==KING)x-=cent*2;
        sum+=s*x;
    }return sum*p->side;
}
static Move ai_buf[3][MAXMOVES];
static int priority(const Pos*p,Move m){int v=ab(p->b[m.to]),a=ab(p->b[m.from]);return (v?10*val[v]-val[a]:0)+(m.promo?val[m.promo]+800:0);}
static void order(const Pos*p,Move*a,int n){
    for(int i=1;i<n;i++){Move m=a[i];int s=priority(p,m),j=i;while(j&&priority(p,a[j-1])<s){a[j]=a[j-1];j--;}a[j]=m;}
}
static int search(const Pos*p,int level,int alpha,int beta){
    Move *mm=ai_buf[level];int n=moves(p,mm);
    if(!n)return in_check(p,p->side)?-28000-level*200:0;
    if(p->half>=100||insufficient(p))return 0;
    if(!level)return eval(p);
    order(p,mm,n);int best=-30000;
    for(int i=0;i<n;i++){Pos q;pos_copy(&q,p);apply(&q,mm[i]);int s=-search(&q,level-1,-beta,-alpha);if(s>best)best=s;if(s>alpha)alpha=s;if(alpha>=beta)break;}
    return best;
}
Move choose_move(const Pos*p){
    Move *mm=ai_buf[2];int n=moves(p,mm);Move best={255,255,0};
    if(!n)return best;
    order(p,mm,n);int score=-30000;
    for(int i=0;i<n;i++){Pos q;pos_copy(&q,p);apply(&q,mm[i]);int s=-search(&q,1,-30000,-score);if(s>score){score=s;best=mm[i];}}
    return best;
}
