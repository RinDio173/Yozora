/* Only the game's own window can supply reader input. Some fullscreen
   transitions replace the original focus window or use a different one for
   presentation. Never use a matching title from another process. */
static const WCHAR readerProcKey[]=L"Yozora.reader.parent.1";
static HWND readerWindow,subclassed;
static volatile LONG edges,mouseLocal,mouseValid,readerLive;
static int heldKeys[3];
static DWORD lastPress[3];
static int accepted[3];
static int sameProcess(HWND w){
 DWORD id=0;
 return w&&GetWindowThreadProcessId(w,&id)&&id==GetCurrentProcessId();
}
static HWND topOf(HWND w){
 if(!w)return NULL;
 HWND t=GetAncestor(w,GA_ROOT);
 return t?t:w;
}
static int engineWindow(HWND w){
 WCHAR cls[96];
 return sameProcess(w)&&GetClassNameW(w,cls,96)&&!lstrcmpW(cls,L"HGGE - Main window");
}
static void clearReaderInput(void){
 InterlockedExchange(&edges,0);
 InterlockedExchange(&mouseValid,0);
}
/* HGGE creates its window and D3D device on different threads. Store
   the previous procedure on our own game window before observing it.
   Reserve plain F10 for the reader. DefWindowProc would otherwise enter
   keyboard menu mode on release, blocking subsequent input. */
static LRESULT CALLBACK readerEvents(HWND w,UINT msg,WPARAM wp,LPARAM lp){
 WNDPROC next=(WNDPROC)GetPropW(w,readerProcKey);
 if(!next)return DefWindowProcW(w,msg,wp,lp);
 if(msg==WM_NCDESTROY){
  RemovePropW(w,readerProcKey);
  if(subclassed==w){subclassed=NULL;clearReaderInput();}
 }else if(w==subclassed&&InterlockedCompareExchange(&readerLive,0,0)){
  if((msg==WM_KEYDOWN||(msg==WM_SYSKEYDOWN&&!(lp&(1LL<<29))))&&
     wp>=VK_F8&&wp<=VK_F10&&!(lp&(1LL<<30))){
   InterlockedOr(&edges,1<<(wp-VK_F8));
  }else if(msg==WM_MOUSEMOVE){
   InterlockedExchange(&mouseLocal,(LONG)lp);
   InterlockedExchange(&mouseValid,1);
  }else if(msg==WM_MOUSELEAVE||msg==WM_SIZE||msg==WM_MOVE){
   InterlockedExchange(&mouseValid,0);
  }else if(msg==WM_KILLFOCUS||(msg==WM_ACTIVATEAPP&&!wp))clearReaderInput();
  if(wp==VK_F10&&!(lp&(1LL<<29))&&
     (msg==WM_KEYDOWN||msg==WM_KEYUP||msg==WM_SYSKEYDOWN||msg==WM_SYSKEYUP))return 0;
 }
 return CallWindowProcW(next,w,msg,wp,lp);
}
static void bindReader(HWND w){
 if(!engineWindow(w))return;
 if(subclassed==w&&GetPropW(w,readerProcKey))return;
 clearReaderInput();
 if(!GetPropW(w,readerProcKey)){
  WNDPROC prior=(WNDPROC)GetWindowLongPtrW(w,GWLP_WNDPROC);
  if(!prior||prior==readerEvents||!SetPropW(w,readerProcKey,(HANDLE)prior))return;
  WNDPROC orig=(WNDPROC)SetWindowLongPtrW(w,GWLP_WNDPROC,(LONG_PTR)readerEvents);
  if(!orig){RemovePropW(w,readerProcKey);return;}
  if(orig!=prior)SetPropW(w,readerProcKey,(HANDLE)orig);
 }
 subclassed=w;
}
static void rememberWindow(HWND w){
 HWND root=topOf(w);
 if(engineWindow(root)||(sameProcess(root)&&!engineWindow(readerWindow))){
  if(readerWindow!=root){readerWindow=root;clearReaderInput();}
  /* Defer input observation until a Chinese cue is actually on screen. */
 }
}
static HWND inputWindow(void){
 HWND front=activeWin();
 if(!front)front=GetActiveWindow();
 HWND root=topOf(front);
 if(!sameProcess(root)||IsIconic(root))return NULL;
 if(root!=readerWindow){
  if(engineWindow(root)||root==topOf(game))rememberWindow(root);
  else if(GetAncestor(root,GA_ROOTOWNER)!=readerWindow)return NULL;
 }
 if(!sameProcess(readerWindow)||IsIconic(readerWindow))return NULL;
 if(readerWindow!=root&&GetAncestor(root,GA_ROOTOWNER)!=readerWindow)return NULL;
 return readerWindow;
}
static int inGame(void){return inputWindow()!=NULL;}
static int controlEdges(int active,DWORD now){
 int was=InterlockedExchange(&readerLive,active?1:0);
 int mask=(int)InterlockedExchange(&edges,0),result=0;
 for(int j=0;j<3;j++){
  int down=active&&!!(checkKey(VK_F8+j)&0x8000);
  int message=!!(mask&(1<<j));
  /* The key message and polling can arrive on consecutive frames.
     A real key repeat is tagged by Windows. A short tap between two
     frames is still present in the event mask. */
  if(was&&active&&(message||(down&&!heldKeys[j]))&&
     (!accepted[j]||now-lastPress[j]>=80)){
   result|=1<<j;accepted[j]=1;lastPress[j]=now;
  }
  heldKeys[j]=down;
 }
 return result;
}
static int clientPoint(HWND target,POINT*pt){
 static POINT prev;
 POINT live={0};
 int actual=cursorAt(&live)&&ScreenToClient(target,&live);
 int moved=actual&&(live.x!=prev.x||live.y!=prev.y);
 if(actual)prev=live;
 if(subclassed==target&&InterlockedCompareExchange(&mouseValid,0,0)){
  if(moved&&InterlockedCompareExchange(&mouseValid,0,1)) {
   *pt=live;return 1;
  }
  LONG v=InterlockedCompareExchange(&mouseLocal,0,0);
  pt->x=(SHORT)LOWORD(v);pt->y=(SHORT)HIWORD(v);return 1;
 }
 if(actual)*pt=live;
 return actual;
}
