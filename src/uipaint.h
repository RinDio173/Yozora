/* Native game artwork, with protected corners. All text is built from the
   same glyphs as the main pages. No OS type fallback during rendering. */
static inline U32 inkMix(U32 rgb,U32 dst,int n){
 if(n==255||!(dst>>24))return ((U32)n<<24)|(rgb&0xffffff);
 int prev=(dst>>24)*(255-n)/255;
 int alpha=prev+n;
 if(!alpha)return 0;
 int b=((rgb&255)*n+(dst&255)*prev)/alpha;
 int g=(((rgb>>8)&255)*n+((dst>>8)&255)*prev)/alpha;
 int r=(((rgb>>16)&255)*n+((dst>>16)&255)*prev)/alpha;
 return ((U32)alpha<<24)|(r<<16)|(g<<8)|b;
}
static int edgeUV(int a,int sz,int base,int margin){
 if(a<margin)return a;
 if(a>=sz-margin)return a+base-sz;
 return margin+(a-margin)*(base-2*margin)/max(1,sz-2*margin);
}
static void panelImage(U32*dest,int pitch,int index,int xx,int yy,int px,int py,int strength){
 if(!strength)return;
 static U32 scratch[860*460];
 const Panel*panel=panels+index;
 int isHint=index<8,w=panel->w-2*px,h=panel->h-2*py;
 int u[860];for(int x=0;x<w;x++)u[x]=isHint?(x*512/w):edgeUV(x,w,640,min(120,w/3));
 const U32*base=isHint?helpSkin:frameSkin;
 xx=max(3,min(1527-w,xx));yy=max(3,min(925-h,yy));
 U32*out=dest+yy*pitch+xx;int dstPitch=pitch;
 dest=scratch;pitch=w;memset(dest,0,w*h*sizeof(*dest));
 for(int y=0;y<h;y++){
  U32*d=dest+y*pitch;
  const U32*s=base+(isHint?y*512:edgeUV(y,h,222,min(72,h/3))*640);
  for(int x=0;x<w;x++){
   U32 clr=s[u[x]];int a=clr>>24;
   if(a)d[x]=inkMix(clr,d[x],a);
  }
 }
 if(panel->bar){
  U32*d=dest+(panel->bar-py)*pitch;
  for(int i=42;i<w-42;i++){
   int opacity=min(138,min(i-42,w-43-i)*5);
   d[i]=inkMix(0x92e9ee,d[i],opacity);
  }
 }
 static const U32 color[]={0xffffff,0xc0fafa,0xb6e4e9};
 for(int pass=0;pass<2;pass++)for(int k=0;k<panel->count;k++){
  const Item*it=items+panel->first+k;
  const Glyph*g=glyphs+it->gid;const Byte*src=pixels+g->off;
  int x0=it->x-px,y0=it->y+!pass-py;
  U32 ink=pass?color[it->style]:0x021e2e;
  for(int j=0;j<g->h;j++){
   if(y0+j>=h)break;
   U32*q=dest+(y0+j)*pitch+x0;
   for(int i=0;i<g->w;i++,src+=2){
    int a=pass?src[0]:src[1]*5/9;
    if(a)q[i]=inkMix(ink,q[i],a);
   }
  }
 }
 /* Composite skin, rule, shadows and ink once, so their relative contrast
    stays intact as the panel appears over a line from the preceding cue. */
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
  U32 color=scratch[y*w+x];int a=((color>>24)*strength+127)/255;
  if(a){U32*d=out+y*dstPitch+x;*d=inkMix(color,*d,a);}
 }
}
static void paintStudy(U32*dest,int stride,const Layer*layer){
 if(!layer->tags.n||layer->tags.key[layer->tags.n-1]!=currentCue)return;
 if(noteType&&hintInk.value&&translation==requestedMode){
  int id=noteType==8?(translation==CHINESE?7:translation?0:1):noteType==7?(2+rubyMode):(study?5:6);
  int width=panels[id].w;
  /* Include the current cue even when it is bound before the dim layers.
     Look for an empty corner; a hint must not cover the current sentence. */
  int x=1508-width,y=6,best=0x7fffffff;
  for(int pos=0;pos<4;pos++){
   int xx=pos>=2?12:1508-width,yy=(pos&1)?860:6,score=0;
   for(int j=-1;j<nshown;j++){
    int key=j<0?currentCue:shown[j];
    if(j>=0&&key==currentCue)continue;
    const Row*r=bodyRow(key);
    for(U32 z=r->first;z<r->first+r->count;z++){
     const Item*v=items+z;if(!visible(v))continue;const Glyph*g=glyphs+v->gid;
     if(v->y<yy+63&&v->y+g->h>yy-7&&v->x+g->w>xx-7&&v->x<xx+width+7)
      score+=j<0?10000:1;
    }
   }
   if(score<best){best=score;x=xx;y=yy;}
   if(!score)break;
  }
  if(best<10000)panelImage(dest,stride,id,x,y,0,0,hintInk.value);
 }
 if(translation==CHINESE||!cardInk.value||!card||cardOwner<0)return;
 const Panel*p=panels+card->off;
 /* Lock the geometry for the life of the card, including a keypress that
    hides a tier while the old card is still fading out. */
 static const Hit*placed;
 static int lastRuby=-1,lastChinese=-1,lastActive=-1,xx,yy,px,py;
 static TextArea area;
 if(placed!=card||lastActive!=currentCue||
    (cardInk.to&&(lastRuby!=rubyMode||lastChinese!=translation))){
  placed=card;lastActive=currentCue;lastRuby=rubyMode;lastChinese=translation;
  protectWord(&area);int w=p->w,h=p->h;
  xx=(card->x+card->r-w)/2;yy=card->b+18;
  fitCard(&area,currentCue,&w,&h,&xx,&yy,&px,&py);
 }
 if(area.rule<922)for(int i=max(1,card->x+2);i<min(1534,card->r-2);i++){
  int n=area.rule*stride+i;
  int a=cardInk.value;
  dest[n]=inkMix(0x073642,dest[n],192*a/255);
  dest[n+stride]=inkMix(0x93efed,dest[n+stride],a);
  dest[n+2*stride]=inkMix(0x83d4dc,dest[n+2*stride],233*a/255);
 }
 panelImage(dest,stride,card->off,xx,yy,px,py,cardInk.value);
}
