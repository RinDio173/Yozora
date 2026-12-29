/* The backlog uses six 232px slots in an opaque gradient texture.
   Read only a small fixed area in each slot before enabling this path. */
static int logBit(const U32*src,int pitch,int x,int y){
 int n=((src[pitch*y+x]>>16)&255)-((src[pitch*y+203]>>16)&255);
 return n<5?0:(n>=10&&n<=26?1:-1);
}
static int logTag(const U32*src,int pitch,int top){
 int id=0,tc=0,compact=0;
 for(int k=0;k<3;k++){
  int x=214+6*k;
  int flag=logBit(src,pitch,x,top+57);
  if(logBit(src,pitch,x,top+28)!=1||logBit(src,pitch,x,top+62)!=1||flag<0||(!k&&!flag))return -1;
  if(k==1)compact=flag;
  if(k==2)tc=flag;
  int a=0;
  for(int j=0;j<5;j++){
   int on=logBit(src,pitch,x,top+32+j*5);
   if(on<0)return -1;
   if(on)a|=1<<j;
  }
  id=id*32+a;
 }
 int tagged=decodeTag(id,compact,tc);id=tagged&ID_MASK;
 return tagged>=0&&id<24121&&rows[24134+id].count?tagged:-1;
}
static U32 mixInk(U32 dst,U32 src,int v){
 int iv=255-v;
 int r=(((dst>>16)&255)*iv+((src>>16)&255)*v+127)/255;
 int g=(((dst>>8)&255)*iv+((src>>8)&255)*v+127)/255;
 int b=((dst&255)*iv+(src&255)*v+127)/255;
 return 0xff000000|(r<<16)|(g<<8)|b;
}
static void paintReview(U32*dst,int pitch,int top,int key){
 const Row*r=reviewRow(key);
 for(int j=10;j<211;j++){
  U32*d=dst+(top+j)*pitch;
  U32 bg=d[200];
  int base=(bg>>16)&255,tail=0;
  for(int x=207;x<1764;x++){
   int diff=(int)((d[x]>>16)&255)-base;
   if(diff>42||x<234){
    tail=4;d[x-2]=bg;d[x-1]=bg;
   }
   if(tail||diff>22||x<234)d[x]=bg;
   if(tail)tail--;
  }
 }
 int yoff=top+max(14,(214-r->kind)/2);
 for(U32 k=0;k<r->count;k++){
  const Item*it=&items[r->first+k];
  const Glyph*g=&glyphs[it->gid];
  if(!visible(it)||it->x+g->w>1535||it->y+g->h>186)continue;
  const Byte*v=pixels+g->off;
  U32 rgb=it->style==3||it->style==4?0xffd9eef3:it->style==2?0xffe4e9ee:0xffffffff;
  for(int j=0;j<g->h;j++){
   U32*q=dst+(yoff+it->y+j)*pitch+216+it->x;
   for(int i=0;i<g->w;i++,v+=2)if(*v)q[i]=mixInk(q[i],rgb,*v);
  }
 }
}
/* Selection strips are composited on a second 2048-square texture.
   Do not touch the border, selection animation or hit area. */
static int optionKey(const U32*src,int pitch,int top){
 src+=top*pitch;
 const U32*line=src+19*pitch;
 int bg=(line[150]>>16)&255;
 if((line[150]>>24)!=216||line[150]!=line[1770]||(src[149]>>24)>20)return -1;
 int x=162;
 while(x<960&&(int)((line[x]>>16)&255)-bg<10)x++;
 if(x>=960)return -1;
 int value=0,tc=0;
 for(int k=0;k<3;k++){
  int digit=0;
  for(int j=0;j<8;j++){
   const U32*t=src+(19+6*j)*pitch;
   int delta=(int)((t[x+2+k*9]>>16)&255)-(int)((t[150]>>16)&255);
   if(delta>31||delta< -5)return -1;
   int bit=delta>=9;
   if((j==0||j==7)&&!bit)return -1;
   if(j==6){if(k<2&&bit!=(k==0))return -1;if(k==2)tc=bit;}
   if(j>0&&j<6&&bit)digit|=1<<(j-1);
  }
  value=value*32+digit;
 }
 if(value<24015||value>24120||!rows[value+24134].count||reviewRow(value)->kind>82)return -1;
 return value|(tc?TC_BIT:0);
}
static void paintChoice(U32*dst,int pitch,int top,int key){
 const Row*r=reviewRow(key);
 for(int y=top+6;y<top+81;y++){
  U32*t=dst+y*pitch;U32 bg=t[150];
  for(int x=151;x<1770;x++)t[x]=bg;
 }
 int off=top+(85-r->kind)/2;
 int first=100,last=0;
 for(U32 n=r->first;n<r->first+r->count;n++){
  const Item*it=items+n;if(!visible(it))continue;
  first=min(first,it->y);last=max(last,it->y+glyphs[it->gid].h);
 }
 if(last>first)off=top+(85-last-first)/2;
 for(U32 n=r->first;n<r->first+r->count;n++){
  const Item*it=items+n;if(!visible(it))continue;
  const Glyph*g=glyphs+it->gid;
  if(it->x+g->w>1520||it->y+g->h>82)continue;
  int y0=it->y+off;
  U32 color=it->style>=3?0xffd5f4fa:it->style==2?0xffb2e8f2:0xffffffff;
  const Byte*src=pixels+g->off;
  for(int y=0;y<g->h;y++){
   U32*q=dst+(y+y0)*pitch+210+it->x;
   for(int x=0;x<g->w;x++,src+=2)if(src[0])q[x]=inkMix(color,q[x],src[0]);
  }
 }
}
/* The engine can keep the button sheet on the GPU while a key is pressed.
   Retain only raw pixel data, never retain or dereference a stale COM pointer. */
typedef struct { IDirect3DBaseTexture9*dest;U32*src;int ids[6],choices[11],mode; } TextSheet;
static TextSheet sheets[2];
static int sheetMode(void){return translation*4+rubyMode;}
static void forgetSheet(IDirect3DBaseTexture9*dest){
 for(int n=0;n<2;n++)if(!dest||sheets[n].dest==dest){
  free(sheets[n].src);memset(sheets+n,0,sizeof(TextSheet));
 }
}
static int uploadSheet(IDirect3DDevice9*d,IDirect3DBaseTexture9*dest,const U32*src,int pitch,TextSheet*s){
 IDirect3DTexture9*tx=NULL;int ok=0;
 if(SUCCEEDED(IDirect3DDevice9_CreateTexture(d,2048,2048,1,0,D3DFMT_A8R8G8B8,D3DPOOL_SYSTEMMEM,&tx,0))){
  D3DLOCKED_RECT lr;
  if(SUCCEEDED(IDirect3DTexture9_LockRect(tx,0,&lr,0,0))){
   for(int y=0;y<2048;y++)memcpy((Byte*)lr.pBits+lr.Pitch*y,src+pitch*y,2048*4);
   int prev=edition;
   for(int i=0;i<6;i++)if(s->ids[i]>=0){
    selectBook(!!(s->ids[i]&TC_BIT));paintReview(lr.pBits,lr.Pitch/4,59+i*232,s->ids[i]&ID_MASK);
   }
   for(int i=0;i<11;i++)if(s->choices[i]>=0){
    selectBook(!!(s->choices[i]&TC_BIT));paintChoice(lr.pBits,lr.Pitch/4,227+i*50,s->choices[i]&ID_MASK);
   }
   selectBook(prev);
   IDirect3DTexture9_UnlockRect(tx,0);
   ok=SUCCEEDED(IDirect3DDevice9_UpdateTexture(d,(IDirect3DBaseTexture9*)tx,dest));
   if(ok)s->mode=sheetMode();
  }
  IDirect3DTexture9_Release(tx);
 }
 return ok;
}
static void refreshSheet(IDirect3DDevice9*d,IDirect3DBaseTexture9*dest){
 if(!dest)return;
 for(int n=0;n<2;n++){
  TextSheet*s=sheets+n;
  if(s->dest==dest&&s->src&&s->mode!=sheetMode()){
   uploadSheet(d,dest,s->src,2048,s);
   note("redrawn %d mode%d\n",n,s->mode);
  }
 }
}
static int reviewTexture(IDirect3DDevice9*d,IDirect3DTexture9*src,IDirect3DBaseTexture9*dest){
 D3DLOCKED_RECT r;int ids[6],ok=0,used=0;
 if(FAILED(IDirect3DTexture9_LockRect(src,0,&r,0,D3DLOCK_READONLY)))return 0;
 for(int i=0;i<6;i++){
  ids[i]=logTag(r.pBits,r.Pitch/4,59+i*232);if(ids[i]>=0)used++;
 }
 int choices[11],nchoice=0;
 for(int i=0;i<11;i++){
  choices[i]=optionKey(r.pBits,r.Pitch/4,227+i*50);if(choices[i]>=0)nchoice++;
 }
 if(nchoice)used+=nchoice;
 if(used){
  TextSheet*s=sheets+!!nchoice;
  if(sheets[!nchoice].dest==dest)forgetSheet(dest);
  s->dest=dest;s->mode=-1;
  memcpy(s->ids,ids,sizeof(ids));memcpy(s->choices,choices,sizeof(choices));
  if(!s->src)s->src=malloc(2048*2048*4);
  if(s->src)for(int y=0;y<2048;y++)memcpy(s->src+y*2048,(const Byte*)r.pBits+y*r.Pitch,2048*4);
  ok=uploadSheet(d,dest,r.pBits,r.Pitch/4,s);
  if(nchoice)note("choices %d\n",nchoice);
  else note("backlog %d %d %d %d %d %d\n",ids[0],ids[1],ids[2],ids[3],ids[4],ids[5]);
 }else forgetSheet(dest);
 IDirect3DTexture9_UnlockRect(src,0);
 return ok;
}
