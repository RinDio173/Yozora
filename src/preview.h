/* The date / chapter and summary are one transparent layer on the bookmark
   menu. The small font here has a different ID pitch from the main text. */
static int previewKey(const U32*src,int pitch){
 int key=0,tc=0,compact=0;
 for(int k=0;k<3;k++){
  int x=74+6*k;
  int digit=0;
  for(int i=0;i<8;i++){
   const U32*p=src+(i==7?122:88+5*i)*pitch+x;
   int a=a8(p[0]);
   if(a>36||a8(p[-3])||a8(p[3]))return -1;
   if(a&& (a<12||a8(p[1])<12||a8(p[-1])<12))return -1;
   if((i==0||i==7)&&!a)return -1;
   if(i==6){if(!k&&!a)return -1;if(k==1)compact=!!a;if(k==2)tc=!!a;}
   if(i>0&&i<6&&a)digit|=1<<(i-1);
  }
  key=key*32+digit;
 }
 int tagged=decodeTag(key,compact,tc);key=tagged&ID_MASK;
 if(tagged<0||key>=24121||!rows[24134+key].count)return -1;
 return tagged;
}
static int paintPreview(IDirect3DDevice9*d,IDirect3DBaseTexture9*dst,const U32*src,int pitch,int key){
 const Row*r=reviewRow(key);
 int w=0,y1=0,y0=512;
 for(U32 j=0;j<r->count;j++){
  const Item*p=items+r->first+j;
  if(!visible(p))continue;
  const Glyph*g=glyphs+p->gid;
  w=max(w,p->x+g->w);y1=max(y1,p->y+g->h);y0=min(y0,p->y);
 }
 if(!w||w>1535||y1<=y0||y1>186)return 0;
 int scale=min(1024,min(1410*1024/w,147*1024/(y1-y0)));
 IDirect3DTexture9*tx=0;
 if(FAILED(IDirect3DDevice9_CreateTexture(d,2048,512,1,0,D3DFMT_A8R8G8B8,D3DPOOL_SYSTEMMEM,&tx,0)))return 0;
 int ok=0;
 D3DLOCKED_RECT lr;
 if(SUCCEEDED(IDirect3DTexture9_LockRect(tx,0,&lr,NULL,0))){
  U32*q=lr.pBits;int stride=lr.Pitch/4;
  for(int y=0;y<512;y++){
   U32*t=q+y*stride;
   memcpy(t,src+y*pitch,2048*4);
   if(y>=74&&y<241)memset(t+52,0,1450*4);
  }
  int dy=79+min(14,(150-(y1-y0)*scale/1024)/2);
  for(U32 j=0;j<r->count;j++){
   const Item*p=items+r->first+j;if(!visible(p))continue;
   const Glyph*g=glyphs+p->gid;
   const Byte*mask=pixels+g->off;
   int x0=72+(p->x*scale+512)/1024,top=dy+((p->y-y0)*scale+512)/1024;
   int width=max(1,(g->w*scale+512)/1024),height=max(1,(g->h*scale+512)/1024);
   U32 color=p->style>=3?0xd9eef3:p->style==2?0xe4e9ee:0xffffff;
   for(int y=0;y<height;y++){
    U32*t=q+(top+y)*stride+x0;
    const Byte*line=mask+2*g->w*((2*y+1)*g->h/(2*height));
    for(int x=0;x<width;x++){
     int a=line[2*((2*x+1)*g->w/(2*width))];
     if(a)t[x]=inkMix(color,t[x],a);
    }
   }
  }
  IDirect3DTexture9_UnlockRect(tx,0);
  ok=SUCCEEDED(IDirect3DDevice9_UpdateTexture(d,(IDirect3DBaseTexture9*)tx,dst));
  if(ok)note("bookmark %d\n",key);
 }
 IDirect3DTexture9_Release(tx);return ok;
}
static int uploadPreview(IDirect3DDevice9*d,IDirect3DBaseTexture9*dst,const U32*src,int pitch,int marked){
 int prev=edition;selectBook(!!(marked&TC_BIT));
 int ok=paintPreview(d,dst,src,pitch,marked&ID_MASK);
 selectBook(prev);return ok;
}
