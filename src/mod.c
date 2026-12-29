/* Yozora: local, in-game bilingual rendering for both Steam Chinese language slots. */
#define COBJMACROS
#include <windows.h>
/* Declare the exported function before the SDK's ordinary declaration. */
struct IDirect3D9;
__declspec(dllexport) struct IDirect3D9* WINAPI Direct3DCreate9(UINT);
#include <d3d9.h>
#include <stdio.h>
static HWND game;
#define checkKey(k) GetAsyncKeyState(k)
#define activeWin() GetForegroundWindow()
#define cursorAt(p) GetCursorPos(p)
#define note(...) ((void)0)
#include "book.h"
#include "identify.h"
#define mod_UpdateSurface IDirect3DDevice9_UpdateSurface
#define mod_BeginScene IDirect3DDevice9_BeginScene
#define mod_EndScene IDirect3DDevice9_EndScene
#define mod_SetStreamSource IDirect3DDevice9_SetStreamSource
#define mod_CreateVertexBuffer IDirect3DDevice9_CreateVertexBuffer
#define mod_DrawPrimitiveUP IDirect3DDevice9_DrawPrimitiveUP
#define mod_DrawIndexedPrimitive IDirect3DDevice9_DrawIndexedPrimitive
#define mod_DrawIndexedPrimitiveUP IDirect3DDevice9_DrawIndexedPrimitiveUP
typedef struct {float x,y,z,rhw;DWORD color;float u,v;} Vertex;
static int frame,txtTarget,markerCursor,lastKey=-1,seenKey=-1,nshown;
static int shown[MAX_IDS*2];
static IDirect3DBaseTexture9*stageOne;
static IDirect3DDevice9 *makeDevice(IDirect3DDevice9*);
#include "study.h"
#include "bubble.h"
#include "backlog.h"
#include "preview.h"
/* Resolve reader input when the full text layer is actually drawn.
   The engine need not submit new glyph data on a stationary line. */
static int readerUpdated;
static void activateText(int tc){
 if(tc==edition)return;
 dropCard();noteType=0;lastSeen=-1;lastKey=seenKey=-1;nshown=0;
 memset(cues,0,sizeof(cues));currentCue=-1;readerUpdated=0;
 InterlockedExchange(&readerLive,0);clearReaderInput();
 selectBook(tc);settleInk();modeSerial++;layerSerial++;
}
static HRESULT putLayer(IDirect3DDevice9*d,Layer*s){
 IDirect3DTexture9*canvas=0;
 HRESULT hr=IDirect3DDevice9_CreateTexture(d,s->width,s->height,1,0,D3DFMT_A8R8G8B8,D3DPOOL_SYSTEMMEM,&canvas,NULL);
 if(FAILED(hr))return hr;
 D3DLOCKED_RECT r;hr=IDirect3DTexture9_LockRect(canvas,0,&r,NULL,0);
 if(SUCCEEDED(hr)){
  memset(r.pBits,0,r.Pitch*s->height);
  int stride=r.Pitch/4;
  int prev=edition;selectBook(s->tags.tc);
  if(s->height==512)paintBubble(r.pBits,stride,s);
  else for(int i=0;i<s->tags.n;i++)paintRow(r.pBits,stride,s->tags.key[i],s->tags.layer,s->tags.alpha);
  if(prev==edition&&s->height==1024&&s->tags.layer==FULL&&s->tags.n>0)paintStudy(r.pBits,stride,s);
  selectBook(prev);
  IDirect3DTexture9_UnlockRect(canvas,0);
  hr=IDirect3DDevice9_UpdateTexture(d,(IDirect3DBaseTexture9*)canvas,s->tex);
  if(SUCCEEDED(hr)){s->serial=modeSerial;s->paint=layerSerial;}
 }
 IDirect3DTexture9_Release(canvas);return hr;
}
static HRESULT mod_UpdateTexture(IDirect3DDevice9*m,IDirect3DBaseTexture9*a,IDirect3DBaseTexture9*b){
 if(book&&a&&b&&IDirect3DBaseTexture9_GetType(a)==D3DRTYPE_TEXTURE){
  D3DSURFACE_DESC desc;IDirect3DTexture9*tx=(void*)a;
  if(SUCCEEDED(IDirect3DTexture9_GetLevelDesc(tx,0,&desc))&&desc.Format==D3DFMT_A8R8G8B8&&desc.Pool==D3DPOOL_SYSTEMMEM){
   if(desc.Width==2048&&desc.Height==2048&&reviewTexture(m,tx,b))return S_OK;
   int balloon=(desc.Width==1024||desc.Width==2048)&&desc.Height==512;
   if(!balloon && !(desc.Width==2048&&desc.Height==1024))return IDirect3DDevice9_UpdateTexture(m,a,b);
   Layer*s=findLayer(b,1);s->width=desc.Width;s->height=desc.Height;
   D3DLOCKED_RECT r;
   if(SUCCEEDED(IDirect3DTexture9_LockRect(tx,0,&r,NULL,D3DLOCK_READONLY))){
    if(desc.Width==2048&&desc.Height==512){
     int key=previewKey(r.pBits,r.Pitch/4);
     if(key>=0&&uploadPreview(m,b,r.pBits,r.Pitch/4,key)){
      IDirect3DTexture9_UnlockRect(tx,0);
      s->tags.n=0;s->serial=0;
      return S_OK;
     }
    }
    Marks ids=scanTags(r.pBits,r.Pitch/4,balloon?desc.Width:1535,balloon?405:972);
    IDirect3DTexture9_UnlockRect(tx,0);
    if(ids.n){
     if(!memcmp(&s->tags,&ids,sizeof(ids))&&s->serial==modeSerial)return S_OK;
     s->tags=ids;
     if(SUCCEEDED(putLayer(m,s)))return S_OK;
    }
   }
   s->tags.n=0;s->serial=0;
  }
 }
 return IDirect3DDevice9_UpdateTexture(m,a,b);
}
static HRESULT mod_CreateTexture(IDirect3DDevice9*m,UINT w,UINT h,UINT lv,DWORD use,D3DFORMAT f,D3DPOOL pool,IDirect3DTexture9**tx,HANDLE*x){
 HRESULT hr=IDirect3DDevice9_CreateTexture(m,w,h,lv,use,f,pool,tx,x);
 if(SUCCEEDED(hr)&&tx&&*tx){
  forgetSheet((IDirect3DBaseTexture9*)*tx);
  Layer*old=findLayer((IDirect3DBaseTexture9*)*tx,0);
  if(old)memset(old,0,sizeof(*old));
 }
 return hr;
}
static HRESULT mod_SetRenderTarget(IDirect3DDevice9*m,DWORD stage,IDirect3DSurface9*s){
 if(!stage){
  D3DSURFACE_DESC d={0};if(s)IDirect3DSurface9_GetDesc(s,&d);
  txtTarget=!book?0:d.Width==2048&&d.Height==1024?1:(d.Width==1024||d.Width==2048)&&d.Height==512?2:0;markerCursor=0;lastKey=-1;stageOne=0;
 }
 return IDirect3DDevice9_SetRenderTarget(m,stage,s);
}
static HRESULT mod_SetTexture(IDirect3DDevice9*m,DWORD stage,IDirect3DBaseTexture9*tx){
 if(book&&tx)refreshSheet(m,tx);
 if(stage==1&&txtTarget){
  stageOne=tx;markerCursor=0;
  Layer*s=findLayer(tx,0);
  if(s&&s->tags.n>0){
   activateText(s->tags.tc);
   int animated=s->tags.layer==FULL||s->height==512;
   if(animated){
    int id=s->tags.key[s->tags.n-1];
    if(id!=currentCue){dropCard();if(noteType){noteType=0;layerSerial++;}}
    int skip=inGame()&&(checkKey(VK_CONTROL)&0x8000);
    advanceCue(id,frame+1,clockMs(),skip);
   }
   for(int i=0;i<s->tags.n;i++){
    int k=s->tags.key[i];
    if(s->tags.layer!=EDGE){
     int j=0;for(;j<nshown;j++)if(shown[j]==k)break;
     if(j==nshown&&nshown<MAX_IDS*2)shown[nshown++]=k;
    }
    if(s->tags.layer==FULL||lastKey<0)lastKey=k;
    if(s->tags.layer==FULL||txtTarget==2)seenKey=k;
   }
   if(animated&&seenKey>=0){
    updateStudy();readerUpdated=1;
   }
   if(s->serial!=modeSerial||(animated&&s->paint!=layerSerial))putLayer(m,s);
  }else if(lastKey>=0&&tx&&IDirect3DBaseTexture9_GetType(tx)==D3DRTYPE_TEXTURE){
   D3DSURFACE_DESC td={0};IDirect3DTexture9_GetLevelDesc((IDirect3DTexture9*)tx,0,&td);
   markerCursor=td.Width==64&&td.Height==64;
  }
 }
 return IDirect3DDevice9_SetTexture(m,stage,tx);
}
static void cursorXY(int id,int*cx,int*cy){
 const Row*r=bodyRow(id);*cx=r->cx;*cy=r->cy;
 if(!translation){
  for(U32 i=r->count;i>0;i--){
   const Item*it=&items[r->first+i-1];if(it->style!=0)continue;
   const Glyph*g=&glyphs[it->gid];*cx=it->x+g->w+16;*cy=it->y+g->h/2;break;
  }
 }
}
static HRESULT mod_DrawPrimitive(IDirect3DDevice9*m,D3DPRIMITIVETYPE t,UINT off,UINT n){
 if(txtTarget==2&&stageOne&&n==2){
  Layer*s=findLayer(stageOne,0);
  if(s&&s->height==512&&s->tags.n>0&&!s->view){
   int w=viewWidth(m,off);if(w){s->view=w;putLayer(m,s);note("bubble width %d key %d\n",w,s->tags.key[0]);}
  }
 }
 if(txtTarget==1&&lastKey>=0&&markerCursor&&t==D3DPT_TRIANGLESTRIP&&n==2){
  DWORD fvf=0;IDirect3DDevice9_GetFVF(m,&fvf);
  IDirect3DVertexBuffer9 *vb=0;UINT offset=0,stride=0;void*ptr=0;
  if(fvf==0x144&&SUCCEEDED(IDirect3DDevice9_GetStreamSource(m,0,&vb,&offset,&stride))&&vb){
   if(stride==sizeof(Vertex)&&SUCCEEDED(IDirect3DVertexBuffer9_Lock(vb,offset+stride*off,stride*4,&ptr,D3DLOCK_READONLY))){
    Vertex v[4];memcpy(v,ptr,sizeof(v));IDirect3DVertexBuffer9_Unlock(vb);
    float w=v[1].x-v[0].x,h=v[2].y-v[0].y;
    if(w>59&&w<61&&h>44&&h<46){
     if(unfinished(lastKey)){IDirect3DVertexBuffer9_Release(vb);return S_OK;}
     int x,y;cursorXY(lastKey,&x,&y);
     int a=typeInk[3].value;
     if(pageInk.value<255){
      for(int i=0;i<4;i++){
       U32 orig=v[i].color;
       v[i].color=(orig&0xffffff)|((((orig>>24)*pageInk.value+127)/255)<<24);
      }
     }else if(a>0&&a<255){
      /* The marker belongs at a sentence end. Never fly it across the
         Chinese continuation, even on a wide two-line translation. */
      const Row*r=rows+lastKey;x=r->cx;y=r->cy;
      if(a<128)for(U32 i=r->count;i>0;i--){
       const Item*it=items+r->first+i-1;if(it->style)continue;
       const Glyph*g=glyphs+it->gid;
       x=it->x+g->w+16;y=it->y+g->h/2;break;
      }
      int strength=abs(2*a-255);
      for(int i=0;i<4;i++){
       U32 orig=v[i].color;
       v[i].color=(orig&0xffffff)|((((orig>>24)*strength+127)/255)<<24);
      }
     }
     float dx=min(x,1472)-v[0].x-.5f,dy=y-22.5f-v[0].y;
     for(int i=0;i<4;i++){v[i].x+=dx;v[i].y+=dy;}
     HRESULT hr=IDirect3DDevice9_DrawPrimitiveUP(m,t,2,v,sizeof(Vertex));
     IDirect3DDevice9_SetStreamSource(m,0,vb,offset,stride);IDirect3DVertexBuffer9_Release(vb);
     return hr;
    }
   }
   IDirect3DVertexBuffer9_Release(vb);
  }
 }
 return IDirect3DDevice9_DrawPrimitive(m,t,off,n);
}
static HRESULT mod_Present(IDirect3DDevice9*d,const RECT*a,const RECT*b,HWND c,const RGNDATA*e){
 frame++;
 if(book&&seenKey>=0&&bodyRow(seenKey)->count&&(items[bodyRow(seenKey)->first].effect&2)){
  static DWORD prev;DWORD t=GetTickCount()/92;if(t!=prev){modeSerial++;prev=t;}
 }
 if(book&&!readerUpdated&&(nshown||InterlockedCompareExchange(&readerLive,0,0)||noteType||card))updateStudy();
 readerUpdated=0;
 nshown=0;seenKey=-1;
 return IDirect3DDevice9_Present(d,a,b,c,e);
}
static HRESULT mod_Reset(IDirect3DDevice9*d,D3DPRESENT_PARAMETERS*p){
 forgetSheet(NULL);
 endCue(currentCue);dropCard();noteType=0;settleInk();
 memset(slots,0,sizeof(slots));stageOne=0;txtTarget=0;markerCursor=0;nshown=0;lastKey=-1;seenKey=-1;card=0;
 HRESULT hr=IDirect3DDevice9_Reset(d,p);
 if(SUCCEEDED(hr)){
  InterlockedExchange(&readerLive,0);clearReaderInput();readerUpdated=0;
  if(p&&p->hDeviceWindow)rememberWindow(p->hDeviceWindow);
 }
 return hr;
}
static HRESULT mod_CreateDevice(IDirect3D9*o,UINT a,D3DDEVTYPE b,HWND c,DWORD e,D3DPRESENT_PARAMETERS*p,IDirect3DDevice9 **out){
 HRESULT hr=IDirect3D9_CreateDevice(o,a,b,c,e,p,out);
 if(SUCCEEDED(hr)&&out&&*out){
  if(openBook()){
   if(!game||!IsWindow(game)||engineWindow(c))game=c?c:(p?p->hDeviceWindow:0);
   rememberWindow(game);
   if(p&&p->hDeviceWindow&&engineWindow(p->hDeviceWindow))rememberWindow(p->hDeviceWindow);
   startStudy();*out=makeDevice(*out);note("Yozora loaded %u rows\n",book->nrow);}
  else note("Yozora: book failed\n");
 }
 return hr;
}
#include "com.h"
__declspec(dllexport) IDirect3D9* WINAPI Direct3DCreate9(UINT sdk){
 static HMODULE lib=NULL;
 if(!lib){
  wchar_t path[MAX_PATH+32];UINT n=GetSystemDirectoryW(path,MAX_PATH);
  if(!n||n>=MAX_PATH)return NULL;
  wcscat(path,L"\\d3d9.dll");lib=LoadLibraryW(path);
 }
 if(!lib)return NULL;
 IDirect3D9*(WINAPI*real)(UINT)=(void*)GetProcAddress(lib,"Direct3DCreate9");
 IDirect3D9*o=real?real(sdk):NULL;
 return o?makeFactory(o):NULL;
}
