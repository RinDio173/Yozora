/* Hover cards are composed in the same texture as the active game text. */
static int noteType=0,hoverDelay,lastSeen=-1,hitOwner=-1;
static DWORD noteUntil,sinceHover;
static const Hit*hovered;
static POINT lastMouse={-1000,-1000};
static int cardArmed=1;
static void startStudy(void){
 rubyMode=GetPrivateProfileIntW(L"Display",L"Ruby",0,configPath);
 if(rubyMode<0||rubyMode>2)rubyMode=0;
 requestedMode=GetPrivateProfileIntW(L"Display",L"Chinese",1,configPath);
 if(requestedMode<0||requestedMode>2)requestedMode=BILINGUAL;
 study=!!GetPrivateProfileIntW(L"Display",L"Hover",1,configPath);
 hoverDelay=GetPrivateProfileIntW(L"Display",L"DelayMs",0,configPath);
 if(hoverDelay<0||hoverDelay>2500)hoverDelay=0;
 letterMs=GetPrivateProfileIntW(L"Display",L"LetterMs",34,configPath);
 if(letterMs<0||letterMs>100)letterMs=34;
 motionOn=!!GetPrivateProfileIntW(L"Display",L"Motion",1,configPath);
 settleInk();
}
static void rememberMode(const wchar_t*key,int v){
 wchar_t val[8]={(wchar_t)('0'+v),0};
 WritePrivateProfileStringW(L"Display",key,val,configPath);
}
static int pressed(int key){
 static int held[256];int v=(checkKey(key)&0x8000)!=0;
 int hit=v&&!held[key];held[key]=v;return hit;
}
#include "reader_input.h"

#include "panelpos.h"
static int readable(int id,const Hit*h){
 if(!unfinished(id))return 1;
 const Row*r=rows+id;
 int found=0;
 for(U32 j=r->first;j<r->first+r->count;j++){
  const Item*p=items+j;
  if(p->style)continue;
  const Glyph*g=glyphs+p->gid;
  int x=p->x+g->w/2,y=p->y+g->h/2;
  if(x>=h->x&&x<h->r&&y>=h->y&&y<h->b){
   if(opacity(id,p,255)<170)return 0;
   found=1;
  }
 }
 return found;
}
static const Hit*whichHit(int x,int y){
 const Hit*best=NULL;int score=-1;
 for(int t=nshown-1;t>=0;t--){
  const Row*r=&rows[shown[t]];
  for(U32 j=r->hfirst;j<r->hfirst+r->hcount;j++){
   const Hit*h=&hits[j];
   if(x<h->x||x>=h->r||y<h->y-(h->b-h->y)*43/100||y>=h->b)continue;
   int value=panels[h->off].priority+min(450,h->r-h->x)+(y>=h->y?800:0);
   if(value>score){best=h;score=value;hitOwner=shown[t];}
  }
 }
 return best&&readable(hitOwner,best)?best:NULL;
}
static void dropCard(void){
 if(card||cardInk.value)layerSerial++;
 hovered=card=NULL;cardOwner=-1;setFade(&cardInk,0);
}
static void changeCard(const Hit*next,DWORD now){
 /* A new word must never inherit a fully opaque panel or the old anchor. */
 if(card&&card!=next){
  if(fadeTo(&cardInk,0,next?65:108,now))layerSerial++;
  if(cardInk.value)return;
  card=NULL;cardOwner=-1;
 }
 if(next){
  if(!card){card=next;cardOwner=hitOwner;layerSerial++;}
  if(fadeTo(&cardInk,255,150,now))layerSerial++;
 }
}
static void updateStudy(void){
 DWORD now=clockMs();
 HWND target=nshown&&seenKey>=0?inputWindow():NULL;
 int active=target&&book&&nshown&&seenKey>=0;
 if(active)bindReader(target);
 int keys=controlEdges(active,now);
 int advance=active&&(pressed(VK_RETURN)|pressed(VK_SPACE)|pressed(VK_LBUTTON));
 const Hit*under=NULL;
 if(active){
  if(advance&&unfinished(seenKey)&&now-cues[seenKey].start>55)endCue(seenKey);
  int k=0;
  if(requestedMode!=CHINESE&&(keys&4)){study=!study;rememberMode(L"Hover",study);k=6;}
  if(requestedMode!=CHINESE&&(keys&2)){rubyMode=(rubyMode+1)%3;rememberMode(L"Ruby",rubyMode);k=7;}
  if(keys&1){
   requestedMode=(requestedMode+2)%3; /* 1 -> 0 -> 2 -> 1 */
   if(requestedMode==CHINESE||translation==CHINESE)dropCard();
   rememberMode(L"Chinese",requestedMode);k=8;
  }
  if(k){noteType=k;noteUntil=now+1600;setFade(&hintInk,0);layerSerial++;}
  if(lastSeen!=seenKey&&lastSeen>=0){dropCard();cardArmed=0;}
  POINT p;RECT rc;
  if(translation!=CHINESE&&requestedMode!=CHINESE&&!rows[seenKey].kind&&study&&clientPoint(target,&p)&&GetClientRect(target,&rc)&&rc.right>0&&rc.bottom>0){
   double sc=min(rc.right/1920.,rc.bottom/1080.);
   int x=(int)((p.x-(rc.right-1920*sc)*.5)/sc)-251;
   int y=(int)((p.y-(rc.bottom-1080*sc)*.5)/sc)-136;
   if(abs(p.x-lastMouse.x)>1||abs(p.y-lastMouse.y)>1){cardArmed=1;lastMouse=p;}
   if(cardArmed&&!noteType)under=whichHit(x,y);
  }
  lastSeen=seenKey;
 }else{
  if(!target)clearReaderInput();
  dropCard();
  if(noteType){noteType=0;setFade(&hintInk,0);layerSerial++;}
 }
 if(animateInk(now))modeSerial++;
 if(noteType&&!cardInk.value){
  int show=(LONG)(noteUntil-now)>190;
  if(fadeTo(&hintInk,show?255:0,show?130:190,now))layerSerial++;
  if(!show&&!hintInk.value)noteType=0;
 }
 if(under!=hovered){hovered=under;sinceHover=now;}
 changeCard(hovered&&now-sinceHover>=(DWORD)hoverDelay?hovered:NULL,now);
}
#include "uipaint.h"
