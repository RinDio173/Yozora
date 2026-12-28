/* Bobbing speech bubbles have a different viewport and single-color glyphs. */
static void paintBubble(U32*dst,int pitch,const Layer*s){
 int width=s->view?min(s->view,s->width):(s->width==1024?890:1290);
 for(int j=0;j<s->tags.n;j++){
  int id=s->tags.key[j];
  const Row*r=bodyRow(id);
  if(!r->kind)continue;
  double scale=min(1.,(width-60.)/r->kind);
  if(scale<.35)continue;
  int dx=(width-(int)(scale*r->kind))/2;
  for(U32 k=r->first;k<r->first+r->count;k++){
   const Item*it=items+k;int strength=opacity(id,it,s->tags.alpha);if(!strength)continue;
   const Glyph*g=&glyphs[it->gid];
   const Byte*p=pixels+g->off;
   int x0=dx+(int)(it->x*scale+.5),y0=it->y,w=max(1,(int)(g->w*scale+.5));
   if(x0<0||x0+w>s->width||y0<0||y0+g->h>405)continue;
   U32 color=it->style>=3?0x60351c:it->style>0?0x995827:0x743909;
   for(int y=0;y<g->h;y++,p+=2*g->w){
    U32*q=dst+(y0+y)*pitch+x0;
    for(int x=0;x<w;x++){
     int v=p[2*((2*x+1)*g->w/(2*w))];if(!v)continue;
     int a=(v*strength+127)/255;
     if(a>(int)(q[x]>>24))q[x]=((U32)a<<24)|color;
    }
   }
  }
 }
}
static int viewWidth(IDirect3DDevice9*d,UINT off){
 IDirect3DVertexBuffer9*vb=0;UINT ofs=0,sz=0;void*ptr;int w=0;
 if(SUCCEEDED(IDirect3DDevice9_GetStreamSource(d,0,&vb,&ofs,&sz))&&vb){
  if(sz==sizeof(Vertex)&&SUCCEEDED(IDirect3DVertexBuffer9_Lock(vb,ofs+sz*off,sz*4,&ptr,D3DLOCK_READONLY))){
   Vertex*v=ptr;float vw=v[1].x-v[0].x;
   if(vw>420&&vw<2048&&v[2].y-v[0].y>390)w=(int)(vw+.5);
   IDirect3DVertexBuffer9_Unlock(vb);
  }
  IDirect3DVertexBuffer9_Release(vb);
 }
 return w;
}
