/*
 * Native chess for Xiaomi Smart Band 10 Pro Global 3.201.026.
 * Registration and bindings based on the MIT licensed MiWatchNativeApps
 * platform by m0tral; game and UI are original.
 */
#include <stdint.h>
#include <stddef.h>
#include "chess.h"
#include "assets.h"
#include "platform/miwear_system.h"
#include "common/miwear/app.h"
#include "common/lvgl/control.h"
#define TAG "com.dot.bandchess"
#define APP_ID 0xC8u
#define FLAG_HIDDEN 1u
#define FLAG_CLICKABLE 2u
#define FLAG_SCROLLABLE 16u
#define EVENT_CLICK 7u
static Pos game;
static Move legal[MAXMOVES];
static int legal_n, selected=-1, promo_to=-1, initialized, two, over, confirmation;
static int active;
static lv_obj_t *root, *head, *status, *square[128], *buttons[3], *promos[4];
static const char *shown[128];
static void *ai_timer,*reg_timer;
static uint32_t history_hash[512];
static unsigned history_n;
static Pos undo_pos[8];
static unsigned undo_hist[8];
static unsigned undo_n;
static const char *result;
static const char *current_status;
static void refresh(void);
static void schedule_ai(void);
static void visible(lv_obj_t *o,int on){if(!o)return;if(on)lv_obj_clear_flag(o,FLAG_HIDDEN);else lv_obj_add_flag(o,FLAG_HIDDEN);}
static lv_obj_t *picture(const char *path,int x,int y,int w,int h,int click,lv_event_cb_t cb,uintptr_t data){
    lv_obj_t *o=lv_image_create(root,0);
    if(!o)return 0;
    lv_image_set_src(o,path);
    lv_obj_set_size(o,w,h);lv_obj_align(o,LV_ALIGN_TOP_LEFT,x,y);
    lv_obj_clear_flag(o,FLAG_SCROLLABLE);
    if(click){lv_obj_add_flag(o,FLAG_CLICKABLE);lv_obj_add_event_cb(o,cb,EVENT_CLICK,(void *)data);}
    else lv_obj_clear_flag(o,FLAG_CLICKABLE);
    return o;
}
static void cancel_ai(void){if(ai_timer){lv_timer_delete(ai_timer);ai_timer=0;}}
static void push_hash(void){
    if(history_n>=512){for(unsigned i=1;i<512;i++)history_hash[i-1]=history_hash[i];history_n=511;undo_n=0;}
    history_hash[history_n++]=position_hash(&game);
}
static int repetition(void){
    if(!history_n)return 0;
    int count=0;uint32_t h=history_hash[history_n-1];
    for(unsigned i=0;i<history_n;i++)if(history_hash[i]==h)count++;
    return count>=3;
}
static void update_game(void){
    legal_n=moves(&game,legal);over=0;result=0;
    if(!legal_n){
        over=1;
        if(in_check(&game,game.side))result=game.side==1?A_ST_WINB:A_ST_WINN;
        else result=A_ST_STALEMATE;
    }else if(game.half>=100||insufficient(&game)||repetition()){over=1;result=A_ST_DRAW;}
}
static void restart(void){
    cancel_ai();position_init(&game);selected=promo_to=-1;confirmation=0;undo_n=0;history_n=0;push_hash();update_game();initialized=1;
}
static void record(void){
    if(undo_n==8){for(unsigned i=1;i<8;i++){pos_copy(&undo_pos[i-1],&undo_pos[i]);undo_hist[i-1]=undo_hist[i];}undo_n=7;}
    pos_copy(&undo_pos[undo_n],&game);undo_hist[undo_n]=history_n;undo_n++;
}
static void play(Move m){record();apply(&game,m);push_hash();selected=promo_to=-1;confirmation=0;update_game();}
static void undo(void){
    cancel_ai();
    if(undo_n){do{--undo_n;pos_copy(&game,&undo_pos[undo_n]);history_n=undo_hist[undo_n];}while(!two&&game.side<0&&undo_n);}
    selected=promo_to=-1;confirmation=0;update_game();refresh();schedule_ai();
}
static void ai_tick(lv_timer_t *t){
    (void)t;cancel_ai();
    if(!active||!root||two||over||game.side!= -1)return;
    Move m=choose_move(&game);
    if(m.from!=255)play(m);
    refresh();
}
static void schedule_ai(void){
    if(active&&root&&!two&&!over&&game.side<0&&!ai_timer){
        ai_timer=lv_timer_create(ai_tick,150,0);
        if(!ai_timer){Move m=choose_move(&game);if(m.from!=255)play(m);refresh();}
    }
}
static void refresh(void){
    if(!active||!root)return;
    uint8_t target[128]={0};
    if(selected>=0)for(int i=0;i<legal_n;i++)if(legal[i].from==selected)target[legal[i].to]=1;
    for(int r=0;r<8;r++)for(int f=0;f<8;f++){
        int s=r*16+f,k=((7-r+f)&1),p=game.b[s]+6;
        if(s==selected)k=2;else if(target[s])k=3;
        const char *path=cells[k][p];
        if(square[s]&&shown[s]!=path){lv_image_set_src(square[s],path);shown[s]=path;}
    }
    if(head)lv_image_set_src(head,two?A_HEAD_TWO:A_HEAD_CPU);
    const char *msg=over?result:promo_to>=0?A_ST_PROMO:confirmation==1?A_ST_NEW:confirmation==2?A_ST_MODE:
        in_check(&game,game.side)?(game.side==1?A_ST_WCHECK:A_ST_BCHECK):
        !two?(game.side==1?A_ST_YOU:A_ST_THINK):(game.side==1?A_ST_WHITE:A_ST_BLACK);
    if(status&&msg!=current_status){lv_image_set_src(status,msg);current_status=msg;}
    for(int i=0;i<3;i++)visible(buttons[i],promo_to<0);
    for(int i=0;i<4;i++)visible(promos[i],promo_to>=0);
}
static uintptr_t event_data(lv_event_t *e){return (uintptr_t)lv_event_get_user_data(e);}
static void click_square(lv_event_t *e){
    int s=(int)event_data(e);
    if(over||(!two&&game.side<0))return;
    confirmation=0;
    if(promo_to>=0){promo_to=-1;selected=-1;refresh();return;}
    if(selected==s){selected=-1;refresh();return;}
    if(selected>=0){
        for(int i=0;i<legal_n;i++)if(legal[i].from==selected&&legal[i].to==s){
            if(legal[i].promo){promo_to=s;refresh();return;}
            play(legal[i]);refresh();schedule_ai();return;
        }
    }
    selected=game.b[s]*game.side>0?s:-1;
    refresh();
}
static void click_promo(lv_event_t *e){
    int pr=(int)event_data(e);
    if(promo_to<0)return;
    for(int i=0;i<legal_n;i++)if(legal[i].from==selected&&legal[i].to==promo_to&&legal[i].promo==pr){
        play(legal[i]);refresh();schedule_ai();return;
    }
}
static void click_button(lv_event_t *e){
    int b=(int)event_data(e);
    if(b==1){undo();return;}
    if(b==0){if(confirmation==1||over){restart();refresh();}else {confirmation=1;refresh();}return;}
    if(confirmation==2||over||history_n<=1){two=!two;restart();refresh();}else{confirmation=2;refresh();}
}
static void page_create(lv_obj_t *parent){
    if(!initialized)restart();
    root=lv_obj_create(parent,0);
    if(!root)return;
    active=1;
    lv_obj_set_size(root,336,480);
    lv_obj_align(root,LV_ALIGN_TOP_LEFT,0,0);
    lv_obj_set_style_bg_color(root,0xFF10191Au,0);
    lv_obj_set_style_bg_opa(root,255,0);
    lv_obj_clear_flag(root,FLAG_SCROLLABLE|FLAG_CLICKABLE);
    lv_obj_set_style_pad_left(root,0,0);lv_obj_set_style_pad_right(root,0,0);
    lv_obj_set_style_pad_top(root,0,0);lv_obj_set_style_pad_bottom(root,0,0);
    head=picture(two?A_HEAD_TWO:A_HEAD_CPU,8,10,320,32,0,0,0);
    status=picture(A_ST_YOU,8,43,320,27,0,0,0);current_status=0;
    for(int r=0;r<8;r++)for(int f=0;f<8;f++){
        int s=r*16+f;const char *path=cells[(7-r+f)&1][game.b[s]+6];
        square[s]=picture(path,8+40*f,72+40*(7-r),40,40,1,click_square,s);
        shown[s]=path;
    }
    picture(A_FILES,8,392,320,18,0,0,0);
    buttons[0]=picture(A_BTN_NEW,12,414,100,46,1,click_button,0);
    buttons[1]=picture(A_BTN_UNDO,118,414,100,46,1,click_button,1);
    buttons[2]=picture(A_BTN_MODE,224,414,100,46,1,click_button,2);
    promos[0]=picture(A_PR_Q,8,414,76,46,1,click_promo,QUEEN);
    promos[1]=picture(A_PR_R,89,414,76,46,1,click_promo,ROOK);
    promos[2]=picture(A_PR_B,171,414,76,46,1,click_promo,BISHOP);
    promos[3]=picture(A_PR_N,252,414,76,46,1,click_promo,KNIGHT);
    refresh();schedule_ai();
}
static int on_create(void *page,lv_obj_t *p,void *data){(void)page;(void)data;page_create(p);return 0;}
static int on_destroy(void *page,lv_obj_t *p,void *data){
    (void)page;(void)p;(void)data;active=0;cancel_ai();root=0;head=0;status=0;current_status=0;
    for(int i=0;i<128;i++){square[i]=0;shown[i]=0;}
    for(int i=0;i<3;i++)buttons[i]=0;
    for(int i=0;i<4;i++)promos[i]=0;
    return 0;
}
static int on_pause(void *page,lv_obj_t *p,void *data){(void)page;(void)p;(void)data;active=0;cancel_ai();return 0;}
static int on_resume(void *page,lv_obj_t *p,void *data){(void)page;(void)p;(void)data;active=1;refresh();schedule_ai();return 0;}
static int on_signal(void *page,lv_obj_t *p,void *data){(void)page;(void)p;(void)data;return 0;}
static char *app_name(void){return "Chess";}
static char icon_path[]="/data/com.dot.bandchess.png";
static miwear_app_t app={
    .name=TAG,.icon=icon_path,.app_id=APP_ID
};
static miwear_page_t page={
    .page_name="main",.page_id=0,.app_id=APP_ID,.layer=1
};
static void register_app(lv_timer_t *t){
    (void)t;if(reg_timer){lv_timer_delete(reg_timer);reg_timer=0;}
    if(app_lookup(APP_ID)){syslog(LOG_WARN,"[" TAG "] ID occupied; restart band before reinstall\n");return;}
    app.app_get_name=app_name;
    page.on_signal=on_signal;page.on_create=on_create;page.on_destroy=on_destroy;page.on_pause=on_pause;page.on_resume=on_resume;
    miwear_page_t *pages[]={&page};
    int rc=g_packagemanager_api->install(&app,pages,1);
    if(rc){syslog(LOG_WARN,"[" TAG "] install failed: %d\n",rc);return;}
    int launcher=app_launcher_add(APP_ID);
    syslog(LOG_WARN,"[" TAG "] registered %d; launcher %d\n",rc,launcher);
    // Deliberately leave the installer watchface alone. It can be switched
    // away from normally; no firmware or unrelated watchface is modified.
}
__attribute__((constructor)) int module_initialize(void){
    reg_timer=lv_timer_create(register_app,500,0);
    return reg_timer?0:-1;
}
__attribute__((destructor,used)) static void module_uninitialize(void){
    // No active unloading is performed by the installer.
    if(reg_timer){lv_timer_delete(reg_timer);reg_timer=0;}
    cancel_ai();
}
