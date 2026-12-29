/* Memory-mapped atlas and immutable, preflighted page records. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
typedef uint32_t U32;
typedef uint16_t U16;
typedef unsigned char Byte;
typedef struct { char sig[8]; U32 length,nrow,nitem,nhit,nglyph,npixel,ntext,flags[5]; } Header;
typedef struct { U32 first,count,hfirst,hcount,page; U16 cx,cy,kind,extra; } Row;
typedef struct { int16_t x,y; U32 gid; Byte style,effect,res[2]; } Item;
typedef struct { int16_t x,y,r,b; U32 off; } Hit;
typedef struct { U32 off; U16 w,h; } Glyph;
typedef struct { U32 first; U16 count,w,h,bar,priority,flags; } Panel;
_Static_assert(sizeof(Panel)==16,"Panel format");
_Static_assert(sizeof(Header)==56 && sizeof(Row)==28 && sizeof(Item)==12 && sizeof(Hit)==12 && sizeof(Glyph)==8,"File format");
static const Header*book;
static const Row*rows;
static const Item*items;
static const Hit*hits;
static const Glyph*glyphs;
static const Byte*pixels;
static const Panel*panels;
static const U32 *frameSkin,*helpSkin;
static wchar_t basePath[1024],configPath[1080];
/* Each cache is checked once. Selecting a language only changes immutable
   views, so neither a registry setting nor a save file is needed. */
static const Header*editions[2];
static int edition;
static void bindBook(const Header*h){
 book=h;
 rows=(const Row*)(h+1);items=(const Item*)(rows+h->nrow);hits=(const Hit*)(items+h->nitem);
 glyphs=(const Glyph*)(hits+h->nhit);pixels=(const Byte*)(glyphs+h->nglyph);
 panels=(const Panel*)(pixels+h->npixel);
 frameSkin=(const U32*)(panels+h->flags[0]);helpSkin=frameSkin+640*222;
}
static void selectBook(int tc){
 if(edition!=tc){bindBook(editions[tc]);edition=tc;}
}
static BOOL setBook(const Header*h,DWORD actual){
 if(actual<sizeof(*h)||memcmp(h->sig,"YOZORA05",8)||h->length!=actual||h->nrow!=96536||h->npixel%4||h->ntext%4)return FALSE;
 uint64_t n=sizeof(*h)+(uint64_t)sizeof(Row)*h->nrow+(uint64_t)sizeof(Item)*h->nitem+(uint64_t)sizeof(Hit)*h->nhit+(uint64_t)sizeof(Glyph)*h->nglyph+h->npixel+h->ntext;
 if(n!=actual)return FALSE;
 rows=(const Row*)(h+1);items=(const Item*)(rows+h->nrow);hits=(const Hit*)(items+h->nitem);
 glyphs=(const Glyph*)(hits+h->nhit);pixels=(const Byte*)(glyphs+h->nglyph);
 if(h->flags[0]<8||h->flags[0]>100000||h->flags[1]!=640||h->flags[2]!=222||h->flags[3]!=512||h->flags[4]!=56)return FALSE;
 if(h->ntext!=sizeof(Panel)*h->flags[0]+(640*222+512*56)*4)return FALSE;
 panels=(const Panel*)(pixels+h->npixel);
 frameSkin=(const U32*)(panels+h->flags[0]);helpSkin=frameSkin+640*222;
 for(U32 i=0;i<h->nrow;i++){
  const Row*r=&rows[i];
  if(r->first>h->nitem||r->count>h->nitem-r->first||r->hfirst>h->nhit||r->hcount>h->nhit-r->hfirst||r->count>8192||r->hcount>2048)return FALSE;
 }
 for(U32 i=0;i<h->nglyph;i++){
  const Glyph*g=&glyphs[i];
  if(!g->w||!g->h||g->w>256||g->h>256||g->off>h->npixel||2*g->w*g->h>h->npixel-g->off)return FALSE;
 }
 for(U32 i=0;i<h->nitem;i++){
  const Item*p=&items[i];
  if(p->gid>=h->nglyph||p->style>4||p->effect>3||p->x<0||p->y<0||p->x+glyphs[p->gid].w>1535||p->y+glyphs[p->gid].h>940)return FALSE;
 }
 for(U32 i=0;i<h->nhit;i++){
  const Hit*p=&hits[i];if(p->off>=h->flags[0]||p->off<8||p->x<0||p->y<0||p->r>1535||p->b>940||p->x>=p->r||p->y>=p->b)return FALSE;
 }
 for(U32 i=0;i<h->flags[0];i++){
  const Panel*p=panels+i;
  if(i<8&&p->h!=56)return FALSE;
  if(i>=8&&p->bar&&(p->bar<12||p->bar+12>=p->h))return FALSE;
  if(p->first>h->nitem||p->count>h->nitem-p->first||!p->w||!p->h||p->w>860||p->h>460||p->bar>=p->h||p->count>600)return FALSE;
  for(U32 j=0;j<p->count;j++){
   const Item*it=items+p->first+j;const Glyph*g=glyphs+it->gid;
   if(i>=8&&(it->x<24||it->y<16||it->x+g->w+24>p->w||it->y+g->h+16>p->h))return FALSE;
   if(it->x+g->w>p->w||it->y+g->h>p->h||it->style>2)return FALSE;
  }
 }
 book=h;return TRUE;
}
static BOOL mapBook(int tc){
 wchar_t fn[1080];DWORD n=GetModuleFileNameW(NULL,basePath,1024);
 if(!n||n>=1024)return FALSE;
 wchar_t *s=wcsrchr(basePath,L'\\');if(!s)return FALSE;s[1]=0;
 wcscpy(fn,basePath);wcscat(fn,tc?L"Yozora-TC.bin":L"Yozora.bin");wcscpy(configPath,basePath);wcscat(configPath,L"Yozora.ini");
 HANDLE file=CreateFileW(fn,GENERIC_READ,FILE_SHARE_READ,0,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,0);
 if(file==INVALID_HANDLE_VALUE)return FALSE;
 LARGE_INTEGER length;
 if(!GetFileSizeEx(file,&length)||length.QuadPart<56||length.QuadPart>512*1024*1024){CloseHandle(file);return FALSE;}
 HANDLE mapping=CreateFileMappingW(file,0,PAGE_READONLY,0,0,0);CloseHandle(file);
 if(!mapping)return FALSE;
 const Header*h=MapViewOfFile(mapping,FILE_MAP_READ,0,0,0);CloseHandle(mapping);
 if(!h)return FALSE;
 if(!setBook(h,(DWORD)length.QuadPart)){UnmapViewOfFile(h);return FALSE;}
 editions[tc]=h;
 return TRUE;
}
static BOOL openBook(void){
 if(book)return TRUE;
 if(!mapBook(0)||!mapBook(1)){
  if(editions[0])UnmapViewOfFile(editions[0]);
  editions[0]=NULL;book=NULL;return FALSE;
 }
 edition=0;bindBook(editions[0]);return TRUE;
}
enum {FULL=0,FILL=1,EDGE=2};
static int rubyMode=0,translation=1,study=1;
enum { JAPANESE=0, BILINGUAL=1, CHINESE=2, BANK_SIZE=24134 };
static int requestedMode=BILINGUAL;
static const Row*bodyRow(int id){return rows+id+(translation==CHINESE?2*BANK_SIZE:0);}
static const Row*reviewRow(int id){return bodyRow(id)+BANK_SIZE;}
static int modeSerial=1;
static const Hit*card;
#include "motion.h"
static void glyph_blit(U32*dest,int stride,const Item*it,int layer,int alpha){
 const Glyph*g=&glyphs[it->gid];const Byte*p=pixels+g->off;
 dest+=stride*it->y+it->x;
 /* Each pair is ink and its black outline in the corresponding original atlas. */
 for(int y=0;y<g->h;y++,dest+=stride){
  for(int x=0;x<g->w;x++,p+=2){
   int b=p[0],o=p[1],m,v;
   if(layer==FILL){m=b;v=254;}
   else if(layer==EDGE){m=o;v=0;}
   else{m=b+((255-b)*o+127)/255;v=m?b*254/m:0;}
   if(!m)continue;
   if(alpha!=255)m=(m*alpha+127)/255;
   if(!m)continue;
   U32 old=dest[x];
   if(old){
    int prev=(old>>24)*(255-m)/255;
    v=(v*m+(old&255)*prev)/(m+prev);
    m+=prev;
   }
   if(it->effect&1)dest[x]=((U32)m<<24)+((U32)v<<16);
   else dest[x]=((U32)m<<24)+v*0x10101;
  }
 }
}
static int visible(const Item*it){
 return channel(it->style);
}
static void paintRow(U32*dest,int stride,int id,int layer,int alpha){
 const Row*r=bodyRow(id);
 for(unsigned i=0;i<r->count;i++){
  const Item*it=&items[r->first+i];
  int a=opacity(layer==FULL?id:-1,it,alpha);if(!a)continue;
  if(it->effect&2){
   /* Keep each reading above its red base during the six @a2 cues. No font substitutions. */
   Item t=*it;unsigned k=(GetTickCount()/92+(unsigned)t.x/36)%16;
   const int8_t motion[16]={0,1,2,3,3,3,2,1,0,-1,-2,-3,-3,-3,-2,-1};
   if(t.y>6&&t.y<895)t.y+=motion[k];
   glyph_blit(dest,stride,&t,layer,a);
  }else glyph_blit(dest,stride,it,layer,a);
 }
}
